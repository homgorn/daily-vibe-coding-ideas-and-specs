"""SQLite knowledge graph for research: entities, triples, evidence.

Markdown in research/ is for humans; this DB is for lookup and cross-links.
Seeded from `research/2026-11-27-knowledge-graph.md`. Every triple carries
evidence_kind (measured|reported|derived), a source URL and an observation date,
so a claim can be checked against its origin.

Usage:
    python tools/knowledge_graph.py seed
    python tools/knowledge_graph.py query DailyVibeSpec
    python tools/knowledge_graph.py query --predicate competes_with
    python tools/knowledge_graph.py stats
    python tools/knowledge_graph.py add --subject X --predicate Y --object Z \
        --evidence-kind derived --confidence 8 --note "..."
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "knowledge.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS entities (
    id          INTEGER PRIMARY KEY,
    kind        TEXT NOT NULL,
    name        TEXT NOT NULL UNIQUE,
    note        TEXT,
    confidence  INTEGER NOT NULL DEFAULT 7
);
CREATE TABLE IF NOT EXISTS triples (
    id             INTEGER PRIMARY KEY,
    subject        TEXT NOT NULL,
    predicate      TEXT NOT NULL,
    object         TEXT NOT NULL,
    confidence     INTEGER NOT NULL DEFAULT 7,
    evidence_kind  TEXT NOT NULL DEFAULT 'derived',
    source_url     TEXT,
    observed_at    TEXT NOT NULL,
    note           TEXT,
    UNIQUE (subject, predicate, object, observed_at)
);
CREATE TABLE IF NOT EXISTS evidence (
    id           INTEGER PRIMARY KEY,
    claim        TEXT NOT NULL,
    kind         TEXT NOT NULL,
    source_url   TEXT,
    observed_at  TEXT NOT NULL,
    confidence   INTEGER NOT NULL DEFAULT 7
);
CREATE INDEX IF NOT EXISTS triples_subject ON triples(subject);
CREATE INDEX IF NOT EXISTS triples_predicate ON triples(predicate);
CREATE INDEX IF NOT EXISTS triples_object ON triples(object);
"""

SEED_ENTITIES = [
    ("Product", "DailyVibeSpec", 10, "Open-source daily idea-to-spec engine"),
    ("Product", "Vibe Code Vibes", 10, "Direct competitor: idea generator + build pack"),
    ("Product", "The Rundown AI", 9, "Largest daily AI newsletter"),
    ("Product", "TLDR AI", 9, "Technical daily AI newsletter"),
    ("Organization", "Princeton University", 10, "GEO paper authors"),
    ("Organization", "OpenRouter", 10, "LLM provider, free tier"),
    ("Source", "GitHub Search API", 10, "Repository signal"),
    ("Source", "Hacker News", 10, "topstories JSON"),
    ("Source", "Reddit RSS", 9, "4 subreddits, 429 on 3"),
    ("Source", "npm registry search", 10, "Weekly download counts"),
    ("Source", "RSS blogs", 10, "GitHub/OpenAI/Vercel/Simon Willison"),
    ("Concept", "GEO", 10, "Generative Engine Optimization"),
    ("Concept", "AEO", 10, "Answer Engine Optimization"),
    ("Concept", "answer-first", 10, "40-60 word self-contained answer"),
    ("Concept", "grounded viability", 10, "score with basis, rationale, scored_at"),
    ("Paper", "GEO: Generative Engine Optimization", 10, "KDD 2024, arXiv:2311.09735"),
    ("Domain", "dailyvibespec.com", 10, "AVAILABLE per RDAP"),
    ("Domain", "ideaspecdaily.com", 10, "AVAILABLE per RDAP"),
    ("Domain", "vibespec.com", 10, "REGISTERED per RDAP"),
    ("Decision", "ADR-010", 10, "LLM synthesis and grounded viability"),
    ("Decision", "ADR-011", 10, "Test output isolation"),
    ("Decision", "ADR-012", 10, "Nine validation agents"),
    ("Metric", "OpenRouter free quota", 10, "1000 requests/day, reset 2026-11-28T00:00Z"),
]

