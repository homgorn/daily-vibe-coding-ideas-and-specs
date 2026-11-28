"""Regression tests for CLI helpers that the full-pipeline mocks missed."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from cli import count_fetched  # noqa: E402


def test_count_fetched_ignores_error_dict():
    """Run #18 died with int + dict because source_errors was summed."""
    result = {
        "github": 24,
        "hn": 40,
        "npm": 16,
        "stored_total": 80,
        "per_source_cap": 16,
        "source_errors": {"reddit:r/x": "HTTP 429", "skipped_for_cap": "rss"},
    }
    assert count_fetched(result) == 80


def test_count_fetched_falls_back_to_source_counts():
    """Older fetch results had no stored_total key."""
    assert count_fetched({"github": 8, "hn": 3, "source_errors": {"x": "y"}}) == 11


def test_count_fetched_handles_empty_result():
    assert count_fetched({}) == 0