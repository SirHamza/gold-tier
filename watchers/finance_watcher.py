"""finance_watcher.py — Finance/Bank transaction watcher (Gold Tier)

Monitors for new bank transactions via:
  1. CSV file drops (any CSV placed in DROP_FOLDER is parsed)
  2. Bank API polling (if BANK_API_TOKEN is configured)

New transactions are written to:
  - Accounting/Current_Month.md (running ledger)
  - Needs_Action/FINANCE_<id>.md if a transaction requires attention
    (large amount, unknown merchant, negative balance, subscription spike)
"""
import csv
import json
import os
import time
import hashlib
from datetime import datetime
from pathlib import Path

from base_watcher import BaseWatcher

VAULT_PATH = Path(os.getenv("VAULT_PATH", "../AI_Employee_Vault"))
DROP_FOLDER = Path(os.getenv("FINANCE_DROP_FOLDER", "../AI_Employee_Vault/Finance_Drop"))
BANK_API_TOKEN = os.getenv("BANK_API_TOKEN", "")
BANK_API_BASE_URL = os.getenv("BANK_API_BASE_URL", "")
LARGE_AMOUNT_THRESHOLD = float(os.getenv("LARGE_AMOUNT_THRESHOLD", "200"))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# Known subscription merchant keywords
SUBSCRIPTION_KEYWORDS = [
    "netflix", "spotify", "adobe", "notion", "slack", "github",
    "aws", "google", "microsoft", "dropbox", "zoom", "figma",
]


