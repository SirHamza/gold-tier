# Personal AI Employee — Gold Tier

> *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

**Tier: Gold** | Built with Claude Code + Obsidian + Python + Node.js MCP

A Digital FTE (Full-Time Equivalent) AI agent that autonomously manages email, WhatsApp, LinkedIn, Twitter/X, Facebook, Instagram, Odoo ERP accounting, and business tasks — 24/7, with human approval for all sensitive actions.

---

## Architecture

```
Gmail / WhatsApp / LinkedIn / Twitter / Facebook / Instagram / Bank / Files
                            ↓
         Python Watchers × 7 (Perception Layer)
                            ↓
              Obsidian Vault (Memory + GUI)
                            ↓
     Claude Code + 10 Agent Skills (Reasoning)
         + Ralph Wiggum Stop Hook (Persistence)
                          ↓ ↓
      Human Approval       MCP Servers × 5 (Actions)
      (HITL Workflow)      Email + LinkedIn + Twitter
                           Facebook + Odoo ERP
                            ↓
    Web Dashboard UI (http://localhost:8765)
                            ↓
      Audit Logger (90-day retention)
    + Error Recovery (exponential backoff)
```

---

## Gold Tier Features

| Feature | Implementation |
|---------|----------------|
| Full cross-domain integration | Personal (email, WhatsApp) + Business (social, accounting) |
| Odoo Community ERP | `mcp_servers/odoo_mcp/` — JSON-RPC invoicing + accounting |
| Facebook/Instagram | `mcp_servers/facebook_mcp/` + `watchers/facebook_watcher.py` |
| Twitter/X | `mcp_servers/twitter_mcp/` + `watchers/twitter_watcher.py` |
| Finance Watcher | Bank CSV drops + API polling → alerts for large transactions |
| Ralph Wiggum Stop Hook | `hooks/stop_hook.py` + `.claude/settings.json` |
| Audit Logging (90-day) | `orchestrator/audit_logger.py` — JSON logs + markdown summary |
| Error Recovery | `orchestrator/retry_handler.py` — exponential backoff + graceful degradation |
| 5 MCP Servers | email, linkedin, twitter, facebook, odoo |
| 10 Agent Skills | 7 Silver + post-twitter, post-facebook, odoo-accounting |

---

## Quick Start

### 1. Prerequisites
```
Python 3.13+   pip install -r requirements.txt
Node.js v24+   cd mcp_servers/email_mcp && npm install
               cd mcp_servers/linkedin_mcp && npm install
               cd mcp_servers/twitter_mcp && npm install
               cd mcp_servers/facebook_mcp && npm install
               cd mcp_servers/odoo_mcp && npm install
Claude Code    npm install -g @anthropic/claude-code
PM2            npm install -g pm2
Odoo 19+       https://www.odoo.com/page/download (Community, local)
```

### 2. Configure Credentials
```bash
cp .env.example .env
# Fill in all sections: Gmail, WhatsApp, LinkedIn, Twitter, Facebook, Odoo
# See .env.example for detailed instructions per credential
```

### 3. Run Everything with PM2
```bash
pm2 start scheduling/pm2.config.js
pm2 save
pm2 startup    # Start on system boot
# Dashboard: http://localhost:8765
```

### 4. Or Run Components Manually
```bash
# Core
python orchestrator/orchestrator.py

# Watchers (each in its own terminal)
python watchers/gmail_watcher.py
python watchers/whatsapp_watcher.py
python watchers/linkedin_watcher.py
python watchers/filesystem_watcher.py
python watchers/finance_watcher.py      # Gold tier
python watchers/twitter_watcher.py      # Gold tier
python watchers/facebook_watcher.py     # Gold tier

# Dashboard UI
python dashboard/server.py
```

