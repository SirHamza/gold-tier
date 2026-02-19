#!/usr/bin/env bash
# setup_cron.sh — Linux/Mac cron setup for AI Employee
#
# Usage:
#   chmod +x scheduling/setup_cron.sh
#   ./scheduling/setup_cron.sh
#
# Installs cron entries for:
#   - CEO Briefing:     Mon-Fri 08:00
#   - Weekly Audit:     Sunday 23:00
#   - LinkedIn Post:    Daily 09:00 (post next queued draft)

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAULT_PATH="${PROJECT_ROOT}/AI_Employee_Vault"
LOG_DIR="${PROJECT_ROOT}/logs"
CLAUDE_BIN="${CLAUDE_BIN:-claude}"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Verify claude is available
if ! command -v "$CLAUDE_BIN" &>/dev/null; then
    echo "WARNING: 'claude' not found in PATH. Install: npm install -g @anthropic/claude-code"
    echo "Continuing — update PATH in crontab after installing."
fi

# Detect current crontab (ignore error if empty)
CURRENT_CRON=$(crontab -l 2>/dev/null || true)

# Remove existing AI Employee entries to avoid duplicates
CLEAN_CRON=$(echo "$CURRENT_CRON" | grep -v "# AIEmployee" || true)

# Build new entries
CEO_BRIEFING="0 8 * * 1-5 cd \"$VAULT_PATH\" && $CLAUDE_BIN --dangerously-skip-permissions -p 'Run /ceo-briefing' >> \"$LOG_DIR/ceo-briefing.log\" 2>&1 # AIEmployee"
WEEKLY_AUDIT="0 23 * * 0 cd \"$VAULT_PATH\" && $CLAUDE_BIN --dangerously-skip-permissions -p 'Run /weekly-audit' >> \"$LOG_DIR/weekly-audit.log\" 2>&1 # AIEmployee"
LINKEDIN_POST="0 9 * * * cd \"$PROJECT_ROOT\" && python watchers/linkedin_watcher.py post >> \"$LOG_DIR/linkedin-post.log\" 2>&1 # AIEmployee"

# Install new crontab
NEW_CRON="${CLEAN_CRON}
# ---- AI Employee scheduled tasks ----
${CEO_BRIEFING}
${WEEKLY_AUDIT}
${LINKEDIN_POST}"

echo "$NEW_CRON" | crontab -

echo "Cron entries installed:"
echo "  CEO Briefing  — Mon-Fri 08:00"
echo "  Weekly Audit  — Sunday 23:00"
echo "  LinkedIn Post — Daily 09:00"
echo ""
echo "Verify with: crontab -l"
