"""Tests for LLM synthesis: clustering, grounded viability, tag linking.

ADR-010. The module this covers used to group items by source, take the first
item as "the idea", and stamp a literal 50 as its viability score. Every idea
in the database scored exactly 50, and the published idea pages were 224 bytes
of frontmatter plus the source headline.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import engine.synthesize as synth  # noqa: E402
from engine.store.db import init_db  # noqa: E402


def _item(item_id: int, title: str, description: str = "", source: str = "github") -> dict:
    return {
        "id": item_id,
        "title": title,
        "url": f"https://github.com/x/{item_id}",
        "description": description,
        "source_name": source,
        "meta": "{}",
    }


def _response(payload: str):
    class _R:
        content = payload
        model = "test"
    return _R()


def _patch_complete(monkeypatch, answers: list[str]):
    calls: list[str] = []

    def fake(prompt, stage=None, **kwargs):
        calls.append(prompt)
        return _response(answers[min(len(calls) - 1, len(answers) - 1)])

    monkeypatch.setattr(synth, "complete", fake)
    return calls


# --- clustering -------------------------------------------------------------


def test_clustering_groups_by_subject_not_source(monkeypatch):
    """Two items about one problem belong together across sources.

    The old implementation grouped by source, so a GitHub repo and a blog post
    describing the same gap produced two unrelated "ideas".
    """
    items = [
        _item(1, "local-agent-runtime", "Run LLMs on-device", "github"),
        _item(2, "On-device agents are back", "Why local inference matters", "rss"),
        _item(3, "spec-kit", "Spec driven development", "github"),
        _item(4, "Why specs beat sprints", "Spec first", "rss"),
    ]
    payload = json.dumps({
        "clusters": [
            {"name": "local llm agents", "summary": "On-device inference",
             "keywords": ["local-llm"], "items": [1, 2]},
            {"name": "spec driven development", "summary": "Specs first",
             "keywords": ["specs"], "items": [3, 4]},
        ]
    })
    _patch_complete(monkeypatch, [payload])

    clusters, info = synth.cluster_items(items, {})
    assert info["mode"] == "llm"
    assert [c.name for c in clusters] == ["local llm agents", "spec driven development"]
    assert clusters[0].item_ids == [1, 2]
    assert clusters[0].keywords == ["local-llm"]


def test_clustering_falls_back_to_source_and_says_so(monkeypatch):
    items = [_item(1, "a", source="github"), _item(2, "b", source="hn")]
    _patch_complete(monkeypatch, ["not json at all"])

    clusters, info = synth.cluster_items(items, {})
    assert info["mode"] == "source_fallback"
    assert [c.name for c in clusters] == ["Github", "Hn"]


def test_clustering_retries_then_reports_the_error(monkeypatch):
    items = [_item(i, f"t{i}") for i in range(1, 5)]
    calls = _patch_complete(monkeypatch, ["garbage"])

    clusters, info = synth.cluster_items(items, {})
    assert info["mode"] == "source_fallback"
    assert info["errors"], "a failed clustering call must be reported"
    assert len(calls) == 2, "one retry per ADR-010"


def test_clustering_drops_unknown_and_undersized_clusters(monkeypatch):
    items = [_item(1, "a"), _item(2, "b"), _item(3, "c")]
    payload = json.dumps({"clusters": [
        {"name": "ok", "items": [1, 2], "keywords": []},
        {"name": "single", "items": [1]},
        {"name": "ghost", "items": [99]},
    ]})
    _patch_complete(monkeypatch, [payload])
    clusters, _ = synth.cluster_items(items, {})
    assert [c.name for c in clusters] == ["ok"]


# --- idea synthesis and viability -------------------------------------------


def _cluster():
    return synth.Cluster(
        id=1, name="local llm agents", item_ids=[1, 2],
        summary="On-device inference", keywords=["local-llm"],
    )


def test_idea_carries_grounded_viability_with_provenance(monkeypatch):
    payload = json.dumps({"ideas": [{
        "title": "Agent Runtime Bench",
        "summary": "Benchmark on-device agent latency across chips.",
        "problem": "Nobody can compare on-device agent latency. [source:0]",
        "tags": ["agents"],
        "source_refs": [0],
        "viability": {
            "market": 60, "competition": 75, "time_to_mvp": 70,
            "risk": 65, "score": 68, "confidence": 55,
            "rationale": "Two independent sources describe the same gap; no pricing data available.",
        },
    }]})
    _patch_complete(monkeypatch, [payload])

    ideas, error = synth.synthesize_cluster(
        _cluster(), [_item(1, "runtime"), _item(2, "benchmarks")]
    )
    assert error is None
    assert len(ideas) == 1
    viability = ideas[0].viability
    assert viability["score"] == 68
    assert viability["basis"] == "llm"
    assert viability["confidence"] == 55
    assert "no pricing data" in viability["rationale"]
    assert viability["scored_at"]
    assert "local-llm" in ideas[0].tags


def test_viability_is_clamped(monkeypatch):
    payload = json.dumps({"ideas": [{
        "title": "T", "summary": "S", "problem": "P",
        "viability": {"market": 999, "competition": -40, "time_to_mvp": "x",
                      "risk": 50, "score": 150, "confidence": 1e9,
                      "rationale": "r"},
    }]})
    _patch_complete(monkeypatch, [payload])
    ideas, _ = synth.synthesize_cluster(_cluster(), [_item(1, "a"), _item(2, "b")])
    viability = ideas[0].viability
    assert viability["market"] == 100
    assert viability["competition"] == 0
    assert viability["time_to_mvp"] == 0
    assert viability["score"] == 100
    assert viability["confidence"] == 100


def test_idea_without_viability_is_rejected_not_half_built(monkeypatch):
    payload = json.dumps({"ideas": [{"title": "T", "summary": "S", "problem": "P"}]})
    _patch_complete(monkeypatch, [payload])
    ideas, error = synth.synthesize_cluster(_cluster(), [_item(1, "a"), _item(2, "b")])
    assert ideas == []
    assert error


def test_failed_cluster_yields_an_unscored_idea(monkeypatch):
    """The idea stays visible but unpublishable — not silently dropped.

    Dropping it would make a provider outage look like a quiet day. This is the
    same contract as FALLBACK_MARKER in spec generation (ADR-006).
    """
    _patch_complete(monkeypatch, ["provider is down"])
    clusters = [_cluster()]
    ideas, errors = synth.synthesize_ideas(
        clusters, [_item(1, "real headline"), _item(2, "second")]
    )
    assert len(ideas) == 1
    assert ideas[0].viability["basis"] == "none"
    assert ideas[0].viability["score"] == 0
    assert errors


# --- persistence ------------------------------------------------------------


def test_fingerprint_is_stable_and_source_aware():
    a = synth.idea_fingerprint("Agent Bench", [3, 1, 2])
    b = synth.idea_fingerprint("agent bench ", [1, 2, 3])
    c = synth.idea_fingerprint("Agent Bench", [1, 2])
    assert a == b, "same idea, same evidence, same order-independent id"
    assert a != c, "different evidence is a different idea"


def _with_items(conn, *item_ids):
    """FK fixture: item_clusters and idea_sources both reference items(id)."""
    for item_id in item_ids:
        conn.execute(
            "INSERT OR IGNORE INTO items (fingerprint, title, url) VALUES (?, ?, ?)",
            (f"fp-{item_id}", f"Item {item_id}", f"https://example.test/{item_id}"),
        )
    conn.commit()


def test_save_ideas_persists_cluster_sources_and_tags(tmp_path):
    conn = init_db(tmp_path / "synth.db")
    _with_items(conn, 1, 2)
    cluster_map = synth.save_clusters(conn, [_cluster()])
    idea = synth.Idea(
        title="Agent Runtime Bench",
        summary="Bench on-device latency.",
        origin="research",
        cluster_id=1,
        viability={**synth.UNSCORED, "basis": "llm", "score": 70, "confidence": 50},
        tags=["local-llm", "agents"],
        item_ids=[1, 2],
    )
    saved = synth.save_ideas(conn, [idea], cluster_map)

    assert saved[0]["created"] is True
    row = conn.execute("SELECT * FROM ideas WHERE id = ?", (saved[0]["id"],)).fetchone()
    assert row["cluster_id"] == cluster_map[1]
    assert json.loads(row["viability"])["score"] == 70

    sources = conn.execute(
        "SELECT item_id FROM idea_sources WHERE idea_id = ?", (saved[0]["id"],)
    ).fetchall()
    assert sorted(r["item_id"] for r in sources) == [1, 2]

    tags = conn.execute(
        "SELECT COUNT(*) AS c FROM item_tags"
    ).fetchone()["c"]
    assert tags == 4, "both tags on both source items"


def test_resaving_the_same_idea_updates_and_does_not_duplicate(tmp_path):
    conn = init_db(tmp_path / "synth2.db")
    _with_items(conn, 1, 2)
    cluster_map = synth.save_clusters(conn, [_cluster()])
    items = [_item(1, "a"), _item(2, "b")]
    base = dict(
        title="Agent Bench", summary="s", origin="research", cluster_id=1,
        tags=["t"], item_ids=[1, 2],
    )
    first = synth.save_ideas(conn, [synth.Idea(
        viability={**synth.UNSCORED, "basis": "llm", "score": 60}, **base)], cluster_map)
    second = synth.save_ideas(conn, [synth.Idea(
        viability={**synth.UNSCORED, "basis": "llm", "score": 80}, **base)], cluster_map)

    assert first[0]["created"] is True
    assert second[0]["created"] is False
    assert first[0]["id"] == second[0]["id"]
    assert conn.execute("SELECT COUNT(*) AS c FROM ideas").fetchone()["c"] == 1
    score = json.loads(
        conn.execute("SELECT viability FROM ideas").fetchone()["viability"]
    )["score"]
    assert score == 80


def test_link_item_tags_populates_item_tags(tmp_path):
    """B4: item_tags held 0 rows against 4 tag names, so every spec had tags: []."""
    conn = init_db(tmp_path / "tags.db")
    for item_id in (1, 2):
        conn.execute(
            "INSERT INTO items (fingerprint, title, url) VALUES (?, ?, ?)",
            (f"fp{item_id}", f"t{item_id}", f"u{item_id}"),
        )
    conn.commit()

    linked = synth.link_item_tags(conn, [1, 2], ["agents", "llm"])
    assert linked == 4
    assert conn.execute("SELECT COUNT(*) AS c FROM item_tags").fetchone()["c"] == 4
    linked_again = synth.link_item_tags(conn, [1, 2], ["agents"])
    assert linked_again == 0


def test_render_idea_artifact_states_provenance():
    scored = synth.Idea(
        title="T", summary="S", origin="research", cluster_id=1,
        viability={**synth.UNSCORED, "basis": "llm", "score": 71,
                   "confidence": 44, "rationale": "thin sources"},
        tags=["a"], item_ids=[1], problem="P",
    )
    text = synth.render_idea_artifact(scored, 1, ["a"])
    assert "71/100" in text
    assert "thin sources" in text

    unscored = synth.Idea(
        title="T", summary="S", origin="research", cluster_id=1,
        viability=dict(synth.UNSCORED), tags=[], item_ids=[1],
    )
    other = synth.render_idea_artifact(unscored, 1, [])
    assert "Not scored" in other
    assert "71/100" not in other


def test_no_hardcoded_fifty_remains_in_the_module():
    """The literal 50 was the original defect; assert it cannot creep back."""
    source = (ROOT / "src" / "engine" / "synthesize" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert '"market": 50' not in source
    assert '"score": 50' not in source
    assert "UNSCORED" in source