### 5. Agent Skills
```bash
claude /process-inbox                   # Process all Needs_Action items
claude /ceo-briefing                    # Monday morning CEO briefing
claude /post-linkedin "Your post text"  # Draft + post to LinkedIn
claude /post-twitter "Tweet text"       # Post to Twitter/X
claude /post-facebook "Post text"       # Post to Facebook/Instagram
claude /send-email                      # Dispatch approved email
claude /create-plan "Task description"  # Convert task to PLAN_*.md
claude /weekly-audit                    # Revenue + subscription + Odoo audit
claude /odoo-accounting summary         # Odoo accounting summary
claude /ralph-loop "<task>" --completion-promise "DONE" --max-iterations 10
```

### 6. Schedule Automated Tasks (Windows)
```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
.\scheduling\setup_windows_scheduler.ps1
# Creates: CEO Briefing (Mon-Fri 8am) + Weekly Audit (Sun 11pm)
```

---

## Project Structure

```
AI_Employe/
├── AI_Employee_Vault/           # Obsidian vault (GUI + long-term memory)
│   ├── Dashboard.md             # Real-time status
│   ├── Company_Handbook.md      # AI rules of engagement
│   ├── Business_Goals.md        # KPIs and revenue targets
│   ├── Needs_Action/            # Items awaiting Claude
│   ├── Plans/                   # PLAN_*.md + RALPH_STATE_*.json
│   ├── Pending_Approval/        # Actions awaiting human approval
│   ├── Approved/                # Move files here to authorize
│   ├── Rejected/                # Move files here to cancel
│   ├── Done/                    # Completed task archive
│   ├── Logs/                    # JSON audit trail (90-day retention)
│   ├── Briefings/               # Monday CEO briefings
│   ├── Content_Queue/           # Social media post drafts
│   ├── Finance_Drop/            # Drop bank CSVs here for processing
│   └── Accounting/              # Financial data + Odoo sync
├── watchers/                    # Python perception scripts (× 7)
│   ├── base_watcher.py          # Abstract base class
│   ├── gmail_watcher.py         # Gmail API
│   ├── whatsapp_watcher.py      # Playwright WhatsApp Web
│   ├── linkedin_watcher.py      # LinkedIn API
│   ├── filesystem_watcher.py    # Local file drops
│   ├── finance_watcher.py       # Bank CSV + API (Gold)
│   ├── twitter_watcher.py       # Twitter mentions + keywords (Gold)
│   └── facebook_watcher.py      # Facebook/Instagram comments (Gold)
├── orchestrator/                # Master process
│   ├── orchestrator.py          # Folder watcher + MCP dispatcher
│   ├── watchdog.py              # Process health monitor
│   ├── audit_logger.py          # 90-day audit logging (Gold)
│   └── retry_handler.py         # Exponential backoff + degradation (Gold)
├── mcp_servers/                 # External action servers (× 5)
│   ├── email_mcp/               # Gmail OAuth2 (send, draft, list)
│   ├── linkedin_mcp/            # LinkedIn REST API
│   ├── twitter_mcp/             # Twitter API v2 (Gold)
│   ├── facebook_mcp/            # Facebook Graph API + Instagram (Gold)
│   └── odoo_mcp/                # Odoo JSON-RPC ERP (Gold)
├── hooks/                       # Claude Code hooks (Gold)
│   └── stop_hook.py             # Ralph Wiggum Stop Hook
├── dashboard/                   # Web Dashboard UI
│   ├── server.py                # Python HTTP server + JSON API
│   └── index.html               # Real-time web dashboard
├── skills/                      # Agent Skill descriptors (× 10)
│   ├── process-inbox.md
│   ├── ceo-briefing.md
│   ├── post-linkedin.md
│   ├── post-twitter.md          # Gold
│   ├── post-facebook.md         # Gold
│   ├── send-email.md
│   ├── create-plan.md
│   ├── weekly-audit.md
│   ├── ralph-loop.md
│   └── odoo-accounting.md       # Gold
├── .claude/
│   ├── commands/                # Claude Code slash commands (× 10)
│   └── settings.json            # Stop hook registration (Gold)
├── scheduling/
│   ├── pm2.config.js            # PM2 (all 10 processes)
│   └── setup_windows_scheduler.ps1
├── .mcp.json                    # 5 MCP server registrations
├── .env.example                 # Full credential template
└── PLAN.md                      # Development roadmap (Gold complete)
```

