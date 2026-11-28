"""Providers: stage routing, fallbacks, budget, cache."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine.providers import LLMResponse, MockProvider, ProviderRegistry  # noqa: E402


def make_registry(tmp_path, models: dict) -> ProviderRegistry:
    cfg = {
        "models": models,
        "cache": {"llm_enabled": True, "llm_path": str(tmp_path / "c.sqlite")},
    }
    reg = ProviderRegistry(cfg)
    reg.providers["mock"] = MockProvider()
    return reg


def test_stage_models_primary_first(tmp_path):
    reg = make_registry(
        tmp_path,
        {
            "provider": "mock",
            "cheap": "a",
            "medium": "b",
            "expensive": "c",
            "fallbacks": {"cheap": ["d", "a"]},
        },
    )
    assert reg.models_for_stage("cheap") == ["a", "d"]
    reg.close()


def test_stage_kwargs_use_per_stage_limits(tmp_path):
    reg = make_registry(
        tmp_path,
        {
            "provider": "mock",
            "max_tokens": 2000,
            "max_tokens_by_stage": {"cheap": 700, "expensive": 2000},
            "temperature": {"cheap": 0.2, "medium": 0.4},
        },
    )
    assert reg._stage_kwargs("cheap", {})["max_tokens"] == 700
    assert reg._stage_kwargs("expensive", {})["max_tokens"] == 2000
    assert reg._stage_kwargs("medium", {})["max_tokens"] == 2000
    assert reg._stage_kwargs("cheap", {})["temperature"] == 0.2
    assert "temperature" not in reg._stage_kwargs("expensive", {})
    reg.close()


def test_falls_back_when_primary_fails(tmp_path):
    reg = make_registry(
        tmp_path,
        {"provider": "mock", "expensive": "boom", "fallbacks": {"expensive": ["good"]}},
    )

    class Flaky:
        def __init__(self):
            self.calls: list[str] = []

        def complete(self, prompt, model, **kwargs):
            self.calls.append(model)
            if model == "boom":
                raise RuntimeError("429 rate-limited")
            return LLMResponse(content="ok", model=model)

        def list_models(self):
            return ["boom", "good"]

    flaky = Flaky()
    reg.providers["mock"] = flaky
    resp = reg.complete("hi", stage="expensive")
    assert resp.content == "ok"
    assert flaky.calls == ["boom", "good"]
    reg.close()


def test_raises_when_every_model_fails(tmp_path):
    reg = make_registry(
        tmp_path,
        {
            "provider": "mock",
            "expensive": "boom",
            "fallbacks": {"expensive": ["also-bad"]},
        },
    )

    class Dead:
        def complete(self, prompt, model, **kwargs):
            raise RuntimeError("down")

        def list_models(self):
            return []

    reg.providers["mock"] = Dead()
    with pytest.raises(RuntimeError, match="all models failed"):
        reg.complete("hi", stage="expensive")
    reg.close()


def test_budget_blocks_further_calls(tmp_path):
    reg = make_registry(
        tmp_path,
        {"provider": "mock", "expensive": "m", "budget_minutes": {"expensive": 0.001}},
    )

    class Slow:
        def complete(self, prompt, model, **kwargs):
            import time

            time.sleep(0.09)
            return LLMResponse(content="ok", model=model)

        def list_models(self):
            return ["m"]

    reg.providers["mock"] = Slow()
    reg.start_budget("expensive")
    with pytest.raises(RuntimeError, match="budget exhausted"):
        for i in range(200):
            reg.complete(f"unique prompt {i}", stage="expensive")
    assert reg.budget_exhausted("expensive")
    assert reg._budget_spent["expensive"] > 0
    reg.close()


def test_budget_inactive_without_limit(tmp_path):
    reg = make_registry(tmp_path, {"provider": "mock", "expensive": "m"})
    reg.start_budget("expensive")
    assert not reg.budget_exhausted("expensive")
    reg.close()


def test_cache_hit_skips_provider(tmp_path):
    reg = make_registry(tmp_path, {"provider": "mock", "medium": "m"})

    class Counter:
        def __init__(self):
            self.n = 0

        def complete(self, prompt, model, **kwargs):
            self.n += 1
            return LLMResponse(content="same", model=model)

        def list_models(self):
            return []

    counter = Counter()
    reg.providers["mock"] = counter
    reg.complete("identical prompt", stage="medium")
    reg.complete("identical prompt", stage="medium")
    assert counter.n == 1
    reg.close()


def test_shipped_config_points_at_real_provider():
    from engine.config import load_config

    provider = load_config()["models"].get("provider")
    assert provider in ("mock", "openrouter", "opencode", "openai"), provider


def test_url_error_retries_same_model_with_backoff():
    """A transient DNS miss must not kill all four spec groups at once.

    Run #19 and two regeneration passes failed 12-16 specs with
    `getaddrinfo failed` while a single call moments later succeeded.
    """
    import urllib.error
    import urllib.request

    from engine.providers import OpenRouterProvider

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.URLError("[Errno 11001] getaddrinfo failed")

        class Ctx:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return (
                    b'{"choices":[{"message":{"content":"{\\"ok\\": true}"}}],'
                    b'"model":"m"}'
                )

        return Ctx()

    original = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    original_sleep = __import__("time").sleep
    __import__("time").sleep = lambda _: None
    try:
        provider = OpenRouterProvider("key")
        response = provider.complete("hi", "m", max_tokens=100, retries=3)
    finally:
        urllib.request.urlopen = original
        __import__("time").sleep = original_sleep

    assert response.content
    assert calls["n"] == 3, f"retried the same model, got {calls['n']} calls"


def test_config_errors_are_not_retried():
    """A bad model ID or key never succeeds on a retry, so it must fail fast.

    Retrying a typo'd model id four times per fallback chain burns the
    free-tier budget and hides the real cause behind a timeout-looking error.
    """
    import io
    import urllib.error
    import urllib.request

    from engine.providers import OpenRouterProvider

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        body = io.BytesIO(b'{"error":{"message":"not a valid model ID","code":400}}')
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, body)

    original = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    try:
        provider = OpenRouterProvider("key")
        with pytest.raises(RuntimeError, match="400"):
            provider.complete("hi", "typo/model:free", max_tokens=100, retries=4)
    finally:
        urllib.request.urlopen = original

    assert calls["n"] == 1, f"400 should be attempted once, got {calls['n']}"


def test_rate_limit_is_retried():
    import io
    import urllib.error
    import urllib.request

    from engine.providers import OpenRouterProvider

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        if calls["n"] < 3:
            body = io.BytesIO(b'{"error":{"message":"rate-limited","code":429}}')
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, body)
        payload = (
            b'{"choices":[{"message":{"content":"ok"},"finish_reason":"stop"}],'
            b'"usage":{"completion_tokens":2}}'
        )
        return io.BytesIO(payload)

    original = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    try:
        provider = OpenRouterProvider("key")
        resp = provider.complete("hi", "good/model:free", max_tokens=100, retries=4)
    finally:
        urllib.request.urlopen = original

    assert resp.content == "ok"
    assert calls["n"] == 3


def test_cache_false_forces_a_fresh_call(tmp_path, monkeypatch):
    """A cached broken response must not be replayed by the next attempt.

    Measured 2026-09-27: 30 of 85 cached OpenRouter responses were truncated
    (unclosed brace). Because they were memoized, every retry of the same
    prompt returned the identical broken text, so a spec group could never
    recover no matter how many attempts it was allowed.
    """
    from engine.providers import LLMResponse, ProviderRegistry

    calls = {"n": 0}

    class Recorder:
        def complete(self, prompt, model, **kwargs):
            calls["n"] += 1
            return LLMResponse(
                content='{"a": "1"', model=model, usage={"completion_tokens": 5}
            )

        def list_models(self):
            return ["m"]

    registry = ProviderRegistry({"models": {"provider": "stub"}})
    registry.providers["stub"] = Recorder()
    monkeypatch.setattr(registry, "_init_cache", lambda: None)
    monkeypatch.setattr(registry, "cache_conn", _sqlite(tmp_path / "c.sqlite"), raising=False)

    for _ in range(3):
        registry.complete("same prompt", stage="expensive", cache=False)
    assert calls["n"] == 3, f"cache=False must not memoize: {calls['n']} live calls"


def test_cache_true_still_memoizes(tmp_path, monkeypatch):
    from engine.providers import LLMResponse, ProviderRegistry

    calls = {"n": 0}

    class Recorder:
        def complete(self, prompt, model, **kwargs):
            calls["n"] += 1
            return LLMResponse(content='{"a": "1"}', model=model)

        def list_models(self):
            return ["m"]

    registry = ProviderRegistry({"models": {"provider": "stub"}})
    registry.providers["stub"] = Recorder()
    monkeypatch.setattr(registry, "_init_cache", lambda: None)
    monkeypatch.setattr(registry, "cache_conn", _sqlite(tmp_path / "c.sqlite"), raising=False)

    registry.complete("same prompt", stage="expensive")
    registry.complete("same prompt", stage="expensive")
    assert calls["n"] == 1, "a usable response should still be cached"


def _sqlite(path):
    import sqlite3

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS llm_cache ("
        "key_hash TEXT PRIMARY KEY, prompt TEXT, model TEXT, response TEXT,"
        " created_at TEXT)"
    )
    return conn


def test_network_failure_retries_one_model_not_the_whole_chain():
    """A DNS miss is retried on the same model with backoff, never across models.

    Original behaviour gave up after one attempt and failed all four spec
    groups of a long run on a transient `getaddrinfo failed`. Measured
    2026-11-28. Retrying the *same* model twice with backoff fixes that without
    returning to 3 attempts x 3 models x 4 groups of pure waiting.
    """
    import urllib.error
    import urllib.request

    from engine.providers import OpenRouterProvider

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        raise urllib.error.URLError("getaddrinfo failed")

    original = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen
    original_sleep = __import__("time").sleep
    __import__("time").sleep = lambda _: None
    try:
        provider = OpenRouterProvider("key")
        with pytest.raises(RuntimeError, match="getaddrinfo"):
            provider.complete("hi", "any/model:free", max_tokens=100, retries=4)
    finally:
        urllib.request.urlopen = original
        __import__("time").sleep = original_sleep

    assert calls["n"] == 3, f"network error retried on one model, got {calls['n']}"
