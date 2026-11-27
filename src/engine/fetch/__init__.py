"""fetch: GitHub API (search/trending), Hacker News, Reddit RSS, npm, RSS-блоги.

Каждый источник возвращает (items, errors): ошибка запроса попадает в run-лог,
а не теряется в `except: continue`. Раньше сломанный запрос был неотличим от
пустого результата — так и не всплыл невалидный квалификатор `sort:stars`.
"""

from __future__ import annotations

import email.utils
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.store.db import init_db  # noqa: E402

USER_AGENT = "DailyVibeEngine/0.1"
ATOM_NS = "{http://www.w3.org/2005/Atom}"

# Blog and subreddit feeds are archives, not a daily window: openai.com/blog/rss.xml
# serves ~1245 entries and vercel.com/blog/rss.xml ~1630. Without a recency
# window one run inserted 2885 "fresh" items, which is noise and would drown the
# synthesis stage. Anything undated is dropped rather than assumed fresh.
RSS_MAX_AGE_DAYS = 14
RSS_PER_FEED = 20
REDDIT_DELAY_S = 3.5


@dataclass
class FetchedItem:
    title: str
    url: str
    source: str
    description: str = ""
    meta: dict = field(default_factory=dict)


def fingerprint(title: str, url: str, source: str) -> str:
    normalized_url = url.strip().lower().rstrip('/')
    raw = f"{source}|{title.strip().lower()}|{normalized_url}"
    return hashlib.sha256(raw.encode()).hexdigest()


def ensure_source(conn, name: str, kind: str, url: str = "") -> int:
    row = conn.execute("SELECT id FROM sources WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(
        "INSERT INTO sources (name, kind, url) VALUES (?, ?, ?)", (name, kind, url)
    )
    conn.commit()
    return cur.lastrowid


def store_items(conn, items: list[FetchedItem]) -> dict:
    """Сохраняет только новые (INSERT OR IGNORE по fingerprint) + день в mentions."""
    stats = {"new": 0, "dup": 0, "failed": 0}
    today = date.today().isoformat()
    for item in items:
        fp = fingerprint(item.title, item.url, item.source)
        source_id = ensure_source(conn, item.source, "github" if "github" in item.source else "web")
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO items (fingerprint, source_id, title, url, description, meta, fetched_at) "
                "VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
                (fp, source_id, item.title, item.url, item.description,
                 json.dumps(item.meta, ensure_ascii=False)),
            )
            if cur.rowcount == 0:
                stats["dup"] += 1
                continue
            item_id = cur.lastrowid
            conn.execute(
                "INSERT OR IGNORE INTO mentions (item_id, day) VALUES (?, ?)", (item_id, today)
            )
            stats["new"] += 1
        except Exception as exc:  # noqa: BLE001
            stats["failed"] += 1
            stats.setdefault("errors", []).append(f"{item.url}: {exc}")
    conn.commit()
    return stats


def _http_json(url: str, token: str | None = None, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", USER_AGENT)
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def _fetch_xml(url: str) -> ET.Element:
    req = urllib.request.Request(url)
    req.add_header("User-Agent", USER_AGENT)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return ET.fromstring(resp.read().decode(errors="replace"))


def _parse_date(raw: str) -> datetime | None:
    """RFC 822 (RSS pubDate) or ISO 8601 (Atom) as a naive UTC datetime."""
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        parsed = None
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _parse_feed(root: ET.Element) -> list[tuple[str, str, str, str]]:
    """RSS 2.0 and Atom entries as (title, link, description, published)."""
    entries: list[tuple[str, str, str, str]] = []
    for node in root.findall(".//item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link:
            continue
        entries.append((
            title,
            link,
            (node.findtext("description") or "").strip()[:500],
            (node.findtext("pubDate") or "").strip(),
        ))
    for node in root.findall(f".//{ATOM_NS}entry"):
        title = (node.findtext(f"{ATOM_NS}title") or "").strip()
        link_node = node.find(f"{ATOM_NS}link")
        link = link_node.get("href", "").strip() if link_node is not None else ""
        if not title or not link:
            continue
        summary = node.findtext(f"{ATOM_NS}summary") or node.findtext(f"{ATOM_NS}content") or ""
        published = node.findtext(f"{ATOM_NS}published") or node.findtext(f"{ATOM_NS}updated") or ""
        entries.append((title, link, summary.strip()[:500], published.strip()))
    return entries


def _fresh(entries: list[tuple[str, str, str, str]], max_age_days: int) -> list[tuple[str, str, str, str]]:
    """Drop undated and stale entries, newest first, capped per feed.

    Blog feeds are archives: `openai.com/blog/rss.xml` serves ~1245 entries and
    `vercel.com/blog/rss.xml` ~1630. Without a window one run inserted 2885
    "fresh" items, which is noise, not signal, and would drown the synthesis
    stage. An entry with no parseable date is dropped rather than assumed fresh.
    """
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    dated: list[tuple[datetime, tuple[str, str, str, str]]] = []
    for entry in entries:
        published = _parse_date(entry[3])
        if published is None or published < cutoff:
            continue
        dated.append((published, entry))
    dated.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in dated]


def _gh_search(queries: list[tuple[str, str]], token: str | None) -> tuple[list[dict], dict[str, str]]:
    """Run GitHub repository searches. `queries` is (qualifiers, sort).

    GitHub takes sorting as a URL parameter; `sort:stars` inside `q=` is an
    unknown qualifier and the search API rejects the request. The failure used to
    be swallowed, so the primary "fresh features" query silently returned
    nothing. Errors are returned, not discarded.
    """
    found: list[dict] = []
    errors: dict[str, str] = {}
    for qualifiers, sort in queries:
        url = (
            "https://api.github.com/search/repositories?q="
            + urllib.parse.quote(qualifiers)
            + f"&per_page=15&sort={sort}&order=desc"
        )
        try:
            data = _http_json(url, token)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:160]
            errors[qualifiers] = f"HTTP {exc.code}: {detail}"
            continue
        except Exception as exc:  # noqa: BLE001
            errors[qualifiers] = f"{type(exc).__name__}: {exc}"
            continue
        for repo in data.get("items", []):
            found.append({**repo, "_why": qualifiers})
    return found, errors