OBSERVED = date.today().isoformat()
RESEARCH = "https://github.com/homgorn/daily-vibe-coding-ideas-and-specs/blob/main/research/2026-11-27-market-and-competitors.md"

SEED_TRIPLES = [
    ("DailyVibeSpec", "competes_with", "Vibe Code Vibes", 9, "derived", RESEARCH),
    ("DailyVibeSpec", "differs_from", "AI newsletter", 9, "derived", RESEARCH),
    ("DailyVibeSpec", "uses_source", "GitHub Search API", 10, "measured", ""),
    ("DailyVibeSpec", "uses_source", "Hacker News", 10, "measured", ""),
    ("DailyVibeSpec", "uses_source", "Reddit RSS", 9, "measured", ""),
    ("DailyVibeSpec", "uses_source", "npm registry search", 10, "measured", ""),
    ("DailyVibeSpec", "uses_source", "RSS blogs", 10, "measured", ""),
    ("DailyVibeSpec", "produces", "grounded viability", 10, "measured", ""),
    ("DailyVibeSpec", "produces", "agent-ready spec", 9, "measured", ""),
    ("DailyVibeSpec", "produces", "publish_ledger row", 10, "measured", ""),
    ("Vibe Code Vibes", "measures", "149 ideas, 11 categories", 10, "reported", "https://vibecodevibes.com/"),
    ("Vibe Code Vibes", "measures", "7 live sources", 10, "reported", "https://vibecodevibes.com/resources/github-trending"),
    ("Vibe Code Vibes", "measures", "4 free generations/month, Pro $9", 10, "reported", "https://vibecodevibes.com/"),
    ("The Rundown AI", "measures", "1.7M subscribers", 8, "reported", "https://doomers.ai/guides/best-ai-newsletters"),
    ("TLDR AI", "measures", "1.15M subscribers", 9, "reported", "https://doomers.ai/guides/best-ai-newsletters"),
    ("GEO: Generative Engine Optimization", "enables", "up to 40% citation lift", 10, "reported", "https://arxiv.org/abs/2311.09735"),
    ("GEO: Generative Engine Optimization", "cites", "Princeton University", 10, "reported", "https://arxiv.org/abs/2311.09735"),
    ("answer-first", "enables", "citation in first 30% of page", 8, "reported", "https://aithinkerlab.com/generative-engine-optimization-2026/"),
    ("answer-first", "measures", "40-60 word direct answer", 9, "reported", "https://www.yozigo.ai/blogs/how-to-structure-content-for-ai-citations"),
    ("dailyvibespec.com", "available_as", "domain", 10, "measured", "https://rdap.org/domain/dailyvibespec.com"),
    ("ideaspecdaily.com", "available_as", "domain", 10, "measured", "https://rdap.org/domain/ideaspecdaily.com"),
    ("vibespec.com", "blocks_until", "registered", 10, "measured", "https://rdap.org/domain/vibespec.com"),
    ("ADR-010", "gates", "unscored idea publication", 10, "measured", ""),
    ("ADR-011", "gates", "test writes to tracked index/", 10, "measured", ""),
    ("ADR-012", "confirms", "9 validation agents", 10, "measured", ""),
    ("OpenRouter free quota", "blocks_until", "1000 requests/day", 10, "measured", ""),
]

SEED_EVIDENCE = [
    ("GitHub Search API delivered 91 repos with a valid token; 8-14 without", "measured", "", 10),
    ("OpenRouter free tier returned 429 with X-RateLimit-Reset 2026-11-28T00:00Z", "measured", "", 10),
    ("Vibe Code Vibes reports 149 ideas across 11 categories", "reported", "https://vibecodevibes.com/", 10),
    ("GEO methods lift AI citation visibility up to 40%", "reported", "https://arxiv.org/abs/2311.09735", 10),
    ("dailyvibespec.com is unregistered per RDAP", "measured", "https://rdap.org/domain/dailyvibespec.com", 10),
    ("Daily AI newsletters cover news, not what to build", "derived", RESEARCH, 9),
]


