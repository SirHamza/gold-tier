"""Shared pytest fixtures.

The orchestrator and watcher modules are written as top-level scripts rather
than an installed package, so their directories go on sys.path here instead of
requiring a build step.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for sub in ("orchestrator", "watchers"):
    p = str(ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    """An empty vault directory, isolated per test."""
    v = tmp_path / "AI_Employee_Vault"
    v.mkdir()
    return v


@pytest.fixture
def no_sleep(monkeypatch):
    """Record retry delays instead of actually waiting.

    Without this the retry tests would take minutes of real time, so the
    backoff schedule is asserted against the recorded values instead.
    """
    calls: list[float] = []
    import retry_handler

    monkeypatch.setattr(retry_handler.time, "sleep", lambda s: calls.append(s))
    return calls
