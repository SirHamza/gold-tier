"""linkedin_watcher.py — LinkedIn REST API watcher + post-mode queuing

Modes:
  watch  (default) — Poll LinkedIn notifications every 300 s (rate-limit safe).
                     Writes LINKEDIN_*.md to Needs_Action on new items.
  post             — Read next Content_Queue/POST_*.md draft → create Pending_Approval file.

Usage:
    python watchers/linkedin_watcher.py [watch|post]

Auth:
    LINKEDIN_ACCESS_TOKEN  — OAuth2 access token
    LINKEDIN_PERSON_URN    — e.g. "urn:li:person:ABC123"
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

# Run from project root or watchers/ directory
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")
LINKEDIN_VERSION = "202502"
BASE_URL = "https://api.linkedin.com"

CONTENT_QUEUE = VAULT_PATH / "Content_Queue"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def linkedin_headers() -> dict:
    return {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "LinkedIn-Version": LINKEDIN_VERSION,
        "X-Restli-Protocol-Version": "2.0.0",
    }


def resolve_person_urn() -> str:
    if PERSON_URN:
        return PERSON_URN
    res = requests.get(f"{BASE_URL}/v2/userinfo", headers=linkedin_headers(), timeout=15)
    res.raise_for_status()
    return f"urn:li:person:{res.json()['sub']}"


# ---------------------------------------------------------------------------
# Watch mode
# ---------------------------------------------------------------------------

class LinkedInWatcher(BaseWatcher):
    """Poll LinkedIn notifications every 5 minutes."""

    def __init__(self):
        super().__init__(vault_path=str(VAULT_PATH), check_interval=300)
        self._seen_hashes: set[str] = set()

    def check_for_updates(self) -> list:
        if not ACCESS_TOKEN:
            self.logger.error("LINKEDIN_ACCESS_TOKEN not set — skipping poll")
            return []

        try:
            actor = resolve_person_urn()
            encoded = requests.utils.quote(actor, safe="")
            res = requests.get(
                f"{BASE_URL}/rest/notifications",
                params={"q": "actorAndCriteria", "actor": actor, "count": 20},
                headers=linkedin_headers(),
                timeout=15,
            )
            if res.status_code == 401:
                self.logger.error("LinkedIn token expired or invalid")
                return []
            res.raise_for_status()
            data = res.json()
        except Exception as exc:
            self.logger.error(f"LinkedIn API error: {exc}")
            return []

        new_items = []
        for notif in data.get("elements", []):
            notif_id = notif.get("entityUrn", str(time.time()))
            notif_hash = hashlib.md5(notif_id.encode()).hexdigest()[:12]
            if notif_hash in self._seen_hashes:
                continue
            self._seen_hashes.add(notif_hash)
            new_items.append({
                "hash": notif_hash,
                "id": notif_id,
                "type": notif.get("notificationType", "unknown"),
                "timestamp": datetime.now().isoformat(),
                "raw": json.dumps(notif, indent=2),
            })
        return new_items

    def create_action_file(self, item: dict) -> Path:
        ts = int(time.time())
        filename = f"LINKEDIN_{item['hash']}_{ts}.md"
        filepath = self.needs_action / filename
        content = f"""---
source: linkedin
action_type: review_linkedin_notification
notification_id: "{item['id']}"
notification_type: "{item['type']}"
received_at: "{item['timestamp']}"
priority: normal
status: pending
---

## LinkedIn Notification

**Type:** {item['type']}
**ID:** {item['id']}
**Received:** {item['timestamp']}

### Raw Payload
```json
{item['raw']}
```

## Suggested Actions
- Review notification and respond if needed
- Use /post-linkedin to create a follow-up post
"""
        filepath.write_text(content, encoding="utf-8")
        return filepath


# ---------------------------------------------------------------------------
# Post mode
# ---------------------------------------------------------------------------

def post_mode():
    """Pick the next queued draft and create a Pending_Approval file."""
    CONTENT_QUEUE.mkdir(parents=True, exist_ok=True)
    PENDING_APPROVAL.mkdir(parents=True, exist_ok=True)

    drafts = sorted(CONTENT_QUEUE.glob("POST_*.md"))
    if not drafts:
        print("No drafts found in Content_Queue/. Run /post-linkedin to create one.")
        return

    draft_file = drafts[0]
    draft_text = draft_file.read_text(encoding="utf-8")

    ts = int(time.time())
    approval_filename = f"APPROVAL_LINKEDIN_{ts}.md"
    approval_file = PENDING_APPROVAL / approval_filename

    approval_content = f"""---
source: linkedin_watcher
action_type: post_linkedin
draft_file: "{draft_file.name}"
created_at: "{datetime.now().isoformat()}"
priority: normal
status: pending_approval
---

## LinkedIn Post — Awaiting Approval

**Draft file:** `{draft_file.name}`
**Queued at:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

{draft_text}

---

## Instructions
- Move this file to `/Approved/` to publish the post
- Edit the content above before approving if needed
- Delete to discard

*Once approved, the orchestrator will dispatch via LinkedIn MCP → create_post tool.*
"""
    approval_file.write_text(approval_content, encoding="utf-8")
    print(f"Created approval request: {approval_filename}")
    print(f"Review at: {approval_file}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "watch"

    if mode == "post":
        post_mode()
    elif mode == "watch":
        watcher = LinkedInWatcher()
        try:
            watcher.run()
        except KeyboardInterrupt:
            watcher.logger.info("Shutting down")
    else:
        print(f"Unknown mode '{mode}'. Use: watch | post")
        sys.exit(1)
