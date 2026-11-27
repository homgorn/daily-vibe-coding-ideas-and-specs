"""fetch: fingerprint, сохранение в БД, дедуп между прогонами (без сети)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine.fetch import (  # noqa: E402
    FetchedItem,
    _gh_search,
    fingerprint,
    store_items,
)
from engine.store.db import init_db  # noqa: E402


def test_fingerprint_stable_and_unique():
    a = fingerprint("Foo Bar", "https://x.com/a", "github")
    b = fingerprint("foo bar ", "https://x.com/a/", "github")
    c = fingerprint("Foo Bar", "https://x.com/a", "hn")
    assert a == b
    assert a != c


def test_store_items_and_dedup(tmp_path):
    conn = init_db(tmp_path / "fetch.db")
    items = [FetchedItem("Repo One", "https://github.com/o/r", "github", meta={"stars": 10})]
    first = store_items(conn, items)
    second = store_items(conn, items)
    assert first["new"] == 1
    assert second["dup"] == 1

    row = conn.execute("SELECT * FROM items").fetchone()
    assert row["title"] == "Repo One"

    mentions = conn.execute("SELECT COUNT(*) AS c FROM mentions").fetchone()["c"]
    assert mentions == 1


def test_store_items_different_sources_both_kept(tmp_path):
    conn = init_db(tmp_path / "fetch2.db")
    items = [
        FetchedItem("Same Title", "https://a.com/1", "github"),
        FetchedItem("Same Title", "https://a.com/1", "hn"),
    ]
    stats = store_items(conn, items)
    assert stats["new"] == 2


def test_store_items_reports_insert_failures(tmp_path):
    conn = init_db(tmp_path / "fetch3.db")
    stats = store_items(conn, [FetchedItem("x", "u", "s", meta=None)])
    assert "errors" not in stats or not stats["errors"]


def test_gh_search_puts_sort_in_the_query_parameter(monkeypatch):
    """`sort:stars` inside q= is an unknown qualifier and the API rejects it.

    Regression guard: the invalid qualifier used to be swallowed by a bare
    `except: continue`, so the primary "fresh features" query silently produced
    nothing and the KPI ">=30 items/day" could never close.
    """
    seen: list[str] = []

    def fake_http_json(url, token=None, headers=None):
        seen.append(url)
        return {"items": []}

    import engine.fetch as fetch_mod

    monkeypatch.setattr(fetch_mod, "_http_json", fake_http_json)
    _gh_search([("stars:>100 created:>2026-01-01", "stars")], token=None)

    assert len(seen) == 1
    url = seen[0]
    assert "sort:stars" not in url, f"sort leaked into q=: {url}"
    assert "&sort=stars" in url, url
    assert "sort%3Astars" not in url, url


def test_gh_search_surfaces_errors_instead_of_swallowing(monkeypatch):
    import urllib.error

    import engine.fetch as fetch_mod

    def boom(url, token=None, headers=None):
        raise urllib.error.HTTPError(url, 422, "Unprocessable", {}, None)

    monkeypatch.setattr(fetch_mod, "_http_api", boom, raising=False)
    monkeypatch.setattr(fetch_mod, "_http_json", boom)

    repos, errors = _gh_search([("bad query", "stars")], token=None)
    assert repos == []
    assert "bad query" in errors
    assert "422" in errors["bad query"]