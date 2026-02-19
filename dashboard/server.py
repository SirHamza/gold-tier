"""dashboard/server.py — AI Employee Web Dashboard Server

Serves a real-time web dashboard that reads the Obsidian vault and displays:
  - System component status
  - Task queue (Needs Action, In Progress, Pending Approval)
  - Financial snapshot
  - Recent activity log
  - Active plans

Usage:
    python dashboard/server.py
    Open: http://localhost:8765

No extra dependencies beyond stdlib + python-dotenv (already in requirements.txt)
"""

import json
import os
import re
import sys
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from dotenv import load_dotenv

# Always load .env from the project root, regardless of working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

PORT = int(os.getenv("DASHBOARD_PORT", "8765"))
_vault_env = os.getenv("VAULT_PATH", str(PROJECT_ROOT / "AI_Employee_Vault"))
# Always resolve to absolute path, using project root as base for relative paths
_vault_path = Path(_vault_env) if Path(_vault_env).is_absolute() else (PROJECT_ROOT / _vault_env)
VAULT_PATH = _vault_path.resolve()
STATIC_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Vault helpers
# ---------------------------------------------------------------------------

def count_md_files(folder: Path) -> int:
    if not folder.exists():
        return 0
    return len(list(folder.glob("*.md")))


def list_md_files(folder: Path, limit: int = 20) -> list[dict]:
    if not folder.exists():
        return []
    files = sorted(folder.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    results = []
    for f in files[:limit]:
        fm = parse_frontmatter(f)
        results.append({
            "filename": f.name,
            "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
            "type": fm.get("type", fm.get("source", "unknown")),
            "action_type": fm.get("action_type", ""),
            "status": fm.get("status", ""),
            "priority": fm.get("priority", "normal"),
            "from": fm.get("from", fm.get("sender", "")),
            "subject": fm.get("subject", ""),
        })
    return results


def parse_frontmatter(filepath: Path) -> dict:
    try:
        text = filepath.read_text(encoding="utf-8")
        match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
        if not match:
            return {}
        fm = {}
        for line in match.group(1).splitlines():
            if ":" not in line:
                continue
            key, _, value = line.partition(":")
            fm[key.strip()] = value.strip().strip('"\'')
        return fm
    except Exception:
        return {}


def get_recent_logs(days: int = 7) -> list[dict]:
    logs_dir = VAULT_PATH / "Logs"
    if not logs_dir.exists():
        return []
    entries = []
    for i in range(days):
        date_str = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        log_file = logs_dir / f"{date_str}.json"
        if log_file.exists():
            try:
                data = json.loads(log_file.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    entries.extend(data)
            except Exception:
                pass
    # Sort newest first, cap at 50
    entries.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return entries[:50]


def get_financial_snapshot() -> dict:
    """Parse Dashboard.md for financial table values."""
    dashboard = VAULT_PATH / "Dashboard.md"
    if not dashboard.exists():
        return {}
    text = dashboard.read_text(encoding="utf-8")

    def extract_val(pattern: str) -> str:
        m = re.search(pattern, text)
        return m.group(1).strip() if m else "—"

    return {
        "bank_balance": extract_val(r"Bank Balance\s*\|\s*([^\|]+)"),
        "revenue_mtd": extract_val(r"Revenue MTD\s*\|\s*([^\|]+)"),
        "outstanding_invoices": extract_val(r"Outstanding Invoices\s*\|\s*([^\|]+)"),
        "monthly_expenses": extract_val(r"Monthly Expenses\s*\|\s*([^\|]+)"),
    }


def get_recent_briefings() -> list[dict]:
    briefings_dir = VAULT_PATH / "Briefings"
    if not briefings_dir.exists():
        return []
    files = sorted(briefings_dir.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    result = []
    for f in files[:5]:
        result.append({
            "filename": f.name,
            "date": f.stem.split("_")[0] if "_" in f.stem else f.stem,
            "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
        })
    return result


def get_active_plans() -> list[dict]:
    plans_dir = VAULT_PATH / "Plans"
    if not plans_dir.exists():
        return []
    files = sorted(plans_dir.glob("PLAN_*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    results = []
    for f in files[:10]:
        fm = parse_frontmatter(f)
        results.append({
            "filename": f.name,
            "category": fm.get("task_category", "unknown"),
            "priority": fm.get("priority", "medium"),
            "effort": fm.get("estimated_effort", "—"),
            "status": fm.get("status", "active"),
            "created_at": fm.get("created_at", ""),
        })
    return results


def build_dashboard_json() -> dict:
    """Assemble all dashboard data into a single JSON object."""
    needs_action = list_md_files(VAULT_PATH / "Needs_Action")
    in_progress = list_md_files(VAULT_PATH / "In_Progress" / "local") + \
                  list_md_files(VAULT_PATH / "In_Progress")
    pending_approval = list_md_files(VAULT_PATH / "Pending_Approval")
    done_count = count_md_files(VAULT_PATH / "Done")

    logs = get_recent_logs()
    financial = get_financial_snapshot()
    briefings = get_recent_briefings()
    plans = get_active_plans()

    # Component status: check if log files or PID files exist recently
    def component_online(log_name: str) -> bool:
        log_file = PROJECT_ROOT / "logs" / f"{log_name}-out.log"
        if not log_file.exists():
            return False
        # Online if log was written in last 5 minutes
        age = datetime.now().timestamp() - log_file.stat().st_mtime
        return age < 300

    return {
        "generated_at": datetime.now().isoformat(),
        "vault_path": str(VAULT_PATH),
        "components": {
            "orchestrator": component_online("orchestrator"),
            "gmail_watcher": component_online("gmail-watcher"),
            "whatsapp_watcher": component_online("whatsapp-watcher"),
            "filesystem_watcher": component_online("filesystem-watcher"),
            "watchdog": component_online("watchdog"),
        },
        "task_counts": {
            "needs_action": len(needs_action),
            "in_progress": len(in_progress),
            "pending_approval": len(pending_approval),
            "done_total": done_count,
        },
        "needs_action": needs_action,
        "in_progress": in_progress,
        "pending_approval": pending_approval,
        "financial": financial,
        "recent_logs": logs[:20],
        "briefings": briefings,
        "active_plans": plans,
    }


# ---------------------------------------------------------------------------
# HTTP Handler
# ---------------------------------------------------------------------------

class DashboardHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Suppress default HTTP logs (too noisy)
        pass

    def send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, filepath: Path):
        try:
            content = filepath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]  # strip query string

        if path == "/" or path == "/index.html":
            self.send_html(STATIC_DIR / "index.html")

        elif path == "/api/dashboard":
            try:
                data = build_dashboard_json()
                self.send_json(data)
            except Exception as e:
                self.send_json({"error": str(e)}, 500)

        elif path == "/api/vault":
            # Quick vault info
            self.send_json({
                "vault_path": str(VAULT_PATH),
                "exists": VAULT_PATH.exists(),
                "folders": [f.name for f in VAULT_PATH.iterdir() if f.is_dir()]
                           if VAULT_PATH.exists() else [],
            })

        else:
            self.send_response(404)
            self.end_headers()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    server = HTTPServer(("0.0.0.0", PORT), DashboardHandler)
    print(f"AI Employee Dashboard running at http://localhost:{PORT}")
    print(f"Vault: {VAULT_PATH}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
        server.shutdown()


if __name__ == "__main__":
    main()
