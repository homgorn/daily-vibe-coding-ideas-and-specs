"""Tests for the publish ledger: nothing ships without a row.

plan.md §3 requires a record for every publication; spec.md §Success requires
100% coverage. The table existed from migration 1 and stayed empty while specs
went live on GitHub Pages, so it is counted in `status` output as a metric on a
table that never received a row.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine.publish.ledger import (  # noqa: E402
    _artifact_id,
    ledger_summary,
    record_publish,
    record_site_build,
)
from engine.store.db import init_db  # noqa: E402


def _spec(tmp_path: Path, idea_id: int = 7) -> Path:
    path = tmp_path / f"{idea_id}_some-idea.md"
    path.write_text(
        f"---\nidea_id: {idea_id}\ntitle: \"Some Idea\"\n---\n\nbody\n",
        encoding="utf-8",
    )
    return path


def test_record_publish_inserts_a_row(tmp_path):
    conn = init_db(tmp_path / "ledger.db")
    row_id = record_publish(
        conn, "spec", _spec(tmp_path), channel="github_pages", status="validated"
    )
    assert row_id > 0
    rows = conn.execute("SELECT * FROM publish_ledger").fetchall()
    assert len(rows) == 1
    assert rows[0]["status"] == "validated"
    assert rows[0]["artifact_id"] == 7


def test_record_publish_is_idempotent_per_artifact_and_channel(tmp_path):
    """A daily run must not append a row per day per artifact."""
    conn = init_db(tmp_path / "ledger2.db")
    spec = _spec(tmp_path)
    for _ in range(3):
        record_publish(conn, "spec", spec, channel="github_pages", status="validated")
    assert conn.execute("SELECT COUNT(*) AS c FROM publish_ledger").fetchone()["c"] == 1


def test_status_transitions_update_in_place(tmp_path):
    conn = init_db(tmp_path / "ledger3.db")
    spec = _spec(tmp_path)
    record_publish(conn, "spec", spec, channel="github_pages", status="validated")
    record_publish(conn, "spec", spec, channel="github_pages", status="failed", error="gate")
    row = conn.execute("SELECT * FROM publish_ledger").fetchone()
    assert row["status"] == "failed"
    assert row["error"] == "gate"


def test_different_channels_are_separate_rows(tmp_path):
    conn = init_db(tmp_path / "ledger4.db")
    spec = _spec(tmp_path)
    record_publish(conn, "spec", spec, channel="github_pages", status="published")
    record_publish(conn, "spec", spec, channel="wordpress", status="draft")
    assert conn.execute("SELECT COUNT(*) AS c FROM publish_ledger").fetchone()["c"] == 2


def test_published_stamps_the_timestamp(tmp_path):
    conn = init_db(tmp_path / "ledger5.db")
    spec = _spec(tmp_path)
    record_publish(conn, "spec", spec, channel="github_pages", status="published")
    row = conn.execute("SELECT published_at FROM publish_ledger").fetchone()
    assert row["published_at"] is not None


def test_artifact_id_reads_frontmatter_when_stem_has_no_number(tmp_path):
    path = tmp_path / "no-number-here.md"
    path.write_text("---\nidea_id: 42\n---\nbody", encoding="utf-8")
    assert _artifact_id(path) == 42


def test_artifact_id_falls_back_to_zero_not_an_exception(tmp_path):
    path = tmp_path / "unreadable.md"
    path.write_text("no frontmatter at all", encoding="utf-8")
    assert _artifact_id(path) == 0


def test_ledger_summary_counts_and_coverage(tmp_path):
    conn = init_db(tmp_path / "ledger6.db")
    good = _spec(tmp_path, 1)
    bad = _spec(tmp_path, 2)
    record_publish(conn, "spec", good, channel="github_pages", status="published")
    record_publish(conn, "spec", bad, channel="github_pages", status="failed", error="gate")
    summary = ledger_summary(conn)
    assert summary["total"] == 2
    assert summary["by_status"] == {"published": 1, "failed": 1}
    assert summary["coverage"] == 50
    assert summary["failed_recent"][0]["artifact_id"] == 2


def test_site_build_records_excluded_names(tmp_path):
    """A gate drop must be a ledger entry, not a gap between MD and deployed HTML."""
    conn = init_db(tmp_path / "ledger7.db")
    record_site_build(conn, {
        "channel": "github_pages",
        "base_url": "https://example.test",
        "excluded_names": ["7_bad.md [viability never assessed]"],
    })
    row = conn.execute("SELECT * FROM publish_ledger").fetchone()
    assert row["status"] == "published"
    assert "never assessed" in row["error"]