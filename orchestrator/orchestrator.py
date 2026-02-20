"""orchestrator.py — Master process: folder watching + Claude Code triggering"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Orchestrator] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Gold tier: import audit logger + retry handler if available
try:
    sys.path.insert(0, str(Path(__file__).parent))
    from audit_logger import AuditLogger
    from retry_handler import with_retry, GracefulDegradation, health, TransientError
    _audit = AuditLogger()
    HAS_GOLD_MODULES = True
except ImportError:
    HAS_GOLD_MODULES = False
    _audit = None


def log_action(action_type: str, details: dict):
    """Append action to today's JSON log (Gold: also via AuditLogger)."""
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    LOGS.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action_type": action_type,
        "actor": "orchestrator",
        **details,
    }
    existing = []
    if log_file.exists():
        try:
            existing = json.loads(log_file.read_text())
        except Exception:
            existing = []
    existing.append(entry)
    log_file.write_text(json.dumps(existing, indent=2))

    if HAS_GOLD_MODULES and _audit:
        _audit.log(
            action_type,
            actor="orchestrator",
            result=details.get("result", "success"),
            parameters=details,
        )

VAULT_PATH = Path(os.getenv("VAULT_PATH", "../AI_Employee_Vault"))
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
APPROVED = VAULT_PATH / "Approved"
DONE = VAULT_PATH / "Done"
LOGS = VAULT_PATH / "Logs"
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))  # seconds
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# Root of the project (parent of orchestrator/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# MCP server routing table: action_type → {cwd, tool, skill}
MCP_SERVERS = {
    # --- Silver tier ---
    "send_email": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "email_mcp"),
        "tool": "send_email",
        "skill": "/send-email",
    },
    "draft_email": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "email_mcp"),
        "tool": "draft_email",
        "skill": "/send-email",
    },
    "reply_whatsapp": {
        "cwd": None,
        "tool": None,
        "skill": None,  # Manual reply — escalate to human
    },
    "post_linkedin": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "linkedin_mcp"),
        "tool": "create_post",
        "skill": "/post-linkedin",
    },
    "create_plan": {
        "cwd": None,
        "tool": None,
        "skill": "/create-plan",
    },
    # --- Gold tier ---
    "post_twitter": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "twitter_mcp"),
        "tool": "create_tweet",
        "skill": "/post-twitter",
    },
    "post_facebook": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "facebook_mcp"),
        "tool": "create_facebook_post",
        "skill": "/post-facebook",
    },
    "post_instagram": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "facebook_mcp"),
        "tool": "create_instagram_post",
        "skill": "/post-facebook",
    },
    "odoo_create_invoice": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "odoo_mcp"),
        "tool": "odoo_create_invoice",
        "skill": "/odoo-accounting",
    },
    "odoo_confirm_invoice": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "odoo_mcp"),
        "tool": "odoo_confirm_invoice",
        "skill": "/odoo-accounting",
    },
    "odoo_create_customer": {
        "cwd": str(PROJECT_ROOT / "mcp_servers" / "odoo_mcp"),
        "tool": "odoo_create_customer",
        "skill": "/odoo-accounting",
    },
    "finance_alert": {
        "cwd": None,
        "tool": None,
        "skill": "/weekly-audit",  # Route finance alerts through weekly audit
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_frontmatter(filepath: Path) -> dict:
    """Extract YAML frontmatter key:value pairs from a markdown file.

    Supports simple scalar values only (strings, booleans, unquoted text).
    Returns empty dict if no frontmatter block found.
    """
    text = filepath.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return {}

    frontmatter = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        frontmatter[key] = value
    return frontmatter


def trigger_claude(task_description: str, cwd: str | None = None):
    """Trigger Claude Code with a prompt string."""
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would trigger Claude: {task_description[:120]}")
        return True

    work_dir = cwd or str(VAULT_PATH)
    cmd = [
        "claude",
        "--dangerously-skip-permissions",
        "-p", task_description,
    ]
    logger.info(f"Triggering Claude: {task_description[:80]}...")
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300, cwd=work_dir
        )
        if result.returncode != 0:
            logger.error(f"Claude error: {result.stderr[:200]}")
            return False
        logger.info("Claude completed task")
        return True
    except subprocess.TimeoutExpired:
        logger.error("Claude timed out after 300s")
        return False
    except FileNotFoundError:
        logger.error("Claude Code not found. Install: npm install -g @anthropic/claude-code")
        return False


