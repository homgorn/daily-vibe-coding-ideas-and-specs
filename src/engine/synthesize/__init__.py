"""Synthesize: LLM clustering → idea synthesis → grounded viability scoring.

Two LLM stages, two units of work (ADR-010):

    items(day) ──① cluster_items()──► topical clusters
                LLM, medium stage,        LLM, expensive stage, one call
                batches of 20 items       per cluster, returns 1-3 ideas
                                         each with its own viability

An idea and its viability come from the same call because the model holds the
source materials while scoring. A score produced without the sources in front
of it degrades into invention — which is exactly what the hardcoded `50` this
module used to emit was.

Grounding (constitution §1): the prompts forbid invented statistics, dates,
versions and URLs. Viability carries `basis`, `rationale` and `scored_at`. An
idea the LLM could not score is stored with `basis: "none"` and fails the
validation gate rather than publishing a fabricated number. Same contract as
`FALLBACK_MARKER` in spec generation (ADR-006).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from engine.providers import complete, get_provider, parse_json_object
from engine.store import write_idea, write_note
from engine.store.db import init_db

# An idea with no viability basis must not publish. `0` is a real score only
# when something scored it; `basis: none` is the marker the validator reads.
UNSCORED = {
    "market": 0,
    "competition": 0,
    "time_to_mvp": 0,
    "risk": 0,
    "score": 0,
    "confidence": 0,
    "basis": "none",
    "rationale": "",
    "scored_at": "",
}

SCORE_MIN, SCORE_MAX = 0, 100
CLUSTER_BATCH = 20
MAX_ITEMS_PER_CLUSTER = 15
MAX_IDEAS_PER_CLUSTER = 3
MAX_CLUSTER_ATTEMPTS = 2


@dataclass
class Cluster:
    id: int
    name: str
    item_ids: list[int]
    summary: str
    keywords: list[str]


@dataclass
class Idea:
    title: str
    summary: str
    origin: str
    cluster_id: int
    viability: dict
    tags: list[str]
    item_ids: list[int]
    problem: str = ""


def _clamp(value: Any, default: int = 0) -> int:
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(SCORE_MIN, min(SCORE_MAX, number))


def _clean(text: Any, limit: int = 400) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def idea_fingerprint(title: str, item_ids: list[int]) -> str:
    """Stable identity for a synthesized idea.

    A synthesized idea spans many sources and has no single `source_url`, so the
    old source_url dedup could not apply. Title plus its sorted source items:
    same idea from the same evidence is the same idea.
    """
    key = f"{title.strip().lower()}|{','.join(str(i) for i in sorted(item_ids))}"
    return hashlib.sha256(key.encode()).hexdigest()


def load_items_for_today(conn, limit: int = 400) -> list[dict]:
    rows = conn.execute(
        """
        SELECT i.*, s.name as source_name
        FROM items i
        JOIN mentions m ON i.id = m.item_id
        JOIN sources s ON i.source_id = s.id
        WHERE m.day = ?
        GROUP BY i.id
        ORDER BY i.id
        LIMIT ?
    """,
        (date.today().isoformat(), limit),
    ).fetchall()
    return [dict(r) for r in rows]


def _catalog(items: list[dict]) -> list[dict]:
    """Compact item view: clustering needs id, title and source, nothing else."""
    return [
        {
            "id": item["id"],
            "title": _clean(item.get("title"), 120),
            "source": item.get("source_name") or item.get("source") or "other",
        }
        for item in items
    ]


def _cluster_prompt(batch: list[dict]) -> str:
    catalog = json.dumps(_catalog(batch), ensure_ascii=False, indent=1)
    return (
        "Group these items into topical clusters for a daily product-ideas feed.\n\n"
        "Rules:\n"
        "- Group by SUBJECT MATTER, not by source. Two items about the same "
        "problem belong together even if one came from GitHub and one from a blog.\n"
        "- 2 to 6 clusters. Never more than 6. If an item fits nowhere, leave it out.\n"
        "- Cluster names are 2-4 words, lowercase, specific "
        "(e.g. 'local llm agents', 'spec driven development').\n"
        "- Each item id appears in at most one cluster.\n"
        "- summary: one sentence on what the cluster is about, from the items only.\n"
        "- keywords: 1-3 lowercase topic tags.\n"
        "- Never invent statistics, dates or claims. Describe only what titles say.\n\n"
        f"Items:\n{catalog}\n\n"
        "Return ONLY a JSON object, no prose, no fences:\n"
        '{"clusters": [{"name": "...", "summary": "...", "keywords": ["..."], '
        '"items": [1, 2, 3]}]}'
    )


def _fallback_clusters(items: list[dict]) -> list[Cluster]:
    """Group by source when the LLM is unavailable.

    Produces structure, not analysis: the ideas it yields carry
    `basis: "none"` and fail the validation gate. It exists so a provider
    outage is visible in the run log instead of being papered over with a
    fabricated score.
    """
    by_source: dict[str, list[int]] = {}
    for item in items:
        name = item.get("source_name") or item.get("source") or "other"
        by_source.setdefault(name, []).append(item["id"])
    return [
        Cluster(
            id=index,
            name=name.capitalize(),
            item_ids=ids[:MAX_ITEMS_PER_CLUSTER],
            summary=f"{len(ids)} items from {name}",
            keywords=[name.lower()],
        )
        for index, (name, ids) in enumerate(by_source.items(), start=1)
    ]


def cluster_items(items: list[dict], config: dict) -> tuple[list[Cluster], dict]:
    """LLM clustering in batches, falling back to source grouping."""
    errors: list[str] = []
    clusters: list[Cluster] = []
    next_id = 1

    for offset in range(0, len(items), CLUSTER_BATCH):
        batch = items[offset : offset + CLUSTER_BATCH]
        if len(batch) < 2:
            break
        payload = None
        for attempt in range(MAX_CLUSTER_ATTEMPTS):
            hint = (
                ""
                if attempt == 0
                else (
                    "\nThis is attempt 2. Your previous answer was cut off. "
                    "Be shorter: at most 4 clusters, one-line summaries, "
                    "and make sure the final } is present.\n"
                )
            )
            try:
                response = complete(
                    _cluster_prompt(batch) + hint,
                    stage="medium",
                    cache=False,
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"cluster batch {offset}: {exc}")
                break
            payload = parse_json_object(response.content)
            if payload and payload.get("clusters"):
                break
            errors.append(f"cluster batch {offset}: unparseable (attempt {attempt + 1})")

        if not payload:
            continue

        known = {item["id"] for item in batch}
        for raw in payload.get("clusters", []):
            if not isinstance(raw, dict):
                continue
            ids = [int(i) for i in raw.get("items", []) if isinstance(i, int) and i in known]
            ids = sorted(set(ids))
            name = _clean(raw.get("name"), 60)
            if len(ids) < 2 or not name:
                continue
            keywords = [
                _clean(k, 40).lower()
                for k in (raw.get("keywords") or [])
                if _clean(k, 40)
            ]
            clusters.append(Cluster(
                id=next_id,
                name=name,
                item_ids=ids[:MAX_ITEMS_PER_CLUSTER],
                summary=_clean(raw.get("summary"), 300),
                keywords=keywords[:3],
            ))
            next_id += 1

    if clusters:
        return clusters, {"errors": errors, "mode": "llm"}
    return _fallback_clusters(items), {"errors": errors, "mode": "source_fallback"}


def _synthesis_prompt(cluster: Cluster, items: list[dict]) -> str:
    materials = [
        {
            "ref": index,
            "title": _clean(item.get("title"), 200),
            "url": item.get("url", ""),
            "description": _clean(item.get("description"), 300),
            "source": item.get("source_name") or item.get("source") or "",
        }
        for index, item in enumerate(items)
    ]
    payload = json.dumps(materials, ensure_ascii=False, indent=1)
    return (
        f"From this cluster of developer/news items, derive product ideas worth building.\n\n"
        f"Cluster: {cluster.name}\n"
        f"Cluster summary: {cluster.summary}\n\n"
        "Write 1 to 3 DISTINCT product ideas. An idea is a product a small team "
        "could ship in 2-4 weeks. Ideas must be grounded in the materials: if "
        "the materials describe a gap, the idea fills that gap. Do not invent "
        "problems the materials do not show.\n\n"
        "For each idea:\n"
        f"- title: 4-10 words, a product, not a topic.\n"
        "- summary: 1-2 sentences on what it does and for whom.\n"
        "- problem: 2-3 sentences on the pain it removes, citing [source:N].\n"
        "- tags: 1-3 lowercase topic tags.\n"
        "- source_refs: the [source:N] numbers you actually used.\n"
        "- viability: score the idea 0-100 on market, competition (higher = less "
        "crowded), time_to_mvp (higher = faster), risk (higher = safer), plus an "
        "overall score and a confidence 0-100.\n"
        "  These are YOUR ESTIMATES from the materials' quality and the idea's "
        "uniqueness. Say so in rationale (1-2 sentences). Set confidence LOW when "
        "the materials are thin — confidence reflects evidence, not conviction.\n"
        "  NEVER state market sizes, revenue figures or statistics: the "
        "materials do not contain them, so you must not either.\n\n"
        f"Source materials:\n{payload}\n\n"
        "Return ONLY a JSON object, no prose, no fences:\n"
        '{"ideas": [{"title": "...", "summary": "...", "problem": "...", '
        '"tags": ["..."], "source_refs": [0], '
        '"viability": {"market": 0, "competition": 0, "time_to_mvp": 0, '
        '"risk": 0, "score": 0, "confidence": 0, "rationale": "..."}}]}'
    )


def _parse_idea(raw: Any, cluster: Cluster) -> Idea | None:
    if not isinstance(raw, dict):
        return None
    title = _clean(raw.get("title"), 90)
    summary = _clean(raw.get("summary"), 400)
    if not title or not summary:
        return None

    raw_viability = raw.get("viability")
    if not isinstance(raw_viability, dict):
        return None
    viability = {
        "market": _clamp(raw_viability.get("market")),
        "competition": _clamp(raw_viability.get("competition")),
        "time_to_mvp": _clamp(raw_viability.get("time_to_mvp")),
        "risk": _clamp(raw_viability.get("risk")),
        "score": _clamp(raw_viability.get("score")),
        "confidence": _clamp(raw_viability.get("confidence")),
        "basis": "llm",
        "rationale": _clean(raw_viability.get("rationale"), 300),
        "scored_at": datetime.now().isoformat(timespec="seconds"),
    }
    tags = [_clean(t, 40).lower() for t in (raw.get("tags") or []) if _clean(t, 40)]
    tags.extend(cluster.keywords)
    deduped: list[str] = []
    for tag in tags:
        if tag not in deduped:
            deduped.append(tag)

    return Idea(
        title=title,
        summary=summary,
        origin="research",
        cluster_id=cluster.id,
        viability=viability,
        tags=deduped[:6],
        item_ids=list(cluster.item_ids),
        problem=_clean(raw.get("problem"), 900),
    )


def synthesize_cluster(
    cluster: Cluster,
    items: list[dict],
) -> tuple[list[Idea], str | None]:
    """One LLM call: the cluster's ideas, each with its grounded viability."""
    try:
        response = complete(_synthesis_prompt(cluster, items), stage="expensive", cache=False)
    except Exception as exc:  # noqa: BLE001
        return [], str(exc)[:300]

    payload = parse_json_object(response.content)
    if not payload or not isinstance(payload.get("ideas"), list):
        return [], "unparseable or no ideas key"

    ideas = []
    for raw in payload["ideas"][:MAX_IDEAS_PER_CLUSTER]:
        idea = _parse_idea(raw, cluster)
        if idea:
            ideas.append(idea)
    if not ideas:
        return [], "no usable idea in payload"
    return ideas, None


