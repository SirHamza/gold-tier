"""retry_handler.py — Exponential backoff retry + graceful degradation (Gold Tier)

Provides:
  - @with_retry decorator for transient error handling
  - GracefulDegradation context manager for fail-safe operation
  - ComponentHealth tracker for monitoring system state

Usage:
  from retry_handler import with_retry, GracefulDegradation, health

  @with_retry(max_attempts=3, base_delay=2, exceptions=(ConnectionError, TimeoutError))
  def send_email(to, subject, body):
      ...

  with GracefulDegradation("gmail_api", fallback=queue_locally) as op:
      op.run(send_email, to="user@example.com", ...)
"""
import time
import logging
import functools
import json
from datetime import datetime
from pathlib import Path
from typing import Callable, Any, Type

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Custom exception types
# ---------------------------------------------------------------------------

class TransientError(Exception):
    """Errors that are safe to retry (network timeouts, rate limits, etc.)"""

class PermanentError(Exception):
    """Errors that should NOT be retried (auth failures, invalid data, etc.)"""

class MaxRetriesExceeded(Exception):
    """Raised when all retry attempts are exhausted."""

# ---------------------------------------------------------------------------
# Retry decorator
# ---------------------------------------------------------------------------

def with_retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: tuple[Type[Exception], ...] = (TransientError, ConnectionError, TimeoutError),
    on_retry: Callable | None = None,
):
    """
    Decorator: retry a function with exponential backoff.

    Args:
        max_attempts:  Total attempts (including the first try).
        base_delay:    Initial delay in seconds before first retry.
        max_delay:     Maximum delay cap in seconds.
        exceptions:    Exception types that trigger a retry.
        on_retry:      Optional callback(attempt, delay, exc) called before each retry.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exc = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except PermanentError:
                    raise  # Never retry permanent errors
                except exceptions as exc:
                    last_exc = exc
                    if attempt == max_attempts:
                        raise MaxRetriesExceeded(
                            f"{func.__name__} failed after {max_attempts} attempts: {exc}"
                        ) from exc
                    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                    logger.warning(
                        f"{func.__name__}: attempt {attempt}/{max_attempts} failed ({exc}). "
                        f"Retrying in {delay:.1f}s..."
                    )
                    if on_retry:
                        on_retry(attempt, delay, exc)
                    time.sleep(delay)
            raise MaxRetriesExceeded(f"Exhausted {max_attempts} attempts") from last_exc

        return wrapper
    return decorator

# ---------------------------------------------------------------------------
# Graceful degradation context manager
# ---------------------------------------------------------------------------

class GracefulDegradation:
    """
    Context manager that runs an operation with a fallback on failure.

    Usage:
        with GracefulDegradation("gmail", fallback=queue_locally) as op:
            op.run(send_email, to="...", subject="...")

    If the primary operation fails after all retries, fallback(*args, **kwargs) is called.
    If fallback is None, the failure is logged and swallowed.
    """

    def __init__(
        self,
        component_name: str,
        fallback: Callable | None = None,
        max_attempts: int = 3,
        base_delay: float = 2.0,
    ):
        self.component = component_name
        self.fallback = fallback
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self._success = False
        self._used_fallback = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            logger.error(f"GracefulDegradation[{self.component}]: unhandled error: {exc_val}")
        return True  # Suppress exceptions

    def run(self, func: Callable, *args, **kwargs) -> Any:
        """Execute func with retry; on failure invoke fallback or log warning."""
        retry_func = with_retry(
            max_attempts=self.max_attempts,
            base_delay=self.base_delay,
        )(func)

        try:
            result = retry_func(*args, **kwargs)
            self._success = True
            health.mark_healthy(self.component)
            return result
        except MaxRetriesExceeded as exc:
            health.mark_degraded(self.component, str(exc))
            logger.warning(
                f"GracefulDegradation[{self.component}]: primary failed — "
                f"{'invoking fallback' if self.fallback else 'continuing without action'}"
            )
            if self.fallback:
                self._used_fallback = True
                return self.fallback(*args, **kwargs)
        except PermanentError as exc:
            health.mark_degraded(self.component, f"PERMANENT: {exc}")
            logger.error(f"GracefulDegradation[{self.component}]: permanent error: {exc}")
            if self.fallback:
                self._used_fallback = True
                return self.fallback(*args, **kwargs)

        return None

    @property
    def succeeded(self) -> bool:
        return self._success

    @property
    def fell_back(self) -> bool:
        return self._used_fallback

# ---------------------------------------------------------------------------
# Component health tracker
# ---------------------------------------------------------------------------

class ComponentHealth:
    """
    Tracks health state of system components. Useful for dashboards and alerts.

    Components: gmail_api, whatsapp, bank_api, linkedin_api, twitter_api,
                facebook_api, odoo_rpc, orchestrator
    """

    def __init__(self, state_path: Path | None = None):
        self._state: dict[str, dict] = {}
        self._state_path = state_path

        if state_path and state_path.exists():
            try:
                self._state = json.loads(state_path.read_text())
            except Exception:
                self._state = {}

    def mark_healthy(self, component: str):
        prev = self._state.get(component, {})
        self._state[component] = {
            "status": "healthy",
            "last_healthy": datetime.now().isoformat(),
            "consecutive_failures": 0,
            "last_error": prev.get("last_error", ""),
        }
        self._persist()

    def mark_degraded(self, component: str, error: str = ""):
        prev = self._state.get(component, {})
        failures = prev.get("consecutive_failures", 0) + 1
        self._state[component] = {
            "status": "degraded",
            "last_healthy": prev.get("last_healthy", "never"),
            "consecutive_failures": failures,
            "last_error": error,
            "degraded_since": prev.get("degraded_since", datetime.now().isoformat()),
        }
        self._persist()
        logger.warning(f"Component '{component}' marked DEGRADED (failures: {failures}): {error}")

    def is_healthy(self, component: str) -> bool:
        return self._state.get(component, {}).get("status") == "healthy"

    def get_status(self) -> dict[str, dict]:
        return dict(self._state)

    def generate_markdown_report(self) -> str:
        lines = [
            "## System Health",
            f"*Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n",
            "| Component | Status | Failures | Last Error |",
            "|-----------|--------|----------|------------|",
        ]
        for comp, state in sorted(self._state.items()):
            status_emoji = "✓" if state["status"] == "healthy" else "✗"
            lines.append(
                f"| {comp} | {status_emoji} {state['status']} | "
                f"{state.get('consecutive_failures', 0)} | "
                f"{state.get('last_error', '')[:50]} |"
            )
        if not self._state:
            lines.append("| (no data) | — | — | — |")
        return "\n".join(lines)

    def _persist(self):
        if self._state_path:
            try:
                self._state_path.parent.mkdir(parents=True, exist_ok=True)
                self._state_path.write_text(json.dumps(self._state, indent=2))
            except Exception:
                pass


# Global singleton — import and use directly
health = ComponentHealth(
    state_path=Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault")) / "Logs" / ".health_state.json"
    if __name__ != "__main__"
    else None
)

import os  # noqa: E402 (placed after health init for state_path resolution)
