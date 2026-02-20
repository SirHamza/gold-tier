"""twitter_watcher.py — Twitter/X mention & DM watcher (Gold Tier)

Polls Twitter API v2 for:
  - New mentions of the authenticated account
  - Keywords/hashtags relevant to the business

New items are written to Needs_Action/TWITTER_<id>.md for Claude to process.
Requires: TWITTER_BEARER_TOKEN
"""
import json
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from base_watcher import BaseWatcher

VAULT_PATH = Path(os.getenv("VAULT_PATH", "../AI_Employee_Vault"))
BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")
MONITOR_KEYWORDS = os.getenv("TWITTER_MONITOR_KEYWORDS", "").split(",")  # comma-separated
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class TwitterWatcher(BaseWatcher):
    def __init__(self, vault_path: str):
        super().__init__(vault_path, check_interval=900)  # 15 minutes (rate limit friendly)
        self.processed_ids: set = set()
        self._load_state()

    def _state_file(self) -> Path:
        return self.vault_path / ".twitter_watcher_state.json"

    def _load_state(self):
        sf = self._state_file()
        if sf.exists():
            try:
                data = json.loads(sf.read_text())
                self.processed_ids = set(data.get("processed_ids", []))
                self._since_id = data.get("since_id")
            except Exception:
                self.processed_ids = set()
                self._since_id = None
        else:
            self._since_id = None

    def _save_state(self):
        sf = self._state_file()
        sf.write_text(json.dumps({
            "processed_ids": list(self.processed_ids),
            "since_id": self._since_id,
        }, indent=2))

    def _twitter_get(self, path: str, params: dict = None) -> dict | None:
        if not BEARER_TOKEN:
            self.logger.warning("TWITTER_BEARER_TOKEN not set — skipping")
            return None

        import urllib.request
        import urllib.parse

        url = f"https://api.twitter.com/2{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)

        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {BEARER_TOKEN}"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            self.logger.error(f"Twitter API error on {path}: {e}")
            return None

    def _get_my_user_id(self) -> str | None:
        data = self._twitter_get("/users/me")
        if data:
            return data.get("data", {}).get("id")
        return None

    def check_for_updates(self) -> list:
        if not BEARER_TOKEN:
            self.logger.warning("TWITTER_BEARER_TOKEN not configured. Skipping.")
            return []

        items = []

        # 1. Fetch mentions
        user_id = self._get_my_user_id()
        if user_id:
            params = {
                "max_results": 10,
                "tweet.fields": "created_at,author_id,text",
                "expansions": "author_id",
                "user.fields": "name,username",
            }
            if self._since_id:
                params["since_id"] = self._since_id

            data = self._twitter_get(f"/users/{user_id}/mentions", params)
            if data and data.get("data"):
                tweets = data["data"]
                users = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
                for tweet in tweets:
                    if tweet["id"] not in self.processed_ids:
                        author = users.get(tweet.get("author_id"), {})
                        items.append({
                            "type": "mention",
                            "id": tweet["id"],
                            "text": tweet["text"],
                            "author_name": author.get("name", "Unknown"),
                            "author_username": author.get("username", "unknown"),
                            "created_at": tweet.get("created_at", datetime.now(timezone.utc).isoformat()),
                        })
                if tweets:
                    # Track newest ID for pagination
                    self._since_id = tweets[0]["id"]

        # 2. Keyword search (if configured)
        for keyword in MONITOR_KEYWORDS:
            keyword = keyword.strip()
            if not keyword:
                continue
            params = {
                "query": f"{keyword} -is:retweet lang:en",
                "max_results": 10,
                "tweet.fields": "created_at,author_id,text",
                "expansions": "author_id",
                "user.fields": "name,username",
            }
            data = self._twitter_get("/tweets/search/recent", params)
            if data and data.get("data"):
                users = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
                for tweet in data["data"]:
                    if tweet["id"] not in self.processed_ids:
                        author = users.get(tweet.get("author_id"), {})
                        items.append({
                            "type": "keyword_match",
                            "keyword": keyword,
                            "id": tweet["id"],
                            "text": tweet["text"],
                            "author_name": author.get("name", "Unknown"),
                            "author_username": author.get("username", "unknown"),
                            "created_at": tweet.get("created_at", datetime.now(timezone.utc).isoformat()),
                        })

        self._save_state()
        return items

    def create_action_file(self, item: dict) -> Path:
        tweet_id = item["id"]
        self.processed_ids.add(tweet_id)
        self._save_state()

        ts = int(time.time())
        filename = f"TWITTER_{item['type'].upper()}_{tweet_id}.md"
        filepath = self.needs_action / filename

        if DRY_RUN:
            self.logger.info(f"[DRY RUN] Would create: {filename}")
            return filepath

        content = f"""---
type: twitter_{item['type']}
tweet_id: "{tweet_id}"
author: "@{item['author_username']} ({item['author_name']})"
created_at: "{item['created_at']}"
keyword: "{item.get('keyword', 'mention')}"
status: pending
---

## Twitter {item['type'].replace('_', ' ').title()}

**From:** @{item['author_username']} ({item['author_name']})
**Date:** {item['created_at'][:10]}
**Tweet:** {item['text']}

## Suggested Actions
- [ ] Reply to engage with the author
- [ ] Like/retweet if relevant
- [ ] Flag as lead if sales opportunity
- [ ] Ignore if not relevant
"""
        filepath.write_text(content, encoding="utf-8")
        return filepath


if __name__ == "__main__":
    watcher = TwitterWatcher(str(VAULT_PATH))
    watcher.run()
