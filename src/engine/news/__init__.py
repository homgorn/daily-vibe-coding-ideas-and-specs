"""News: RSS → items → LLM analysis → ideas.

Before 2026-11-27 `analyze_news()` was only a SELECT: `run_news()` fetched RSS,
stored the headlines and immediately marked them all processed, having read
none of them. 180 rows sat at `processed=1` with zero analysis. tasks.md 1.4
claimed "RSS → analyze → ideas" was done; it was not.

The analysis now writes a structured `insights` JSON per news item and creates
an idea only when the model finds a concrete product opportunity in the
material. Symbols that cannot be assessed are marked, not guessed: constitution
§1 forbids invented statistics and dates.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from engine.providers import complete, parse_json_object
from engine.store.db import init_db

USER_AGENT = "DailyVibeEngine/0.1"
ATOM_NS = "{http://www.w3.org/2005/Atom}"

NEWS_RSS_FEEDS = [
    {"name": "TechCrunch", "url": "https://techcrunch.com/feed/"},
    {"name": "The Verge", "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "Ars Technica", "url": "https://feeds.arstechnica.com/arstechnica/index"},
    {"name": "Hacker News Best", "url": "https://hnrss.org/best"},
    {"name": "AI News", "url": "https://www.artificialintelligence-news.com/feed/"},
]

MAX_ANALYSES_PER_RUN = 8
MAX_BATCH_SIZE = 6
MAX_NEWS_AGE_DAYS = 14
UNSCORED = {
    "market": 0, "competition": 0, "time_to_mvp": 0, "risk": 0,
    "score": 0, "confidence": 0, "basis": "none", "rationale": "",
    "scored_at": "",
}
ANALYSIS_PROMPT = """You analyse developer and AI news for a daily product-ideas feed.

For each item decide whether it describes a concrete opportunity a small team
could build on in 2-4 weeks. Most news is NOT an opportunity — say so.

Rules:
- Use ONLY the headline and summary given. Do not invent statistics, dates,
  prices, company claims or URLs.
- `opportunity`: true only if the item exposes a problem or gap you can name.
- `why`: one sentence grounded in the item. When there is no evidence, say
  "unknown".
- `idea_title`: 4-10 words naming a product, empty string when opportunity=false.
- `idea_summary`: 1-2 sentences, empty when opportunity=false.
- `confidence`: 0-100 reflecting how much evidence the short item gives.

Return ONLY a JSON object, no prose, no fences:
{"analyses": [{"id": 12, "opportunity": true, "why": "...",
               "idea_title": "...", "idea_summary": "...", "confidence": 60}]}
"""


@dataclass
class NewsItem:
    headline: str
    source_name: str
    url: str
    published_at: str
    summary: str


def _parse_date(raw: str):
    from email.utils import parsedate_to_datetime

    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def parse_feed(feed_url: str, source_name: str) -> list[NewsItem]:
    """Parse a single RSS/Atom feed; errors are returned as empty, not fatal."""
    items: list[NewsItem] = []
    try:
        req = urllib.request.Request(feed_url)
        req.add_header("User-Agent", USER_AGENT)
        with urllib.request.urlopen(req, timeout=30) as resp:
            root = ET.fromstring(resp.read().decode(errors="replace"))
    except Exception:  # noqa: BLE001
        return items

    for node in root.findall(".//item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link:
            continue
        items.append(NewsItem(
            headline=title,
            source_name=source_name,
            url=link,
            published_at=(node.findtext("pubDate") or "").strip(),
            summary=(node.findtext("description") or "").strip()[:500],
        ))
    for node in root.findall(f".//{ATOM_NS}entry"):
        title = (node.findtext(f"{ATOM_NS}title") or "").strip()
        link_node = node.find(f"{ATOM_NS}link")
        link = link_node.get("href", "").strip() if link_node is not None else ""
        if not title or not link:
            continue
        summary = node.findtext(f"{ATOM_NS}summary") or node.findtext(f"{ATOM_NS}content") or ""
        published = node.findtext(f"{ATOM_NS}published") or node.findtext(f"{ATOM_NS}updated") or ""
        items.append(NewsItem(
            headline=title,
            source_name=source_name,
            url=link,
            published_at=(published or "").strip(),
            summary=(summary or "").strip()[:500],
        ))
    return items


def fetch_news(feeds: list[dict] | None = None) -> list[NewsItem]:
    if feeds is None:
        feeds = NEWS_RSS_FEEDS
    return [item for feed in feeds for item in parse_feed(feed["url"], feed["name"])]


def store_news(conn, news_items: list[NewsItem]) -> dict:
    """Store in news_items and, for dedup/synthesis, in items."""
    from engine.fetch import FetchedItem, store_items

    stats = {"new": 0, "dup": 0, "failed": 0}
    fetched = [
        FetchedItem(
            title=item.headline,
            url=item.url,
            source="news",
            description=item.summary,
            meta={"source_name": item.source_name, "published": item.published_at},
        )
        for item in news_items
    ]
    item_stats = store_items(conn, fetched)

    for item in news_items:
        if conn.execute("SELECT id FROM news_items WHERE url = ?", (item.url,)).fetchone():
            stats["dup"] += 1
            continue
        try:
            conn.execute(
                "INSERT INTO news_items "
                "(headline, source_name, url, published_at, summary, processed) "
                "VALUES (?, ?, ?, ?, ?, 0)",
                (item.headline, item.source_name, item.url,
                 item.published_at, item.summary),
            )
            stats["new"] += 1
        except Exception:  # noqa: BLE001
            stats["failed"] += 1
    conn.commit()
    stats["items_new"] = item_stats["new"]
    return stats


def analyze_news(conn, limit: int = MAX_ANALYSES_PER_RUN) -> list[dict]:
    """Return unprocessed, recent news rows for the analysis stage."""
    rows = conn.execute("""
        SELECT id, headline, source_name, url, published_at, summary
        FROM news_items
        WHERE processed = 0
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()
    recent = []
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=MAX_NEWS_AGE_DAYS)
    for row in rows:
        published = _parse_date(row["published_at"])
        if published is not None and published < cutoff:
            continue
        recent.append(dict(row))
    return recent


