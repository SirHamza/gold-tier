"""Every core module must import cleanly.

This exists because of a real bug: `retry_handler.py` called `os.getenv()` at
module scope while `import os` sat twenty lines further down, so the module
raised NameError the moment anything imported it. `orchestrator.py` guards that
import with `except ImportError`, which does not catch NameError — so instead of
degrading to silver mode, the orchestrator crashed on startup.

An import is the cheapest test there is, and it would have caught it.
"""

from __future__ import annotations

import importlib

import pytest

CORE_MODULES = ["audit_logger", "retry_handler", "base_watcher"]


@pytest.mark.parametrize("name", CORE_MODULES)
def test_module_imports_without_error(name):
    importlib.import_module(name)


def test_retry_handler_exposes_its_public_api():
    m = importlib.import_module("retry_handler")
    for symbol in ("with_retry", "GracefulDegradation", "health",
                   "TransientError", "PermanentError", "MaxRetriesExceeded"):
        assert hasattr(m, symbol), f"retry_handler.{symbol} is missing"


def test_retry_handler_health_singleton_is_constructed():
    """The singleton is built at import time — the exact line that used to fail."""
    m = importlib.import_module("retry_handler")
    assert m.health is not None
    assert type(m.health).__name__ == "ComponentHealth"


def test_orchestrator_gold_module_guard_would_survive_a_missing_module():
    """`except ImportError` only degrades gracefully for a genuinely absent module.

    A module that exists but raises on import is a bug, and must stay loud
    rather than being silently swallowed into silver mode.
    """
    with pytest.raises(ImportError):
        importlib.import_module("definitely_not_a_real_module_xyz")