def synthesize_ideas(clusters: list[Cluster], items: list[dict]) -> tuple[list[Idea], list[str]]:
    """Ideas per cluster. A cluster whose LLM call fails yields an unscored idea.

    The unscored idea is deliberate: it keeps the run honest and visible. It is
    stored with `basis: none`, fails the validation gate, and the next run
    retries it. Dropping it silently would make an outage look like a quiet day.
    """
    by_id = {item["id"]: item for item in items}
    ideas: list[Idea] = []
    errors: list[str] = []

    for cluster in clusters:
        cluster_items_list = [by_id[i] for i in cluster.item_ids if i in by_id]
        if len(cluster_items_list) < 2:
            continue
        produced, error = synthesize_cluster(cluster, cluster_items_list)
        if not produced:
            errors.append(f"{cluster.name}: {error}")
            first = cluster_items_list[0]
            ideas.append(Idea(
                title=_clean(first.get("title"), 90) or cluster.name,
                summary=_clean(first.get("description"), 300) or cluster.summary,
                origin="research",
                cluster_id=cluster.id,
                viability=dict(UNSCORED),
                tags=cluster.keywords[:3],
                item_ids=list(cluster.item_ids),
            ))
            continue
        ideas.extend(produced)
    return ideas, errors


def save_clusters(conn, clusters: list[Cluster]) -> dict[int, int]:
    cluster_id_map: dict[int, int] = {}
    for cluster in clusters:
        row = conn.execute(
            "SELECT id FROM clusters WHERE name = ?", (cluster.name,)
        ).fetchone()
        if row:
            db_id = row["id"]
        else:
            cur = conn.execute(
                "INSERT INTO clusters (name, created_at) VALUES (?, datetime('now', 'localtime'))",
                (cluster.name,),
            )
            db_id = cur.lastrowid
        cluster_id_map[cluster.id] = db_id
        for item_id in cluster.item_ids:
            # item_clusters has a foreign key to items. The LLM can return an id
            # for an item that was not persisted, and one bad reference must not
            # abort the whole run.
            exists = conn.execute(
                "SELECT 1 FROM items WHERE id = ?", (item_id,)
            ).fetchone()
            if not exists:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO item_clusters (item_id, cluster_id) VALUES (?, ?)",
                (item_id, db_id),
            )
    conn.commit()
    return cluster_id_map