def fetch_github(
    token: str | None = None,
    days_back: int = 7,
    topics: list[str] | None = None,
) -> tuple[list[FetchedItem], dict[str, str]]:
    """Свежие репозитории + лидеры по темам из `sources.github_search_topics`."""
    if topics is None:
        from engine.config import load_config

        topics = load_config().get("sources", {}).get("github_search_topics", [])
    since = (date.today() - timedelta(days=days_back)).isoformat()

    queries: list[tuple[str, str]] = [
        (f"stars:>100 created:>{since}", "stars"),
        (f"stars:>500 pushed:>{since}", "updated"),
    ]
    queries.extend((f"topic:{topic} stars:>10", "stars") for topic in topics)

    repos, errors = _gh_search(queries, token)
    items: list[FetchedItem] = []
    seen: set[str] = set()
    for repo in repos:
        full_name = repo.get("full_name", "")
        if not full_name or full_name in seen or repo.get("fork"):
            continue
        seen.add(full_name)
        description = repo.get("description") or ""
        items.append(FetchedItem(
            title=f"{full_name} — {description or repo.get('name')}".strip(" —"),
            url=repo.get("html_url", ""),
            source="github",
            description=description,
            meta={
                "stars": repo.get("stargazers_count", 0),
                "language": repo.get("language"),
                "topics": repo.get("topics", []),
                "fork": False,
                "created": repo.get("created_at", ""),
                "pushed": repo.get("pushed_at", ""),
                "why": repo.get("_why", ""),
            },
        ))
    return items, errors


def fetch_hacker_news(limit: int = 40) -> tuple[list[FetchedItem], dict[str, str]]:
    """Top HN-посты (без API-ключа)."""
    items: list[FetchedItem] = []
    errors: dict[str, str] = {}
    try:
        ids = _http_json(
            "https://hacker-news.firebaseio.com/v0/topstories.json"
        )[:limit]
    except Exception as exc:  # noqa: BLE001
        return [], {"topstories": f"{type(exc).__name__}: {exc}"}
    for story_id in ids:
        try:
            story = _http_json(
                f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json"
            )
        except Exception as exc:  # noqa: BLE001
            errors[str(story_id)] = f"{type(exc).__name__}: {exc}"
            continue
        if not story or not story.get("title"):
            continue
        items.append(FetchedItem(
            title=story["title"],
            url=story.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
            source="hn",
            description=story.get("text") or "",
            meta={"score": story.get("score", 0), "hn_id": story_id,
                  "comments": story.get("descendants", 0)},
        ))
    return items, errors


def fetch_reddit(subreddits: list[str] | None = None) -> tuple[list[FetchedItem], dict[str, str]]:
    """RSS subreddits → items. `sources.reddit_rss` в config.yaml.

    Reddit rate-limits bursts per client with HTTP 429 and no usable
    Retry-After, so subreddits are fetched sequentially with a pause between
    them. Three of four returned 429 in a back-to-back loop.
    """
    if subreddits is None:
        from engine.config import load_config

        subreddits = load_config().get("sources", {}).get("reddit_rss", [])
    items: list[FetchedItem] = []
    errors: dict[str, str] = {}
    for position, name in enumerate(subreddits):
        if position:
            time.sleep(REDDIT_DELAY_S)
        url = f"https://www.reddit.com/r/{name.strip('/r')}/.rss"
        try:
            entries = _fresh(_parse_feed(_fetch_xml(url)), RSS_MAX_AGE_DAYS)
        except Exception as exc:  # noqa: BLE001
            errors[name] = f"{type(exc).__name__}: {exc}"
            continue
        for title, link, summary, published in entries[:RSS_PER_FEED]:
            items.append(FetchedItem(
                title=title,
                url=link,
                source="reddit",
                description=summary,
                meta={"subreddit": name, "published": published},
            ))
    return items, errors


