"""Tests for orchestrator/audit_logger.py — the audit trail.

The audit log is the only durable record of what the agent did on someone's
behalf, so its schema and its retention behaviour are both load-bearing.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import audit_logger as al
from audit_logger import AuditLogger


@pytest.fixture
def logger(vault: Path) -> AuditLogger:
    return AuditLogger(vault)


def read_today(vault: Path) -> list[dict]:
    f = vault / "Logs" / f"{datetime.now():%Y-%m-%d}.json"
    return json.loads(f.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Writing entries
# ---------------------------------------------------------------------------

def test_creates_the_logs_directory_on_init(vault: Path):
    AuditLogger(vault)
    assert (vault / "Logs").is_dir()


def test_log_writes_an_entry_with_the_expected_schema(logger, vault):
    logger.log("send_email", actor="claude", target="client@example.com",
               parameters={"subject": "Invoice"}, result="success")

    entries = read_today(vault)
    assert len(entries) == 1
    e = entries[0]
    for field in ("timestamp", "action_type", "actor", "target",
                  "parameters", "approval_status", "approved_by", "result"):
        assert field in e, f"missing field: {field}"
    assert e["action_type"] == "send_email"
    assert e["actor"] == "claude"
    assert e["parameters"] == {"subject": "Invoice"}
    # timestamp must be machine-readable, not a display string
    datetime.fromisoformat(e["timestamp"])


def test_entries_accumulate_in_one_file_per_day(logger, vault):
    for i in range(3):
        logger.log("process_inbox", target=f"item-{i}")

    entries = read_today(vault)
    assert [e["target"] for e in entries] == ["item-0", "item-1", "item-2"]
    assert len(list((vault / "Logs").glob("????-??-??.json"))) == 1


def test_optional_fields_are_omitted_when_empty(logger, vault):
    logger.log("health_check")
    e = read_today(vault)[0]
    assert "error" not in e
    assert "metadata" not in e


def test_error_and_metadata_are_included_when_supplied(logger, vault):
    logger.log("send_email", error="smtp timeout", metadata={"attempt": 3})
    e = read_today(vault)[0]
    assert e["error"] == "smtp timeout"
    assert e["metadata"] == {"attempt": 3}


# ---------------------------------------------------------------------------
# Approval semantics — the HITL trail
# ---------------------------------------------------------------------------

def test_log_error_marks_the_result_as_error(logger, vault):
    logger.log_error("post_linkedin", actor="agent", error="429 rate limit")
    e = read_today(vault)[0]
    assert e["result"] == "error"
    assert e["error"] == "429 rate limit"


def test_approval_request_is_recorded_as_pending_and_not_yet_done(logger, vault):
    logger.log_approval_request("send_email", "client@example.com", {"subject": "Hi"})
    e = read_today(vault)[0]
    assert e["approval_status"] == "pending"
    assert e["result"] == "awaiting_approval"
    assert e["approved_by"] == ""


def test_approval_records_who_approved_it(logger, vault):
    logger.log_approved("send_email", "client@example.com", approved_by="hamza")
    e = read_today(vault)[0]
    assert e["approval_status"] == "approved"
    assert e["approved_by"] == "hamza"
    assert e["actor"] == "human"


def test_a_request_and_its_approval_are_two_separate_entries(logger, vault):
    """The trail must show that a human acted, not just the final outcome."""
    logger.log_approval_request("send_email", "client@example.com", {})
    logger.log_approved("send_email", "client@example.com", approved_by="hamza")

    entries = read_today(vault)
    assert len(entries) == 2
    assert entries[0]["approval_status"] == "pending"
    assert entries[1]["approval_status"] == "approved"


# ---------------------------------------------------------------------------
# Retention
# ---------------------------------------------------------------------------

def make_log(vault: Path, days_ago: int) -> Path:
    d = datetime.now() - timedelta(days=days_ago)
    f = vault / "Logs" / f"{d:%Y-%m-%d}.json"
    f.write_text("[]", encoding="utf-8")
    return f


def test_purge_deletes_logs_past_the_retention_window(logger, vault, monkeypatch):
    monkeypatch.setattr(al, "RETENTION_DAYS", 90)
    old = make_log(vault, 120)
    older = make_log(vault, 200)
    recent = make_log(vault, 10)

    deleted = logger.purge_old_logs()

    assert deleted == 2
    assert not old.exists() and not older.exists()
    assert recent.exists()


def test_purge_keeps_logs_inside_the_window(logger, vault, monkeypatch):
    monkeypatch.setattr(al, "RETENTION_DAYS", 90)
    kept = [make_log(vault, n) for n in (0, 1, 45, 89)]

    assert logger.purge_old_logs() == 0
    assert all(f.exists() for f in kept)


def test_purge_ignores_files_that_are_not_dated_logs(logger, vault, monkeypatch):
    monkeypatch.setattr(al, "RETENTION_DAYS", 90)
    summary = vault / "Logs" / "audit_summary.md"
    summary.write_text("# summary", encoding="utf-8")
    state = vault / "Logs" / ".health_state.json"
    state.write_text("{}", encoding="utf-8")
    make_log(vault, 200)

    assert logger.purge_old_logs() == 1
    assert summary.exists(), "the summary report must survive a purge"
    assert state.exists(), "component health state must survive a purge"


def test_purge_is_safe_to_run_on_an_empty_log_directory(logger):
    assert logger.purge_old_logs() == 0


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def test_generate_summary_writes_a_markdown_report(logger, vault):
    logger.log("send_email", result="success")
    logger.log("send_email", result="success")
    logger.log("post_linkedin", result="error", error="429")

    out = logger.generate_summary(days=7)

    assert out.exists()
    assert out.name == "audit_summary.md"
    text = out.read_text(encoding="utf-8")
    assert "send_email" in text
    assert "post_linkedin" in text
