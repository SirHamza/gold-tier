"""watchdog.py — Monitor and auto-restart critical processes"""
import os
import subprocess
import tempfile
import time
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Watchdog] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)

PID_DIR = Path(os.getenv("PID_DIR", str(Path(tempfile.gettempdir()) / "ai_employee")))
PID_DIR.mkdir(parents=True, exist_ok=True)

PROCESSES = {
    "orchestrator": "python orchestrator/orchestrator.py",
    "gmail_watcher": "python watchers/gmail_watcher.py",
    "filesystem_watcher": "python watchers/filesystem_watcher.py",
    "whatsapp_watcher": "python watchers/whatsapp_watcher.py",
}


def is_process_running(pid_file: Path) -> bool:
    if not pid_file.exists():
        return False
    pid = int(pid_file.read_text().strip())
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def notify_human(message: str):
    """Write a notification to vault for human review."""
    vault = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))
    notif = vault / "Needs_Action" / f"SYSTEM_ALERT_{int(time.time())}.md"
    notif.parent.mkdir(parents=True, exist_ok=True)
    notif.write_text(f"""---
type: system_alert
severity: warning
---

## System Alert
{message}

**Time:** {time.strftime('%Y-%m-%d %H:%M:%S')}
""")


def check_and_restart():
    for name, cmd in PROCESSES.items():
        pid_file = PID_DIR / f"{name}.pid"
        if not is_process_running(pid_file):
            logger.warning(f"{name} not running — restarting...")
            proc = subprocess.Popen(cmd.split())
            pid_file.write_text(str(proc.pid))
            notify_human(f"Process '{name}' was automatically restarted.")
            logger.info(f"Restarted {name} with PID {proc.pid}")


if __name__ == "__main__":
    logger.info("Watchdog started")
    while True:
        check_and_restart()
        time.sleep(60)
