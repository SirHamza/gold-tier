"""Tests for orchestrator/retry_handler.py — the reliability layer.

These matter more than most: every outbound action in the system passes
through this code, so a regression here silently changes how the agent
behaves under failure.
"""

from __future__ import annotations

import pytest

from retry_handler import (
    GracefulDegradation,
    MaxRetriesExceeded,
    PermanentError,
    TransientError,
    with_retry,
)


# ---------------------------------------------------------------------------
# with_retry
# ---------------------------------------------------------------------------

def test_returns_immediately_when_the_call_succeeds(no_sleep):
    calls = []

    @with_retry()
    def works():
        calls.append(1)
        return "ok"

    assert works() == "ok"
    assert len(calls) == 1
    assert no_sleep == [], "a successful call must not sleep"


def test_retries_then_succeeds(no_sleep):
    attempts = []

    @with_retry(max_attempts=4, base_delay=1)
    def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise TransientError("rate limited")
        return "recovered"

    assert flaky() == "recovered"
    assert len(attempts) == 3
    assert len(no_sleep) == 2, "one sleep between each of the three attempts"


def test_raises_max_retries_exceeded_when_attempts_run_out(no_sleep):
    @with_retry(max_attempts=3, base_delay=1)
    def always_fails():
        raise TransientError("still down")

    with pytest.raises(MaxRetriesExceeded) as exc:
        always_fails()

    assert "always_fails" in str(exc.value)
    assert "3 attempts" in str(exc.value)
    assert len(no_sleep) == 2, "no sleep after the final attempt"


def test_permanent_errors_are_never_retried(no_sleep):
    """An auth failure must fail fast — retrying it just multiplies the damage."""
    attempts = []

    @with_retry(max_attempts=5, base_delay=1)
    def bad_credentials():
        attempts.append(1)
        raise PermanentError("401 unauthorized")

    with pytest.raises(PermanentError):
        bad_credentials()

    assert len(attempts) == 1
    assert no_sleep == []


def test_backoff_is_exponential(no_sleep):
    @with_retry(max_attempts=5, base_delay=2, max_delay=1000)
    def always_fails():
        raise TransientError("boom")

    with pytest.raises(MaxRetriesExceeded):
        always_fails()

    # base * 2**(attempt-1) -> 2, 4, 8, 16
    assert no_sleep == [2, 4, 8, 16]


def test_backoff_is_capped_at_max_delay(no_sleep):
    @with_retry(max_attempts=6, base_delay=10, max_delay=30)
    def always_fails():
        raise TransientError("boom")

    with pytest.raises(MaxRetriesExceeded):
        always_fails()

    assert no_sleep == [10, 20, 30, 30, 30]
    assert max(no_sleep) == 30


def test_on_retry_callback_receives_attempt_delay_and_exception(no_sleep):
    seen = []

    @with_retry(max_attempts=3, base_delay=1,
                on_retry=lambda attempt, delay, exc: seen.append((attempt, delay, str(exc))))
    def always_fails():
        raise TransientError("429")

    with pytest.raises(MaxRetriesExceeded):
        always_fails()

    assert [s[0] for s in seen] == [1, 2]
    assert [s[1] for s in seen] == [1, 2]
    assert all("429" in s[2] for s in seen)


def test_only_listed_exception_types_trigger_a_retry(no_sleep):
    attempts = []

    @with_retry(max_attempts=4, base_delay=1, exceptions=(TimeoutError,))
    def wrong_error():
        attempts.append(1)
        raise ValueError("not retryable here")

    with pytest.raises(ValueError):
        wrong_error()

    assert len(attempts) == 1


def test_decorator_preserves_function_identity():
    @with_retry()
    def documented():
        """Original docstring."""

    assert documented.__name__ == "documented"
    assert documented.__doc__ == "Original docstring."


# ---------------------------------------------------------------------------
# GracefulDegradation
# ---------------------------------------------------------------------------

def test_graceful_degradation_returns_the_primary_result(no_sleep):
    with GracefulDegradation("gmail") as op:
        result = op.run(lambda: "sent")

    assert result == "sent"


def test_graceful_degradation_falls_back_when_the_primary_fails(no_sleep):
    fallback_args = {}

    def queue_locally(**kwargs):
        fallback_args.update(kwargs)
        return "queued"

    def always_fails(**kwargs):
        raise TransientError("gmail unreachable")

    with GracefulDegradation("gmail", fallback=queue_locally, max_attempts=2) as op:
        result = op.run(always_fails, to="client@example.com")

    assert result == "queued"
    assert fallback_args == {"to": "client@example.com"}


def test_graceful_degradation_suppresses_exceptions_raised_in_the_block(no_sleep):
    """__exit__ returns True, so a failure inside the block must not propagate."""
    with GracefulDegradation("gmail"):
        raise RuntimeError("unexpected")
    # reaching this line at all is the assertion
