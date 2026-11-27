"""Tests for news module: RSS parsing, storage, analysis."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import json
from datetime import date

import engine.news as news_mod
from engine.news import (
    NewsItem,
    parse_feed,
    store_news,
    analyze_news,
    mark_news_processed,
    run_news_analysis,
    NEWS_RSS_FEEDS,
)
from engine.store.db import init_db


def test_news_rss_feeds_configured():
    assert len(NEWS_RSS_FEEDS) >= 3
    for feed in NEWS_RSS_FEEDS:
        assert "name" in feed
        assert "url" in feed
        assert feed["url"].startswith("https://")


def test_store_news(tmp_path):
    conn = init_db(tmp_path / "news.db")
    items = [
        NewsItem(
            headline="AI Agent Framework Released",
            source_name="TechCrunch",
            url="https://techcrunch.com/ai-agent",
            published_at="2026-09-24",
            summary="New framework for building AI agents",
        ),
        NewsItem(
            headline="LLM Benchmark Results",
            source_name="The Verge",
            url="https://theverge.com/llm-bench",
            published_at="2026-09-24",
            summary="Latest benchmark comparison",
        ),
    ]
    stats = store_news(conn, items)
    assert stats["new"] == 2
    assert stats["dup"] == 0

    # Store again - should be duplicates
    stats2 = store_news(conn, items)
    assert stats2["dup"] == 2

    # Check DB
    row = conn.execute("SELECT COUNT(*) as c FROM news_items").fetchone()
    assert row["c"] == 2


def test_analyze_news(tmp_path):
    conn = init_db(tmp_path / "news2.db")
    items = [
        NewsItem(
            headline="Test Headline",
            source_name="Test",
            url="https://example.com/1",
            published_at=date.today().isoformat(),
            summary="Test summary",
        ),
    ]
    store_news(conn, items)

    # All unprocessed
    to_analyze = analyze_news(conn)
    assert len(to_analyze) == 1
    assert to_analyze[0]["headline"] == "Test Headline"

    # Mark processed
    mark_news_processed(conn, [to_analyze[0]["id"]])
    to_analyze2 = analyze_news(conn)
    assert len(to_analyze2) == 0


def test_news_analysis_is_not_a_bare_select(monkeypatch, tmp_path):
    """The old `analyze_news()` selected rows and the caller marked them done.

    An unread headline must not become `processed=1` again: a failed LLM call
    leaves it queued for the next run instead.
    """
    conn = init_db(tmp_path / "news3.db")
    conn.execute(
        "INSERT INTO news_items (headline, url, processed) "
        "VALUES ('Local agent runtime ships', 'https://example.test/1', 0)"
    )
    conn.commit()

    def boom(prompt, stage=None, **kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setattr(news_mod, "complete", boom)
    rows = analyze_news(conn)
    result = run_news_analysis(conn, rows)

    assert result["analyzed"] == 0
    assert result["errors"]
    assert conn.execute(
        "SELECT processed FROM news_items"
    ).fetchone()["processed"] == 0


def test_news_analysis_stores_structured_insight(monkeypatch, tmp_path):
    conn = init_db(tmp_path / "news4.db")
    conn.execute(
        "INSERT INTO news_items (id, headline, url, processed) "
        "VALUES (1, 'Local agent runtime ships', 'https://example.test/1', 0)"
    )
    conn.commit()

    payload = json.dumps({"analyses": [{
        "id": 1,
        "opportunity": True,
        "why": "Developers now run agents locally and need a latency benchmark.",
        "idea_title": "Local Agent Latency Bench",
        "idea_summary": "Compare on-device agent latency across chips.",
        "confidence": 55,
    }]})
    monkeypatch.setattr(
        news_mod, "complete",
        lambda prompt, stage=None, **kwargs: type("R", (), {"content": payload})(),
    )

    result = run_news_analysis(conn, analyze_news(conn))
    assert result["analyzed"] == 1
    assert result["opportunities"] == 1
    row = conn.execute("SELECT processed, insights FROM news_items").fetchone()
    assert row["processed"] == 1
    insight = json.loads(row["insights"])
    assert insight["opportunity"] is True
    assert insight["idea_title"] == "Local Agent Latency Bench"
    assert "unknown" not in insight["why"]


def test_news_analysis_rejects_non_opportunities(monkeypatch, tmp_path):
    conn = init_db(tmp_path / "news5.db")
    conn.execute(
        "INSERT INTO news_items (id, headline, url, processed) "
        "VALUES (2, 'Company raises funding', 'https://example.test/2', 0)"
    )
    conn.commit()
    payload = json.dumps({"analyses": [{
        "id": 2, "opportunity": False, "why": "unknown",
        "idea_title": "", "idea_summary": "", "confidence": 20,
    }]})
    monkeypatch.setattr(
        news_mod, "complete",
        lambda prompt, stage=None, **kwargs: type("R", (), {"content": payload})(),
    )
    result = run_news_analysis(conn, analyze_news(conn))
    assert result["analyzed"] == 1
    assert result["opportunities"] == 0


def test_parse_feed_invalid_url():
    """Invalid URL returns empty list, no exception."""
    items = parse_feed("https://nonexistent.invalid/feed.xml", "Test")
    assert items == []


def test_news_item_dataclass():
    item = NewsItem(
        headline="Test",
        source_name="Test Source",
        url="https://example.com",
        published_at="2026-09-24",
        summary="Summary",
    )
    assert item.headline == "Test"
    assert item.source_name == "Test Source"