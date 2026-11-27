"""Общие фикстуры: изоляция рабочего дерева, временная БД, запрет сети.

Тесты обязаны быть офлайн: реальный LLM/API в тестах делает их медленными,
платными и нестабильными. Если тесту нужен LLM — он подставляет mock-провайдер
явно (см. tests/test_pipeline.py).

Тесты также не имеют права писать в рабочее дерево. Модули движка держат
выходные каталоги константами уровня модуля (`engine.index.INDEX_DIR`,
`engine.store.DATA_DIR`, …), поэтому изоляция входных данных не даёт
изоляции выхода: тест с временной БД всё равно писал артефакты в живой
`index/`. ADR-011. Проверка самой изоляции — tests/test_isolation.py.
"""

from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

_REAL_SOCKET_CONNECT = socket.socket.connect
_ALLOWED_HOSTS = ("127.0.0.1", "::1", "localhost")


class NetworkAccessInTests(RuntimeError):
    """Тест попытался обратиться в сеть."""


@pytest.fixture(autouse=True, scope="session")
def _block_network():
    def guarded(self, address):
        if isinstance(address, tuple) and address:
            host = str(address[0])
            if host not in _ALLOWED_HOSTS:
                raise NetworkAccessInTests(
                    f"тест обратился в сеть: {host}. "
                    "Подставь mock-провайдер или отключи autouse."
                )
        return _REAL_SOCKET_CONNECT(self, address)

    socket.socket.connect = guarded
    try:
        yield
    finally:
        socket.socket.connect = _REAL_SOCKET_CONNECT


_OUTPUT_TARGETS = (
    ("engine.store", "DATA_DIR", "data"),
    ("engine.store", "PUBLISH_DIR", "publish"),
    ("engine.store", "KNOWLEDGE_DIR", "knowledge"),
    ("engine.store.db", "DB_PATH", "db/engine.db"),
    ("engine.index", "INDEX_DIR", "index"),
    ("engine.index", "PUBLISH_DIR", "publish"),
    ("engine.index", "KNOWLEDGE_DIR", "knowledge"),
    ("engine.publish.site", "SITE_DIR", "site"),
)


def redirect_outputs(target_root: Path) -> list[tuple[str, str, object]]:
    """Point every module-level output path into `target_root`.

    Returns the saved originals so a caller can restore them.
    """
    import importlib

    saved: list[tuple[str, str, object]] = []
    for module_name, attr, relative in _OUTPUT_TARGETS:
        module = importlib.import_module(module_name)
        saved.append((module_name, attr, getattr(module, attr)))
        setattr(module, attr, target_root / relative)

    from engine.publish import site as site_mod

    saved.append(("engine.publish.site", "ROOT", site_mod.ROOT))
    site_mod.ROOT = target_root
    return saved


_TRACKED_INPUTS = ("dashboard/index.html",)


def _seed_tracked_inputs(target_root: Path) -> None:
    """Copy tracked, hand-written inputs into the isolated root.

    `dashboard/index.html` is a committed asset, not a build output: the site
    builder copies it verbatim and the navigation links to it on every page.
    Pointing ROOT at an empty directory would make those links broken, which is
    an artifact of isolation rather than a defect to report.
    """
    import shutil

    for relative in _TRACKED_INPUTS:
        source = ROOT / relative
        if not source.exists():
            continue
        destination = target_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


@pytest.fixture(autouse=True, scope="session")
def _isolate_worktree(tmp_path_factory):
    """Redirect every module-level output path out of the repository.

    Autouse and session-scoped: a test that forgets to isolate its output must
    land in tmp, never in the tracked tree. ADR-011.
    """
    import importlib

    target = tmp_path_factory.mktemp("engine-isolated")
    saved = redirect_outputs(target)
    _seed_tracked_inputs(target)
    try:
        yield target
    finally:
        for module_name, attr, original in saved:
            setattr(importlib.import_module(module_name), attr, original)