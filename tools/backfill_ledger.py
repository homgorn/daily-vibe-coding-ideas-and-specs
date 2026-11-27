"""One-off backfill of the publish ledger for artifacts published before ADR-010.

The ledger table existed from migration 1 but no code wrote to it until
2026-11-27, while 11 ideas and 11 specs were already live on GitHub Pages.
This records those historical publications so `spec.md` §Success ("100% of
publications recorded") can be measured honestly from the current snapshot.

Idempotent: record_publish() updates the existing row instead of appending.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine.publish.ledger import record_publish  # noqa: E402
from engine.store import PUBLISH_DIR  # noqa: E402
from engine.store.db import init_db  # noqa: E402


def main() -> int:
    conn = init_db()
    counts = {"idea": 0, "spec": 0}
    for kind in ("ideas", "specs"):
        artifact_type = "spec" if kind == "specs" else "idea"
        folder = PUBLISH_DIR / "en" / kind
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.md")):
            record_publish(
                conn,
                artifact_type,
                path,
                channel="github_pages",
                status="published",
                url=f"https://homgorn.github.io/daily-vibe-coding-ideas-and-specs/{kind}/{path.stem}",
            )
            counts[artifact_type] += 1

    total = conn.execute("SELECT COUNT(*) AS c FROM publish_ledger").fetchone()["c"]
    print(f"backfilled: {counts}, total ledger rows: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())