def link_item_tags(conn, item_ids: list[int], tags: list[str]) -> int:
    """Attach tags to every source item.

    `save_ideas` used to insert into `tags` and stop, leaving `item_tags` empty:
    0 rows against 4 tag names. `spec.load_idea()` reads tags through
    `item_tags`, so every spec published with `tags: []`, tag indexes held
    nothing, and JSON-LD keywords were never filled.
    """
    linked = 0
    for tag in tags:
        name = _clean(tag, 40).lower()
        if not name:
            continue
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()["id"]
        for item_id in item_ids:
            cur = conn.execute(
                "INSERT OR IGNORE INTO item_tags (item_id, tag_id) VALUES (?, ?)",
                (item_id, tag_id),
            )
            linked += cur.rowcount
    conn.commit()
    return linked


def save_ideas(
    conn,
    ideas: list[Idea],
    cluster_map: dict[int, int],
) -> list[dict]:
    """Persist ideas with cluster, fingerprint, sources and tags.

    Returns one record per input idea with `id` and `created` (False when the
    fingerprint already existed), so the caller can report real counts instead
    of assuming every candidate became a row.
    """
    saved: list[dict] = []
    for idea in ideas:
        fingerprint = idea_fingerprint(idea.title, idea.item_ids)
        existing = conn.execute(
            "SELECT id FROM ideas WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        if existing:
            idea_id = existing["id"]
            created = False
            conn.execute(
                "UPDATE ideas SET viability = ?, summary = ?, cluster_id = ? WHERE id = ?",
                (
                    json.dumps(idea.viability, ensure_ascii=False),
                    idea.summary,
                    cluster_map.get(idea.cluster_id),
                    idea_id,
                ),
            )
        else:
            db_cluster = cluster_map.get(idea.cluster_id)
            cur = conn.execute(
                """
                INSERT INTO ideas
                    (item_id, cluster_id, fingerprint, title, summary, origin,
                     source_url, status, viability, created_at)
                VALUES (?, ?, ?, ?, ?, ?, '', 'new', ?, datetime('now', 'localtime'))
                """,
                (
                    idea.item_ids[0] if idea.item_ids else None,
                    db_cluster,
                    fingerprint,
                    idea.title,
                    idea.summary,
                    idea.origin,
                    json.dumps(idea.viability, ensure_ascii=False),
                ),
            )
            idea_id = cur.lastrowid
            created = True

        for item_id in idea.item_ids:
            conn.execute(
                "INSERT OR IGNORE INTO idea_sources (idea_id, item_id) VALUES (?, ?)",
                (idea_id, item_id),
            )
        link_item_tags(conn, idea.item_ids, idea.tags)
        saved.append({"id": idea_id, "created": created, "title": idea.title})
    conn.commit()
    return saved


def render_idea_artifact(idea: Idea, idea_id: int, tags: list[str]) -> str:
    lines = [
        "## Idea",
        "",
        idea.summary,
        "",
    ]
    if idea.problem:
        lines += ["### Problem", "", idea.problem, ""]
    if idea.viability.get("basis") == "llm":
        lines += [
            "### Viability",
            "",
            f"- score: {idea.viability['score']}/100 "
            f"(confidence {idea.viability['confidence']}%)",
            f"- market: {idea.viability['market']}",
            f"- competition: {idea.viability['competition']}",
            f"- time to MVP: {idea.viability['time_to_mvp']}",
            f"- risk: {idea.viability['risk']}",
        ]
        if idea.viability.get("rationale"):
            lines.append(f"- rationale: {idea.viability['rationale']}")
    else:
        lines += [
            "### Viability",
            "",
            "Not scored: the model did not return an assessment for this idea. "
            "It stays unpublished rather than carrying a fabricated score.",
        ]
    if tags:
        lines += ["", "### Topics", "", ", ".join(tags)]
    return "\n".join(lines) + "\n"


def write_idea_artifacts(saved: list[dict], ideas: list[Idea]) -> list[str]:
    paths: list[str] = []
    for record, idea in zip(saved, ideas):
        path = write_idea({
            "id": record["id"],
            "title": idea.title,
            "summary": idea.summary,
            "origin": idea.origin,
            "status": "new",
            "viability": idea.viability,
            "tags": idea.tags,
            "related": [],
            "content": render_idea_artifact(idea, record["id"], idea.tags),
        })
        paths.append(str(path))
    return paths


def run_synthesis(config: dict) -> dict:
    conn = init_db()
    items = load_items_for_today(conn)
    if not items:
        return {"clusters": 0, "ideas": 0, "created": 0, "error": "No items for today"}

    registry = get_provider(config)
    clusters, cluster_info = cluster_items(items, config)
    cluster_map = save_clusters(conn, clusters)

    ideas, synthesis_errors = synthesize_ideas(clusters, items)
    saved = save_ideas(conn, ideas, cluster_map)
    write_idea_artifacts(saved, ideas)

    scored = sum(1 for i in ideas if i.viability.get("basis") == "llm")
    created = sum(1 for record in saved if record["created"])

    lines = [
        f"# Synthesis Report {date.today().isoformat()}",
        "",
        f"Items today: {len(items)}",
        f"Clusters: {len(clusters)} (mode: {cluster_info.get('mode')})",
        f"Ideas: {len(ideas)} ({created} new, {scored} scored)",
        "",
        "## Clusters",
    ]
    for cluster in clusters:
        lines.append(f"- **{cluster.name}** ({len(cluster.item_ids)} items) — {cluster.summary}")
    lines += ["", "## Ideas"]
    for record, idea in zip(saved, ideas):
        basis = idea.viability.get("basis")
        mark = "" if record["created"] else " (existing)"
        lines.append(
            f"- **{idea.title}** (ID: {record['id']}) — "
            f"{idea.viability.get('score', 0)}/100, basis={basis}{mark}"
        )
    if cluster_info.get("errors") or synthesis_errors:
        lines += ["", "## Problems"]
        lines.extend(f"- {e}" for e in cluster_info.get("errors", []))
        lines.extend(f"- {e}" for e in synthesis_errors)
    write_note("\n".join(lines) + "\n", f"synthesis-{date.today().isoformat()}", "synthesis")

    return {
        "clusters": len(clusters),
        "ideas": len(ideas),
        "created": created,
        "scored": scored,
        "unscored": len(ideas) - scored,
        "cluster_mode": cluster_info.get("mode"),
        "idea_ids": [record["id"] for record in saved],
        "errors": (cluster_info.get("errors", []) + synthesis_errors)[:10],
    }