---

## Human-in-the-Loop (HITL) Workflow

```
1. Claude reads Needs_Action file
2. Claude creates: Pending_Approval/APPROVAL_*.md
3. Review in Obsidian or Dashboard UI (http://localhost:8765)
4. Move to /Approved  → Orchestrator dispatches via correct MCP server
   Move to /Rejected  → Action cancelled, logged
```

**Actions that ALWAYS require approval:**
- Emails to new contacts / bulk sends
- LinkedIn / Twitter / Facebook / Instagram posts
- Odoo invoice confirmation (posting to ledger)
- Payments > $50 or any new payee
- Finance alerts flagged by Finance Watcher

---

## Ralph Wiggum Stop Hook

The stop hook (`hooks/stop_hook.py`) intercepts Claude's exit signal:

```
Claude starts a ralph-loop task
→ Creates RALPH_STATE_<id>.json in /Plans
→ Works on task
→ Tries to exit
→ Stop hook checks: is task file in /Done?
   YES → Allow stop (complete)
   NO  → Block exit, increment iteration, Claude continues
→ Max iterations → creates INCOMPLETE_<task>.md alert
```

Registration: `.claude/settings.json` → `hooks.Stop`

---

## Odoo Community ERP Integration

```
Odoo (local, http://localhost:8069)
    ↕ JSON-RPC 2.0
Odoo MCP Server (mcp_servers/odoo_mcp/)
    ↕
Claude Code + /odoo-accounting skill

Tools: create_invoice, confirm_invoice (HITL),
       create_customer, list_invoices, list_products,
       get_accounting_summary (month-by-month P&L)
```

Weekly audit automatically pulls Odoo accounting summary for CEO Briefing.

---

## Audit Logging

Every action is logged to `Vault/Logs/YYYY-MM-DD.json`:

```json
{
  "timestamp": "2026-02-20T10:30:00",
  "action_type": "send_email",
  "actor": "claude",
  "target": "client@example.com",
  "parameters": {"subject": "Invoice #123"},
  "approval_status": "approved",
  "approved_by": "human",
  "result": "success"
}
```

- **90-day retention** — `audit_logger.purge_old_logs()` auto-runs weekly
- **Weekly summary** → `Vault/Logs/audit_summary.md`

---

## Security

| Measure | Implementation |
|---------|----------------|
| Credentials | `.env` file (gitignored), never in vault |
| Default mode | `DRY_RUN=true` — no real actions until you're ready |
| Payments | Always require human approval, never auto-execute |
| Odoo write ops | All invoice posting / customer creation requires approval |
| Audit trail | 90-day JSON logs in `Vault/Logs/` |
| Rate limiting | Max 10 emails/hr, max 3 payments/day |
| Sessions | WhatsApp session in `sessions/` (gitignored) |
| Finance alerts | Large transactions (>$200) → Needs_Action alert |

---

## Tier Status

| Tier | Status | Key Features |
|------|--------|-------------|
| Bronze | ✅ Complete | Vault + Watchers + Claude reads/writes |
| Silver | ✅ Complete | WhatsApp + LinkedIn + MCP + HITL + Dashboard |
| **Gold** | **✅ Complete** | **Twitter + Facebook + Instagram + Odoo ERP + Finance Watcher + Ralph Hook + Audit Logger + Error Recovery** |
| Platinum | Future | Cloud 24/7 + Cloud/Local split + A2A |

---

## Submission
**Tier:** Gold
Submit to: https://forms.gle/JR9T1SJq5rmQyGkGA
