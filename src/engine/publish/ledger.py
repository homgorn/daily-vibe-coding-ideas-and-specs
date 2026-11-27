"""Publish Ledger: one row per artifact per channel, always.

plan.md §3: no post goes out without a record. spec.md §Success requires
"100% of publications validated and recorded in the registry".

The `publish_ledger` table existed from migration 1 and stayed empty for the
life of the project while 10 specs went live on GitHub Pages — the registry was
counted in `cmd_status` and `cmd_dashboard` as a metric on a table that never
received a row. So: writes are idempotent per (artifact, channel), and the
latest attempt wins. That makes a daily run safe to repeat and keeps the table
from growing a row per day per artifact.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

PUBLISHED_STATUSES = ("validated", "approved", "queued", "sent", "published")
FAILED_STATUSES = ("failed", "rejected")

_ID_RE = re.compile(r"(\d+)")


def _artifact_id(path: Path) -> int:
    """Idea id from the filename stem or frontmatter `idea_id`.

    Fallback 0 means "unidentified": better a ledger row with id 0 than a
    silent omission, since the whole point is that nothing goes out unrecorded.
    """
    match = _ID_RE.match(path.stem)
    if match:
        return int(match.group(1))
    try:
        head = path.read_text(encoding="utf-8")[:600]
    except OSError:
        return 0
    match = re.search(r"^idea_id:\s*(\d+)", head, re.MULTILINE)
    return int(match.group(1)) if match else 0


def record_publish(
    conn,
    artifact_type: str,
    artifact_path: str | Path,
    *,
    channel: str,
    status: str,
    url: str = "",
    error: str = "",
) -> int:
    """Insert or update the ledger row for this artifact and channel."""
    path = Path(artifact_path)
    artifact_id = _artifact_id(path)
    relative = path.as_posix()

    row = conn.execute(
        "SELECT id FROM publish_ledger "
        "WHERE artifact_type = ? AND artifact_id = ? AND channel = ?",
        (artifact_type, artifact_id, channel),
    ).fetchone()

    published_at = (
        "datetime('now')" if status in ("sent", "published") else "NULL"
    )
    if row:
        conn.execute(
            "UPDATE publish_ledger SET status = ?, url = ?, error = ?, "
            f"published_at = CASE WHEN ? = 'sent' THEN datetime('now') "
            "ELSE published_at END "
            "WHERE id = ?",
            (status, url, error, status, row["id"]),
        )
        conn.commit()
        return row["id"]

    cur = conn.execute(
        "INSERT INTO publish_ledger "
        "(artifact_type, artifact_id, channel, status, url, error, created_at, published_at) "
        "VALUES (?, ?, ?, ?, ?, ?, datetime('now'), "
        + published_at + ")",
        (artifact_type, artifact_id, channel, status, url, error),
    )
    conn.commit()
    return cur.lastrowid


def record_site_build(conn, build: dict) -> int:
    """Record what the site build actually rendered.

    The site is the publication. `excluded_names` names exactly which artifacts
    the validation gate refused, so a drop is a ledger entry rather than a
    silent gap between the MD tree and the deployed HTML.
    """
    row_id = record_publish(
        conn, "site", f"site_{date.today().isoformat()}",
        channel=build.get("channel", "github_pages"),
        status="published",
        url=build.get("base_url", ""),
        error="; ".join(build.get("excluded_names", [])[:5]),
    )
    return row_id


def ledger_summary(conn) -> dict:
    """Counts by status, plus the failed rows the owner should look at."""
    by_status = {
        row["status"]: row["n"]
        for row in conn.execute(
            "SELECT status, COUNT(*) AS n FROM publish_ledger GROUP BY status"
        )
    }
    failed = [
        dict(row)
        for row in conn.execute(
            "SELECT artifact_type, artifact_id, channel, error "
            "FROM publish_ledger WHERE status IN ('failed', 'rejected') "
            "ORDER BY id DESC LIMIT 10"
        )
    ]
    total = sum(by_status.values())
    return {
        "total": total,
        "by_status": by_status,
        "failed_recent": failed,
        "coverage": (
            round(100 * by_status.get("published", 0) / total) if total else 0
        ),
    }