def fetch_npm_weekly(
    keywords: list[str] | None = None,
    size: int = 20,
) -> tuple[list[FetchedItem], dict[str, str]]:
    """Популярные npm-пакеты — сигнал о том, что разработчики ставят в прод.

    `api.npmjs.org/downloads/range/...` отвечает 404: у него нет bulk-эндпоинта,
    `point/` работает только для одного пакета за раз. Реестр отдаёт поиск с
    понедельными загрузками и `sort=popularity` — это и нужно.
    """
    if keywords is None:
        from engine.config import load_config

        keywords = load_config().get("sources", {}).get("npm_keywords", []) or ["ai", "llm", "agent"]

    items: list[FetchedItem] = []
    errors: dict[str, str] = {}
    for keyword in keywords:
        url = (
            "https://registry.npmjs.org/-/v1/search?text="
            + urllib.parse.quote(f"keywords:{keyword}")
            + f"&size={size}&sort=popularity"
        )
        try:
            data = _http_json(url, headers={"Accept": "application/json"})
        except Exception as exc:  # noqa: BLE001
            errors[keyword] = f"{type(exc).__name__}: {exc}"
            continue
        for entry in data.get("objects", []):
            package = entry.get("package", {})
            name = package.get("name", "")
            if not name:
                continue
            weekly = (entry.get("downloads") or {}).get("weekly", 0)
            items.append(FetchedItem(
                title=f"{name} — {weekly} npm downloads/week",
                url=f"https://www.npmjs.com/package/{name}",
                source="npm",
                description=package.get("description") or "",
                meta={
                    "package": name,
                    "downloads": weekly,
                    "version": package.get("version", ""),
                    "keywords": [keyword],
                    "updated": entry.get("updated", ""),
                },
            ))
    return items, errors


def fetch_rss_blogs(feeds: list[str] | None = None) -> tuple[list[FetchedItem], dict[str, str]]:
    """RSS AI-блогов. `sources.rss_blogs` в config.yaml."""
    if feeds is None:
        from engine.config import load_config

        feeds = load_config().get("sources", {}).get("rss_blogs", [])
    items: list[FetchedItem] = []
    errors: dict[str, str] = {}
    for feed_url in feeds:
        try:
            entries = _fresh(_parse_feed(_fetch_xml(feed_url)), RSS_MAX_AGE_DAYS)
        except Exception as exc:  # noqa: BLE001
            errors[feed_url] = f"{type(exc).__name__}: {exc}"
            continue
        for title, link, summary, published in entries[:RSS_PER_FEED]:
            items.append(FetchedItem(
                title=title,
                url=link,
                source="rss",
                description=summary,
                meta={"feed": feed_url, "published": published},
            ))
    return items, errors


def fetch_all(config: dict, token: str | None = None) -> dict:
    """Собирает всё включённое в config, раскладывает по источникам, сохраняет в БД.

    Returns per-source new-item counts plus a `source_errors` block carrying
    every request error, so a silently dead source shows up in the run log.
    `engine.max_items_per_day` caps total new items: a healthy day is dozens,
    not thousands, and synthesis cost scales with what lands in the table.
    """
    from engine.config import secret

    conn = init_db()
    sources_cfg = config.get("sources", {})
    if token is None:
        token = secret("GITHUB_TOKEN") or None

    fetches: list[tuple[str, bool, object]] = [
        ("github", bool(sources_cfg.get("github_trending", True)), fetch_github),
        ("hn", bool(sources_cfg.get("hackernews", True)), fetch_hacker_news),
    ]
    if sources_cfg.get("reddit_rss"):
        fetches.append(("reddit", True, fetch_reddit))
    if sources_cfg.get("npm_weekly"):
        fetches.append(("npm", True, fetch_npm_weekly))
    if sources_cfg.get("rss_blogs"):
        fetches.append(("rss", True, fetch_rss_blogs))

    daily_cap = int(config.get("engine", {}).get("max_items_per_day", 80))
    enabled = [f for f in fetches if f[1]]
    # Split the daily budget across enabled sources instead of first-come-first-served:
    # a global running total let github+hn starve npm and rss entirely, so two of
    # five configured sources silently contributed nothing.
    per_source = max(5, daily_cap // max(1, len(enabled)))
    results: dict[str, int] = {}
    errors: dict[str, str] = {}
    stored_today = 0

    for name, _enabled, fetcher in enabled:
        if name == "github":
            items, errs = fetcher(token=token)
        else:
            items, errs = fetcher()
        for key, detail in errs.items():
            errors[f"{name}:{key}"] = detail
        if len(items) > per_source:
            errors[f"{name}:cap"] = (
                f"{len(items)} fetched, kept {per_source} — "
                f"engine.max_items_per_day={daily_cap} split across "
                f"{len(enabled)} sources"
            )
            items = items[:per_source]
        stats = store_items(conn, items)
        results[name] = stats["new"]
        stored_today += stats["new"]
        if stats.get("failed"):
            errors[f"{name}:store"] = f"{stats['failed']} insert failures"

    results["stored_total"] = stored_today
    results["per_source_cap"] = per_source
    if stored_today > daily_cap:
        errors["daily_cap"] = f"{stored_today} > max_items_per_day={daily_cap}"
    if errors:
        results["source_errors"] = errors
    return results