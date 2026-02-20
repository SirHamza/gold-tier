"""facebook_watcher.py — Facebook Page & Instagram notification watcher (Gold Tier)

Polls Facebook Graph API for:
  - New comments on Facebook Page posts
  - New mentions of the Page
  - New Instagram comments / mentions

New items are written to Needs_Action/FACEBOOK_<id>.md for Claude to process.
Requires: FACEBOOK_PAGE_ACCESS_TOKEN, FACEBOOK_PAGE_ID
Optional:  INSTAGRAM_ACCOUNT_ID (for Instagram monitoring)
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

from base_watcher import BaseWatcher

VAULT_PATH = Path(os.getenv("VAULT_PATH", "../AI_Employee_Vault"))
PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "")
PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
IG_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
GRAPH_VERSION = "v21.0"
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class FacebookWatcher(BaseWatcher):
    def __init__(self, vault_path: str):
        super().__init__(vault_path, check_interval=600)  # 10 minutes
        self.processed_ids: set = set()
        self._load_state()

    def _state_file(self) -> Path:
        return self.vault_path / ".facebook_watcher_state.json"

    def _load_state(self):
        sf = self._state_file()
        if sf.exists():
            try:
                data = json.loads(sf.read_text())
                self.processed_ids = set(data.get("processed_ids", []))
            except Exception:
                self.processed_ids = set()

    def _save_state(self):
        sf = self._state_file()
        sf.write_text(json.dumps({"processed_ids": list(self.processed_ids)}, indent=2))

    def _graph_get(self, path: str, extra_params: dict = None) -> dict | None:
        if not PAGE_TOKEN:
            self.logger.warning("FACEBOOK_PAGE_ACCESS_TOKEN not set — skipping")
            return None

        import urllib.request
        import urllib.parse

        params = {"access_token": PAGE_TOKEN}
        if extra_params:
            params.update(extra_params)

        url = f"https://graph.facebook.com/{GRAPH_VERSION}{path}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            self.logger.error(f"Graph API error on {path}: {e}")
            return None

    def check_for_updates(self) -> list:
        if not PAGE_TOKEN or not PAGE_ID:
            self.logger.warning("FACEBOOK_PAGE_ACCESS_TOKEN / FACEBOOK_PAGE_ID not configured. Skipping.")
            return []

        items = []

        # 1. Facebook Page comments on recent posts
        posts_data = self._graph_get(
            f"/{PAGE_ID}/posts",
            {"fields": "id,message,created_time", "limit": "5"}
        )
        if posts_data and posts_data.get("data"):
            for post in posts_data["data"]:
                post_id = post["id"]
                comments_data = self._graph_get(
                    f"/{post_id}/comments",
                    {"fields": "id,from,message,created_time", "limit": "10"}
                )
                if comments_data and comments_data.get("data"):
                    for comment in comments_data["data"]:
                        cid = comment["id"]
                        if cid not in self.processed_ids:
                            items.append({
                                "type": "facebook_comment",
                                "id": cid,
                                "post_id": post_id,
                                "post_preview": (post.get("message") or "")[:80],
                                "author_name": comment.get("from", {}).get("name", "Unknown"),
                                "message": comment.get("message", ""),
                                "created_time": comment.get("created_time", ""),
                            })

        # 2. Instagram comments (if configured)
        if IG_ACCOUNT_ID:
            ig_media = self._graph_get(
                f"/{IG_ACCOUNT_ID}/media",
                {"fields": "id,caption,timestamp", "limit": "5"}
            )
            if ig_media and ig_media.get("data"):
                for media in ig_media["data"]:
                    media_id = media["id"]
                    comments_data = self._graph_get(
                        f"/{media_id}/comments",
                        {"fields": "id,username,text,timestamp", "limit": "10"}
                    )
                    if comments_data and comments_data.get("data"):
                        for comment in comments_data["data"]:
                            cid = comment["id"]
                            if cid not in self.processed_ids:
                                items.append({
                                    "type": "instagram_comment",
                                    "id": cid,
                                    "media_id": media_id,
                                    "media_preview": (media.get("caption") or "")[:80],
                                    "author_name": comment.get("username", "unknown"),
                                    "message": comment.get("text", ""),
                                    "created_time": comment.get("timestamp", ""),
                                })

        return items

    def create_action_file(self, item: dict) -> Path:
        item_id = item["id"]
        self.processed_ids.add(item_id)
        self._save_state()

        filename = f"FACEBOOK_{item['type'].upper()}_{item_id[-8:]}.md"
        filepath = self.needs_action / filename

        if DRY_RUN:
            self.logger.info(f"[DRY RUN] Would create: {filename}")
            return filepath

        platform = "Instagram" if item["type"] == "instagram_comment" else "Facebook"
        post_key = "media_preview" if item["type"] == "instagram_comment" else "post_preview"
        author_key = "author_name"

        content = f"""---
type: {item['type']}
platform: "{platform}"
comment_id: "{item_id}"
author: "{item[author_key]}"
created_at: "{item.get('created_time', '')}"
status: pending
---

## {platform} Comment

**Platform:** {platform}
**Author:** {item[author_key]}
**Date:** {item.get('created_time', '')[:10]}
**On post:** {item.get(post_key, '')[:80]}

**Comment:**
> {item['message']}

## Suggested Actions
- [ ] Reply to comment to engage audience
- [ ] Flag as support question if applicable
- [ ] Flag as sales lead if interest shown
- [ ] Report if spam/inappropriate
"""
        filepath.write_text(content, encoding="utf-8")
        return filepath


if __name__ == "__main__":
    watcher = FacebookWatcher(str(VAULT_PATH))
    watcher.run()