def connect() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def seed(conn) -> dict:
    for kind, name, confidence, note in SEED_ENTITIES:
        conn.execute(
            "INSERT OR IGNORE INTO entities (kind, name, note, confidence) VALUES (?, ?, ?, ?)",
            (kind, name, note, confidence),
        )
    for subject, predicate, obj, confidence, kind, url in SEED_TRIPLES:
        conn.execute(
            "INSERT OR IGNORE INTO triples "
            "(subject, predicate, object, confidence, evidence_kind, source_url, observed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (subject, predicate, obj, confidence, kind, url, OBSERVED),
        )
    for claim, kind, url, confidence in SEED_EVIDENCE:
        conn.execute(
            "INSERT OR IGNORE INTO evidence (claim, kind, source_url, observed_at, confidence) "
            "VALUES (?, ?, ?, ?, ?)",
            (claim, kind, url, OBSERVED, confidence),
        )
    conn.commit()
    return {
        "entities": conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0],
        "triples": conn.execute("SELECT COUNT(*) FROM triples").fetchone()[0],
        "evidence": conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0],
    }


def query(conn, term: str | None, predicate: str | None) -> list[dict]:
    clauses = []
    params: list[str] = []
    if term:
        clauses.append("(subject LIKE ? OR object LIKE ?)")
        params += [f"%{term}%", f"%{term}%"]
    if predicate:
        clauses.append("predicate = ?")
        params.append(predicate)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    rows = conn.execute(
        "SELECT subject, predicate, object, confidence, evidence_kind, source_url, observed_at "
        "FROM triples" + where + " ORDER BY confidence DESC, subject",
        params,
    ).fetchall()
    return [dict(row) for row in rows]


def stats(conn) -> dict:
    return {
        "entities": conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0],
        "triples": conn.execute("SELECT COUNT(*) FROM triples").fetchone()[0],
        "evidence": conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0],
        "by_kind": {
            row["evidence_kind"]: row["n"]
            for row in conn.execute(
                "SELECT evidence_kind, COUNT(*) AS n FROM triples GROUP BY evidence_kind"
            )
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="knowledge_graph")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("seed")
    query_p = sub.add_parser("query")
    query_p.add_argument("term", nargs="?")
    query_p.add_argument("--predicate")
    sub.add_parser("stats")
    add_p = sub.add_parser("add")
    add_p.add_argument("--subject", required=True)
    add_p.add_argument("--predicate", required=True)
    add_p.add_argument("--object", required=True)
    add_p.add_argument("--evidence-kind", default="derived",
                       choices=("measured", "reported", "derived"))
    add_p.add_argument("--confidence", type=int, default=7)
    add_p.add_argument("--source-url", default="")
    add_p.add_argument("--note", default="")
    args = parser.parse_args()

    conn = connect()
    if args.action == "seed":
        print("seeded:", seed(conn))
    elif args.action == "stats":
        print("stats:", stats(conn))
    elif args.action == "query":
        rows = query(conn, args.term, args.predicate)
        print(f"{len(rows)} triple(s)")
        for row in rows:
            print(
                f"  [{row['confidence']}/10 {row['evidence_kind']}] "
                f"{row['subject']} --{row['predicate']}--> {row['object']}"
                + (f"  ({row['source_url']})" if row["source_url"] else "")
            )
    elif args.action == "add":
        conn.execute(
            "INSERT OR REPLACE INTO triples "
            "(subject, predicate, object, confidence, evidence_kind, source_url, observed_at, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (args.subject, args.predicate, args.object, args.confidence,
             args.evidence_kind, args.source_url, date.today().isoformat(), args.note),
        )
        conn.commit()
        print("added triple")
    return 0


if __name__ == "__main__":
    sys.exit(main())