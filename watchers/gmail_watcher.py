"""gmail_watcher.py — Watches Gmail for important unread messages"""
import os
from pathlib import Path
from datetime import datetime
from base_watcher import BaseWatcher

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class GmailWatcher(BaseWatcher):
    def __init__(self, vault_path: str, credentials_path: str):
        super().__init__(vault_path, check_interval=120)
        self.credentials_path = credentials_path
        self.processed_ids: set = set()
        self._init_service()

    def _init_service(self):
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            self.creds = Credentials.from_authorized_user_file(self.credentials_path)
            self.service = build("gmail", "v1", credentials=self.creds)
            self.logger.info("Gmail service initialized")
        except Exception as e:
            self.logger.error(f"Failed to init Gmail service: {e}")
            self.service = None

    def check_for_updates(self) -> list:
        if not self.service:
            return []
        results = self.service.users().messages().list(
            userId="me", q="is:unread is:important"
        ).execute()
        messages = results.get("messages", [])
        return [m for m in messages if m["id"] not in self.processed_ids]

    def create_action_file(self, message) -> Path:
        msg = self.service.users().messages().get(
            userId="me", id=message["id"]
        ).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        sender = headers.get("From", "Unknown")
        subject = headers.get("Subject", "No Subject")
        snippet = msg.get("snippet", "")

        content = f"""---
type: email
from: {sender}
subject: {subject}
received: {datetime.now().isoformat()}
priority: high
status: pending
---

## Email Content
{snippet}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
"""
        filepath = self.needs_action / f"EMAIL_{message['id']}.md"
        if not DRY_RUN:
            filepath.write_text(content, encoding="utf-8")
        else:
            self.logger.info(f"[DRY RUN] Would create: {filepath.name}")
        self.processed_ids.add(message["id"])
        return filepath


if __name__ == "__main__":
    import sys
    vault = sys.argv[1] if len(sys.argv) > 1 else "../AI_Employee_Vault"
    creds = sys.argv[2] if len(sys.argv) > 2 else "credentials.json"
    GmailWatcher(vault, creds).run()