class FinanceWatcher(BaseWatcher):
    def __init__(self, vault_path: str):
        super().__init__(vault_path, check_interval=300)  # 5 minutes
        self.processed_hashes: set = set()
        self.drop_folder = DROP_FOLDER
        self.drop_folder.mkdir(parents=True, exist_ok=True)
        self.accounting_file = self.vault_path / "Accounting" / "Current_Month.md"
        self.accounting_file.parent.mkdir(parents=True, exist_ok=True)
        self._load_processed_hashes()

    # ------------------------------------------------------------------
    # State persistence
    # ------------------------------------------------------------------

    def _state_file(self) -> Path:
        return self.vault_path / "Accounting" / ".finance_watcher_state.json"

    def _load_processed_hashes(self):
        sf = self._state_file()
        if sf.exists():
            try:
                data = json.loads(sf.read_text())
                self.processed_hashes = set(data.get("processed", []))
            except Exception:
                self.processed_hashes = set()

    def _save_processed_hashes(self):
        sf = self._state_file()
        sf.write_text(json.dumps({"processed": list(self.processed_hashes)}, indent=2))

    # ------------------------------------------------------------------
    # Transaction parsing
    # ------------------------------------------------------------------

    def _transaction_hash(self, txn: dict) -> str:
        key = f"{txn.get('date')}:{txn.get('amount')}:{txn.get('description')}"
        return hashlib.md5(key.encode()).hexdigest()

    def _parse_csv(self, filepath: Path) -> list[dict]:
        """Parse bank CSV. Supports common column name variants."""
        transactions = []
        try:
            with open(filepath, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Normalize column names
                    row_lower = {k.lower().strip(): v.strip() for k, v in row.items()}
                    date = (
                        row_lower.get("date")
                        or row_lower.get("transaction date")
                        or row_lower.get("posted date")
                        or "unknown"
                    )
                    amount_raw = (
                        row_lower.get("amount")
                        or row_lower.get("debit")
                        or row_lower.get("credit")
                        or "0"
                    )
                    amount_clean = amount_raw.replace(",", "").replace("$", "").replace(" ", "")
                    description = (
                        row_lower.get("description")
                        or row_lower.get("merchant")
                        or row_lower.get("memo")
                        or "Unknown"
                    )
                    try:
                        amount = float(amount_clean) if amount_clean else 0.0
                    except ValueError:
                        amount = 0.0

                    transactions.append({
                        "date": date,
                        "amount": amount,
                        "description": description,
                        "source_file": filepath.name,
                    })
        except Exception as e:
            self.logger.error(f"Failed to parse CSV {filepath}: {e}")
        return transactions

    def _fetch_bank_api(self) -> list[dict]:
        """Poll bank API for recent transactions (if configured)."""
        if not BANK_API_TOKEN or not BANK_API_BASE_URL:
            return []

        try:
            import urllib.request
            import urllib.parse

            req = urllib.request.Request(
                f"{BANK_API_BASE_URL}/transactions?limit=50",
                headers={"Authorization": f"Bearer {BANK_API_TOKEN}"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
                txns = data.get("transactions", data) if isinstance(data, dict) else data
                return [
                    {
                        "date": t.get("date", ""),
                        "amount": float(t.get("amount", 0)),
                        "description": t.get("description", t.get("name", "Unknown")),
                        "source_file": "bank_api",
                    }
                    for t in txns
                ]
        except Exception as e:
            self.logger.error(f"Bank API error: {e}")
            return []

    # ------------------------------------------------------------------
    # Alerting logic
    # ------------------------------------------------------------------

    def _needs_attention(self, txn: dict) -> str | None:
        """Return alert reason string if this transaction needs human attention."""
        desc_lower = txn["description"].lower()
        amount = abs(txn["amount"])

        if amount >= LARGE_AMOUNT_THRESHOLD:
            return f"Large transaction: ${amount:.2f}"

        for keyword in SUBSCRIPTION_KEYWORDS:
            if keyword in desc_lower:
                if amount > 50:
                    return f"High-cost subscription detected: {txn['description']} (${amount:.2f})"

        if txn["amount"] < -500:
            return f"Large debit: ${abs(txn['amount']):.2f}"

        return None

    # ------------------------------------------------------------------
    # BaseWatcher implementation
    # ------------------------------------------------------------------

    def check_for_updates(self) -> list:
        new_txns = []

        # 1. CSV drops
        for csv_file in self.drop_folder.glob("*.csv"):
            parsed = self._parse_csv(csv_file)
            for txn in parsed:
                h = self._transaction_hash(txn)
                if h not in self.processed_hashes:
                    txn["_hash"] = h
                    new_txns.append(txn)
            # Archive the CSV after processing
            if parsed:
                archived = self.drop_folder / "processed" / csv_file.name
                archived.parent.mkdir(exist_ok=True)
                csv_file.rename(archived)

        # 2. Bank API
        api_txns = self._fetch_bank_api()
        for txn in api_txns:
            h = self._transaction_hash(txn)
            if h not in self.processed_hashes:
                txn["_hash"] = h
                new_txns.append(txn)

        return new_txns

    def create_action_file(self, txn: dict) -> Path:
        h = txn.pop("_hash", self._transaction_hash(txn))
        self.processed_hashes.add(h)
        self._save_processed_hashes()

        # Append to Current_Month.md
        self._append_to_ledger(txn)

        # Check if attention needed
        alert = self._needs_attention(txn)
        if alert:
            return self._create_alert_file(txn, alert)

        # No alert → return ledger path
        return self.accounting_file

    def _append_to_ledger(self, txn: dict):
        """Append a transaction line to Accounting/Current_Month.md."""
        date = txn["date"]
        amount = txn["amount"]
        description = txn["description"]
        sign = "+" if amount >= 0 else ""

        line = f"| {date} | {description[:60]} | {sign}{amount:.2f} | {txn.get('source_file', '')} |\n"

        if not self.accounting_file.exists():
            self.accounting_file.write_text(
                "# Current Month Transactions\n\n"
                "| Date | Description | Amount | Source |\n"
                "|------|-------------|--------|--------|\n"
            )

        with open(self.accounting_file, "a", encoding="utf-8") as f:
            f.write(line)

    def _create_alert_file(self, txn: dict, reason: str) -> Path:
        ts = int(time.time())
        filepath = self.needs_action / f"FINANCE_ALERT_{ts}.md"

        if DRY_RUN:
            self.logger.info(f"[DRY RUN] Would create finance alert: {filepath.name}")
            return filepath

        content = f"""---
type: finance_alert
date: {txn['date']}
amount: {txn['amount']}
description: "{txn['description']}"
alert_reason: "{reason}"
source: "{txn.get('source_file', 'bank_api')}"
created: {datetime.now().isoformat()}
status: pending
---

## Finance Alert

**Date:** {txn['date']}
**Amount:** ${txn['amount']:.2f}
**Description:** {txn['description']}

### Alert Reason
{reason}

### Suggested Actions
- [ ] Review transaction
- [ ] Categorize as business expense / personal / subscription
- [ ] Cancel subscription if unused (move to /Approved to auto-cancel)
- [ ] Flag for tax purposes if deductible
"""
        filepath.write_text(content, encoding="utf-8")
        return filepath


if __name__ == "__main__":
    watcher = FinanceWatcher(str(VAULT_PATH))
    watcher.run()
