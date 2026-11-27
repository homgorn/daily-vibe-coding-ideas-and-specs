"""Dashboard data.json: the local and published pipeline view.

Lives in its own module rather than in `cli.py` because two callers need it:
the `dashboard` command, and `site.py` — which copies this file into the
deployed site. `dashboard/data.json` is gitignored, so a CI checkout does not
have it and a run that skips this step deploys a dashboard page with nothing to
load. Having it importable makes the site self-sufficient: `build_site`
regenerates it from `db/engine.db`, which *is* committed.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from engine.publish.ledger import ledger_summary

ROOT = Path(__file__).resolve().parents[3]


def _rel_path(raw: str | None, root: Path) -> str:
    if not raw:
        return ""
    try:
        return Path(raw).resolve().relative_to(root).as_posix()
    except (ValueError, OSError):
        return Path(raw).name


def collect(conn, root: Path | None = None) -> dict:
    """Read the dashboard payload out of the DB."""
    root = root or ROOT
    today = date.today().isoformat()

    data: dict = {
        "date": today,
        "counts": {},
        "recent_ideas": [],
        "recent_specs": [],
        "recent_items": [],
        "clusters": [],
        "tags": [],
        "last_run": None,
    }

    for table in ("items", "ideas", "specs", "clusters", "tags", "publish_ledger"):
        data["counts"][table] = conn.execute(
            f"SELECT COUNT(*) AS c FROM {table}"
        ).fetchone()["c"]
    data["counts"]["today_items"] = conn.execute(
        "SELECT COUNT(*) AS c FROM mentions WHERE day = ?", (today,)
    ).fetchone()["c"]
    data["counts"]["today_ideas"] = conn.execute(
        "SELECT COUNT(*) AS c FROM ideas WHERE created_at LIKE ?", (f"{today}%",)
    ).fetchone()["c"]

    for row in conn.execute("""
        SELECT id, title, summary, status, viability, origin, created_at
        FROM ideas ORDER BY created_at DESC LIMIT 20
    """):
        viability = json.loads(row["viability"]) if row["viability"] else {}
        data["recent_ideas"].append({
            "id": row["id"],
            "title": row["title"],
            "summary": row["summary"],
            "status": row["status"],
            "score": viability.get("score", 0),
            "basis": viability.get("basis", "unknown"),
            "origin": row["origin"],
            "date": row["created_at"][:10],
        })

    for row in conn.execute("""
        SELECT s.id, s.path, s.status, s.created_at, i.title as idea_title
        FROM specs s JOIN ideas i ON i.id = s.idea_id
        ORDER BY s.created_at DESC LIMIT 10
    """):
        data["recent_specs"].append({
            "id": row["id"],
            "path": _rel_path(row["path"], root),
            "status": row["status"],
            "idea_title": row["idea_title"],
            "date": row["created_at"][:10],
        })

    for row in conn.execute("""
        SELECT i.id, i.title, i.url, s.name AS source, m.day
        FROM items i
        JOIN mentions m ON m.item_id = i.id
        JOIN sources s ON s.id = i.source_id
        WHERE m.day = ?
        GROUP BY i.id
        ORDER BY i.id DESC LIMIT 15
    """, (today,)):
        data["recent_items"].append({
            "id": row["id"],
            "title": row["title"],
            "url": row["url"],
            "source": row["source"],
            "day": row["day"],
        })

    for row in conn.execute("""
        SELECT c.id, c.name, COUNT(ic.item_id) AS cnt
        FROM clusters c LEFT JOIN item_clusters ic ON c.id = ic.cluster_id
        GROUP BY c.id ORDER BY cnt DESC LIMIT 15
    """):
        data["clusters"].append(
            {"id": row["id"], "name": row["name"], "count": row["cnt"]}
        )

    for row in conn.execute("""
        SELECT t.name, COUNT(it.item_id) AS cnt
        FROM tags t LEFT JOIN item_tags it ON t.id = it.tag_id
        GROUP BY t.id ORDER BY cnt DESC LIMIT 30
    """):
        data["tags"].append({"name": row["name"], "count": row["cnt"]})

    data["ledger"] = ledger_summary(conn)

    last = conn.execute(
        "SELECT started_at, finished_at, status, phase FROM run_logs "
        "ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if last:
        data["last_run"] = dict(last)

    return data


def build_dashboard(conn, root: Path | None = None) -> dict:
    """Write dashboard/data.json and return the counters the CLI prints."""
    root = root or ROOT
    data = collect(conn, root)

    path = root / "dashboard" / "data.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    unscored = conn.execute(
        "SELECT COUNT(*) AS c FROM ideas "
        "WHERE viability IS NULL OR viability LIKE '%\"basis\": \"none\"%'"
    ).fetchone()["c"]

    return {
        "path": str(path),
        "ideas": data["counts"]["ideas"],
        "specs": data["counts"]["specs"],
        "today_items": data["counts"]["today_items"],
        "today_ideas": data["counts"]["today_ideas"],
        "ledger_rows": data["counts"]["publish_ledger"],
        "unscored_ideas": unscored,
    }