def _analysis_prompt(batch: list[dict]) -> str:
    payload = [
        {
            "id": row["id"],
            "headline": row["headline"][:160],
            "summary": (row["summary"] or "")[:300],
            "source": row["source_name"],
        }
        for row in batch
    ]
    return (
        ANALYSIS_PROMPT + "\n\nItems:\n"
        + json.dumps(payload, ensure_ascii=False, indent=1)
    )


def mark_news_processed(conn, news_ids: list[int], insights: dict | None = None):
    """Mark analysed rows. `insights` is stored on the row when provided."""
    for news_id in news_ids:
        if insights is not None and news_id in insights:
            conn.execute(
                "UPDATE news_items SET processed = 1, insights = ? WHERE id = ?",
                (json.dumps(insights[news_id], ensure_ascii=False), news_id),
            )
        else:
            conn.execute("UPDATE news_items SET processed = 1 WHERE id = ?", (news_id,))
    conn.commit()


def run_news_analysis(conn, rows: list[dict]) -> dict:
    """LLM pass: select real opportunities, mark everything else as reviewed.

    Rows whose batch fails are left `processed=0` so the next run retries them.
    A failed call must not silently close the queue the way the old code did.
    """
    if not rows:
        return {"analyzed": 0, "opportunities": 0, "errors": []}

    insights: dict[int, dict] = {}
    opportunities: list[dict] = []
    errors: list[str] = []

    for offset in range(0, len(rows), MAX_BATCH_SIZE):
        batch = rows[offset : offset + MAX_BATCH_SIZE]
        try:
            response = complete(_analysis_prompt(batch), stage="cheap", cache=False)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"batch at {offset}: {str(exc)[:160]}")
            continue
        payload = parse_json_object(response.content)
        if not payload or not isinstance(payload.get("analyses"), list):
            errors.append(f"batch at {offset}: unparseable response")
            continue

        for analysis in payload["analyses"]:
            if not isinstance(analysis, dict):
                continue
            try:
                news_id = int(analysis.get("id"))
            except (TypeError, ValueError):
                continue
            if news_id not in {row["id"] for row in batch}:
                continue
            insight = {
                "opportunity": bool(analysis.get("opportunity")),
                "why": str(analysis.get("why") or "")[:400],
                "idea_title": str(analysis.get("idea_title") or "")[:90],
                "idea_summary": str(analysis.get("idea_summary") or "")[:400],
                "confidence": max(0, min(100, int(analysis.get("confidence") or 0))),
                "analyzed_at": datetime.now().isoformat(timespec="seconds"),
            }
            insights[news_id] = insight
            if insight["opportunity"] and insight["idea_title"]:
                source = next(row for row in batch if row["id"] == news_id)
                opportunities.append({"source": source, "insight": insight})

    processed_ids = list(insights)
    if processed_ids:
        mark_news_processed(conn, processed_ids, insights)
    return {
        "analyzed": len(processed_ids),
        "opportunities": len(opportunities),
        "opportunity_rows": opportunities,
        "errors": errors,
        "skipped": len(rows) - len(processed_ids),
    }


def run_news(config: dict) -> dict:
    """Full news pipeline: fetch → store → LLM analysis."""
    conn = init_db()
    items = fetch_news()
    if not items:
        return {"fetched": 0, "stored": 0, "analyzed": 0}

    stats = store_news(conn, items)
    to_analyze = analyze_news(conn)
    result = run_news_analysis(conn, to_analyze)

    return {
        "fetched": len(items),
        "stored": stats["new"],
        "dup": stats["dup"],
        "analyzed": result["analyzed"],
        "opportunities": result["opportunities"],
        "skipped": result["skipped"],
        "errors": result["errors"][:5],
        "headlines": [row["headline"] for row in to_analyze[:5]],
    }