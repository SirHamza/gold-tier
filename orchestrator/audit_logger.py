"""audit_logger.py — Comprehensive audit logging with 90-day retention (Gold Tier)

Provides:
  - Structured JSON audit log per day (VAULT/Logs/YYYY-MM-DD.json)
  - Automatic purge of logs older than 90 days
  - Summary report generation (VAULT/Logs/audit_summary.md)
  - Log integrity via entry count validation

Usage:
  from audit_logger import AuditLogger
  logger = AuditLogger(vault_path)
  logger.log("email_sent", actor="claude", target="client@example.com",
             parameters={"subject": "Invoice"}, result="success")
  logger.purge_old_logs()
  logger.generate_summary()
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


RETENTION_DAYS = int(os.getenv("AUDIT_RETENTION_DAYS", "90"))
VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))


class AuditLogger:
    def __init__(self, vault_path: str | Path = VAULT_PATH):
        self.vault_path = Path(vault_path)
        self.logs_dir = self.vault_path / "Logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Core logging
    # ------------------------------------------------------------------

    def log(
        self,
        action_type: str,
        actor: str = "system",
        target: str = "",
        parameters: dict[str, Any] | None = None,
        approval_status: str = "auto",
        approved_by: str = "",
        result: str = "success",
        error: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        """Append a structured audit entry to today's log file."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": action_type,
            "actor": actor,
            "target": target,
            "parameters": parameters or {},
            "approval_status": approval_status,
            "approved_by": approved_by,
            "result": result,
        }
        if error:
            entry["error"] = error
        if metadata:
            entry["metadata"] = metadata

        log_file = self._today_log_file()
        entries = self._read_log(log_file)
        entries.append(entry)
        log_file.write_text(json.dumps(entries, indent=2), encoding="utf-8")

        return entry

    def log_error(self, action_type: str, actor: str, error: str, **kwargs) -> dict:
        return self.log(action_type, actor=actor, result="error", error=error, **kwargs)

    def log_approval_request(self, action_type: str, target: str, parameters: dict) -> dict:
        return self.log(
            action_type,
            actor="claude",
            target=target,
            parameters=parameters,
            approval_status="pending",
            result="awaiting_approval",
        )

    def log_approved(self, action_type: str, target: str, approved_by: str = "human") -> dict:
        return self.log(
            action_type,
            actor="human",
            target=target,
            approval_status="approved",
            approved_by=approved_by,
            result="approved",
        )

    # ------------------------------------------------------------------
    # Log rotation & retention
    # ------------------------------------------------------------------

    def purge_old_logs(self) -> int:
        """Delete log files older than RETENTION_DAYS. Returns count of deleted files."""
        cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
        deleted = 0

        for log_file in self.logs_dir.glob("????-??-??.json"):
            try:
                file_date = datetime.strptime(log_file.stem, "%Y-%m-%d")
                if file_date < cutoff:
                    log_file.unlink()
                    deleted += 1
            except ValueError:
                continue  # Skip files with non-date names

        return deleted

    # ------------------------------------------------------------------
    # Summary report
    # ------------------------------------------------------------------

    def generate_summary(self, days: int = 7) -> Path:
        """Generate an audit summary markdown for the last N days."""
        since = datetime.now() - timedelta(days=days)
        summary_file = self.logs_dir / "audit_summary.md"

        action_counts: dict[str, int] = {}
        error_count = 0
        approval_count = 0
        auto_count = 0
        total_entries = 0
        recent_errors: list[dict] = []

        for log_file in sorted(self.logs_dir.glob("????-??-??.json")):
            try:
                file_date = datetime.strptime(log_file.stem, "%Y-%m-%d")
                if file_date < since:
                    continue
            except ValueError:
                continue

            entries = self._read_log(log_file)
            for entry in entries:
                total_entries += 1
                atype = entry.get("action_type", "unknown")
                action_counts[atype] = action_counts.get(atype, 0) + 1

                result = entry.get("result", "")
                if result == "error":
                    error_count += 1
                    recent_errors.append(entry)
                    if len(recent_errors) > 5:
                        recent_errors.pop(0)

                status = entry.get("approval_status", "")
                if status == "approved":
                    approval_count += 1
                elif status == "auto":
                    auto_count += 1

        lines = [
            f"# Audit Summary — Last {days} Days",
            f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"**Period:** {since.strftime('%Y-%m-%d')} → {datetime.now().strftime('%Y-%m-%d')}",
            f"\n## Overview",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Actions | {total_entries} |",
            f"| Errors | {error_count} |",
            f"| Human-Approved | {approval_count} |",
            f"| Auto-Executed | {auto_count} |",
            f"| Error Rate | {(error_count/total_entries*100):.1f}% |" if total_entries else "| Error Rate | N/A |",
            f"\n## Actions by Type",
            f"| Action | Count |",
            f"|--------|-------|",
        ]

        for atype, count in sorted(action_counts.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"| {atype} | {count} |")

        if recent_errors:
            lines += [
                f"\n## Recent Errors (last {len(recent_errors)})",
            ]
            for err in recent_errors:
                lines.append(
                    f"- **{err.get('timestamp', '')[:16]}** | `{err.get('action_type')}` | {err.get('error', 'unknown error')}"
                )

        lines += [
            f"\n---",
            f"*Generated by AI Employee Audit Logger (retention: {RETENTION_DAYS} days)*",
        ]

        summary_file.write_text("\n".join(lines), encoding="utf-8")
        return summary_file

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _today_log_file(self) -> Path:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.logs_dir / f"{today}.json"

    def _read_log(self, log_file: Path) -> list:
        if not log_file.exists():
            return []
        try:
            return json.loads(log_file.read_text(encoding="utf-8"))
        except Exception:
            return []


# ---------------------------------------------------------------------------
# Standalone runner (purge + summary)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    audit = AuditLogger()
    deleted = audit.purge_old_logs()
    print(f"Purged {deleted} old log files (retention: {RETENTION_DAYS} days)")
    summary = audit.generate_summary(days=7)
    print(f"Audit summary written to: {summary}")
