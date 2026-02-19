"""whatsapp_watcher.py — Playwright WhatsApp Web watcher (extends BaseWatcher)

NOTE: headless=False is required — WhatsApp Web detects and blocks headless Chromium.
The browser window only appears once (for QR scan). The persistent context saves the
session so subsequent launches load silently from the saved state.

Usage:
    python watchers/whatsapp_watcher.py
"""
import hashlib
import os
import time
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

from base_watcher import BaseWatcher  # noqa: E402 (run from watchers/ dir)

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
except ImportError:
    raise SystemExit("playwright not installed. Run: pip install playwright && playwright install chromium")

VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")
WHATSAPP_SESSION_PATH = os.getenv("WHATSAPP_SESSION_PATH", "./sessions/whatsapp")

# Keywords that elevate a message to Needs_Action (pulled from Company_Handbook)
PRIORITY_KEYWORDS = [
    "urgent", "asap", "invoice", "payment", "contract", "deadline",
    "meeting", "call", "review", "approve", "sign", "hire",
]


class WhatsAppWatcher(BaseWatcher):
    def __init__(self):
        super().__init__(vault_path=VAULT_PATH, check_interval=30)
        self.session_path = Path(WHATSAPP_SESSION_PATH)
        self.session_path.mkdir(parents=True, exist_ok=True)
        self._seen_hashes: set[str] = set()
        self._playwright = None
        self._browser = None
        self._page = None

    # ------------------------------------------------------------------
    # Browser lifecycle
    # ------------------------------------------------------------------

    def _start_browser(self):
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch_persistent_context(
            str(self.session_path),
            headless=False,  # WhatsApp blocks headless — do not change
            args=["--no-sandbox"],
        )
        if self._browser.pages:
            self._page = self._browser.pages[0]
        else:
            self._page = self._browser.new_page()

        self._page.goto("https://web.whatsapp.com")
        self.logger.info("WhatsApp Web opened — scan QR if this is first run")
        # Wait up to 60 s for the chat list to appear (post-login state)
        try:
            self._page.wait_for_selector('[data-testid="chat-list"]', timeout=60_000)
            self.logger.info("WhatsApp session active")
        except PlaywrightTimeout:
            self.logger.warning("Chat list not visible after 60 s — QR scan may still be needed")

    def _ensure_browser(self):
        if self._page is None:
            self._start_browser()

    # ------------------------------------------------------------------
    # BaseWatcher contract
    # ------------------------------------------------------------------

    def check_for_updates(self) -> list:
        self._ensure_browser()

        try:
            self._page.reload()
            self._page.wait_for_selector('[data-testid="chat-list"]', timeout=30_000)
        except PlaywrightTimeout:
            self.logger.warning("Reload timed out — skipping this cycle")
            return []

        new_messages = []

        # Scrape all chats that have unread badge
        unread_chats = self._page.query_selector_all('[data-testid="cell-frame-container"]')
        for chat in unread_chats:
            badge = chat.query_selector('[data-testid="icon-unread-count"]')
            if badge is None:
                continue

            sender_el = chat.query_selector('[data-testid="cell-frame-title"]')
            preview_el = chat.query_selector('[data-testid="last-msg-container"] span[dir="ltr"]')

            sender = sender_el.inner_text().strip() if sender_el else "Unknown"
            text = preview_el.inner_text().strip() if preview_el else ""

            # Deduplication via MD5 of sender+text
            msg_hash = hashlib.md5(f"{sender}|{text}".encode()).hexdigest()[:12]
            if msg_hash in self._seen_hashes:
                continue

            # Keyword filter — only surface priority messages
            text_lower = text.lower()
            if any(kw in text_lower for kw in PRIORITY_KEYWORDS):
                self._seen_hashes.add(msg_hash)
                new_messages.append({
                    "sender": sender,
                    "text": text,
                    "hash": msg_hash,
                    "timestamp": datetime.now().isoformat(),
                })

        return new_messages

    def create_action_file(self, item: dict) -> Path:
        ts = int(time.time())
        filename = f"WHATSAPP_{item['hash']}_{ts}.md"
        filepath = self.needs_action / filename
        content = f"""---
source: whatsapp
action_type: reply_whatsapp
sender: "{item['sender']}"
received_at: "{item['timestamp']}"
priority: high
status: pending
---

## WhatsApp Message — Action Required

**From:** {item['sender']}
**Received:** {item['timestamp']}

**Message:**
> {item['text']}

## Suggested Actions
- Review message context in WhatsApp
- Draft reply (use /send-email if follow-up email needed)
- Update Dashboard.md with outcome
"""
        filepath.write_text(content, encoding="utf-8")
        return filepath

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def shutdown(self):
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()


if __name__ == "__main__":
    watcher = WhatsAppWatcher()
    try:
        watcher.run()
    except KeyboardInterrupt:
        watcher.logger.info("Shutting down")
        watcher.shutdown()
