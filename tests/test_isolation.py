"""Tests that the test suite cannot write into the working tree.

ADR-011: output paths are module-level constants anchored at ROOT, so a test
with an isolated DB still wrote artifacts into the live `index/`. All nine
tracked index files in HEAD held test fixtures. This module is the regression
guard for that, and it is deliberately the only test that asserts on real paths.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import engine.store as store_mod  # noqa: E402
from engine.index import build_all_indexes  # noqa: E402
from engine.store.db import init_db  # noqa: E402


def _tracked_output_dirs() -> list[Path]:
    return [ROOT / "index", ROOT / "site", ROOT / "data", ROOT / "publish"]


def test_output_paths_are_redirected():
    for module_name, attr, _ in _conftest_targets():
        import importlib

        module = importlib.import_module(module_name)
        value = getattr(module, attr)
        assert not str(value).startswith(str(ROOT)), (
            f"{module_name}.{attr} = {value} points into the repository; "
            "the session isolation fixture should have redirected it"
        )


def _conftest_targets():
    from conftest import _OUTPUT_TARGETS

    return _OUTPUT_TARGETS


def test_index_build_does_not_touch_repository_index(tmp_path):
    conn = init_db(tmp_path / "isolation.db")
    conn.execute("INSERT INTO sources (name, kind) VALUES ('github', 'github')")
    for i in range(3):
        conn.execute(
            "INSERT INTO items (fingerprint, source_id, title, url) "
            "VALUES (?, 1, ?, ?)",
            (f"iso-fp-{i}", f"Isolation Repo {i}", f"https://github.com/iso/{i}"),
        )
        conn.execute(
            "INSERT INTO mentions (item_id, day) VALUES (?, '2026-01-01')",
            (i + 1,),
        )
    conn.commit()

    before = {
        d: (sorted(p.name for p in d.rglob("*")) if d.exists() else [])
        for d in _tracked_output_dirs()
    }

    build_all_indexes(conn)

    after = {
        d: (sorted(p.name for p in d.rglob("*")) if d.exists() else [])
        for d in _tracked_output_dirs()
    }
    for d in _tracked_output_dirs():
        assert before[d] == after[d], (
            f"building indexes changed {d.name}/ — tests must not write into "
            "the repository (ADR-011)"
        )


def test_store_writes_go_to_tmp(tmp_path):
    path = store_mod.write_note("body", "Isolation Note", "isolation")
    assert not str(path).startswith(str(ROOT)), path
    assert path.exists()