def dispatch_via_mcp(action_type: str, approved_file: Path) -> bool:
    """Build a targeted Claude prompt that invokes the correct MCP tool.

    Returns True on success, False on failure.
    """
    routing = MCP_SERVERS.get(action_type)
    if routing is None:
        logger.warning(f"Unknown action_type '{action_type}' — falling back to generic Claude")
        return trigger_claude(
            f"Process the approved file at {approved_file}. "
            "Execute the action described and log the result."
        )

    skill = routing.get("skill")
    mcp_cwd = routing.get("cwd")

    if action_type == "reply_whatsapp":
        # WhatsApp replies are manual — create escalation
        logger.info(f"WhatsApp reply requires human action: {approved_file.name}")
        return False

    if skill:
        prompt = (
            f"Run {skill} for the file: {approved_file}. "
            f"The action_type is '{action_type}'. "
            "Read the file's frontmatter and body for all parameters. "
            "Execute the action, log the result to /Logs, and move the file to /Done."
        )
    else:
        prompt = (
            f"Process approved file {approved_file} with action_type='{action_type}'. "
            "Execute the appropriate action and log the result."
        )

    return trigger_claude(prompt, cwd=mcp_cwd)


# ---------------------------------------------------------------------------
# Main watch loops
# ---------------------------------------------------------------------------

def process_needs_action():
    """Check Needs_Action folder and trigger Claude if files exist."""
    files = list(NEEDS_ACTION.glob("*.md"))
    if files:
        logger.info(f"Found {len(files)} items in Needs_Action")
        task = (
            f"Check the /Needs_Action folder. There are {len(files)} items to process. "
            "For each item: read it, create a Plan.md in /Plans, "
            "and if approval is needed create a file in /Pending_Approval. "
            "Update Dashboard.md with status. Move processed items to /Done."
        )
        trigger_claude(task)
        log_action("needs_action_processed", {"file_count": len(files)})


def process_approved():
    """Check Approved folder and execute approved actions via MCP routing."""
    files = list(APPROVED.glob("*.md"))
    if not files:
        return

    logger.info(f"Found {len(files)} approved items")
    DONE.mkdir(parents=True, exist_ok=True)

    for approved_file in files:
        try:
            meta = parse_frontmatter(approved_file)
            action_type = meta.get("action_type", "generic")
            logger.info(f"Dispatching '{action_type}' for {approved_file.name}")

            success = dispatch_via_mcp(action_type, approved_file)

            if success:
                dest = DONE / approved_file.name
                shutil.move(str(approved_file), str(dest))
                log_action("approved_executed", {
                    "file": approved_file.name,
                    "action_type": action_type,
                    "result": "success",
                })
                logger.info(f"Moved to Done: {approved_file.name}")
            else:
                # Create escalation file in Needs_Action
                ts = int(time.time())
                esc_file = VAULT_PATH / "Needs_Action" / f"ESCALATION_MCP_FAIL_{ts}.md"
                esc_file.write_text(
                    f"""---
type: escalation
severity: error
original_file: "{approved_file.name}"
action_type: "{action_type}"
timestamp: "{datetime.now().isoformat()}"
---

## MCP Dispatch Failure

The orchestrator could not automatically execute the approved action.

**File:** `{approved_file.name}`
**Action type:** `{action_type}`
**Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

### Required Action
Please manually review and execute, or re-approve with corrected parameters.
""",
                    encoding="utf-8",
                )
                log_action("approved_failed", {
                    "file": approved_file.name,
                    "action_type": action_type,
                    "result": "escalated",
                })
                logger.error(f"Escalated failure for {approved_file.name}")

        except Exception as e:
            logger.error(f"Error processing {approved_file.name}: {e}", exc_info=True)


def run():
    logger.info(f"Orchestrator started (DRY_RUN={DRY_RUN}, interval={CHECK_INTERVAL}s)")
    logger.info(f"Vault: {VAULT_PATH.resolve()}")

    while True:
        try:
            process_needs_action()
            process_approved()
        except Exception as e:
            logger.error(f"Orchestrator error: {e}", exc_info=True)
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    run()
