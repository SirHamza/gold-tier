# Personal AI Employee — Silver Tier

> *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

**Tier: Silver** | Built with Claude Code + Obsidian + Python + Node.js MCP

A Digital FTE (Full-Time Equivalent) AI agent that autonomously manages email, WhatsApp, LinkedIn, and business tasks — 24/7, with human approval for all sensitive actions.

---

## Architecture

```
Gmail / WhatsApp / LinkedIn / Files
          ↓
Python Watchers × 4 (Perception Layer)
          ↓
Obsidian Vault (Memory + GUI)
          ↓
Claude Code + 7 Agent Skills (Reasoning)
          ↓ ↓
Human Approval    MCP Servers (Actions)
(HITL Workflow)   Email MCP + LinkedIn MCP
          ↓
Web Dashboard UI (http://localhost:8765)
```

---

## Quick Start

### 1. Prerequisites
```
Python 3.13+          pip install -r requirements.txt
Node.js v24+ LTS      cd mcp_servers/email_mcp && npm install
                      cd mcp_servers/linkedin_mcp && npm install
Claude Code           npm install -g @anthropic/claude-code
PM2 (optional)        npm install -g pm2
```

### 2. Configure Credentials
```bash
cp .env.example .env
# Fill in: GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN
#          LINKEDIN_ACCESS_TOKEN, LINKEDIN_PERSON_URN
#          VAULT_PATH, ANTHROPIC_API_KEY
```

### 3. Run Everything with PM2
```bash
pm2 start scheduling/pm2.config.js
pm2 save
# Open dashboard: http://localhost:8765
```

### 4. Or Run Manually
```bash
# Terminal 1 — Orchestrator
python orchestrator/orchestrator.py

# Terminal 2 — Gmail Watcher
python watchers/gmail_watcher.py

# Terminal 3 — WhatsApp Watcher (opens browser for QR first time)
python watchers/whatsapp_watcher.py

# Terminal 4 — Dashboard UI
python dashboard/server.py
```

### 5. Claude Code Agent Skills
```bash
claude /process-inbox     # Process all Needs_Action items
claude /ceo-briefing      # Generate Monday CEO briefing
claude /post-linkedin     # Draft + queue a LinkedIn post
claude /send-email        # Dispatch an approved email
claude /create-plan       # Convert any task to a plan
claude /weekly-audit      # Revenue + subscription audit
claude /ralph-loop "<task>" --completion-promise "DONE" --max-iterations 10
```

### 6. Schedule Automated Tasks (Windows)
```powershell
# Run as Administrator:
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
.\scheduling\setup_windows_scheduler.ps1
# Creates: CEO Briefing (Mon-Fri 8am) + Weekly Audit (Sun 11pm)
```

---

## Project Structure

```
AI_Employe/
├── AI_Employee_Vault/           # Obsidian vault (GUI + long-term memory)
│   ├── Dashboard.md             # Real-time status (Obsidian view)
│   ├── Company_Handbook.md      # AI rules of engagement
│   ├── Business_Goals.md        # KPIs and revenue targets
│   ├── Needs_Action/            # Items from watchers awaiting Claude
│   ├── Plans/                   # PLAN_*.md files (Claude reasoning)
│   ├── Pending_Approval/        # Actions awaiting your approval
│   ├── Approved/                # Move files here to authorize
│   ├── Rejected/                # Move files here to cancel
│   ├── Done/                    # Completed task archive
│   ├── Logs/                    # JSON audit trail
│   ├── Briefings/               # Monday CEO briefings
│   ├── Content_Queue/           # LinkedIn post drafts
│   └── Accounting/              # Financial data
├── watchers/                    # Python perception scripts
│   ├── base_watcher.py          # Abstract base class
│   ├── gmail_watcher.py         # Gmail API → Needs_Action
│   ├── whatsapp_watcher.py      # Playwright WhatsApp Web → Needs_Action
│   ├── linkedin_watcher.py      # LinkedIn API + post-mode
│   └── filesystem_watcher.py   # Local file drops → Needs_Action
├── orchestrator/                # Master process
│   ├── orchestrator.py          # Folder watcher + MCP dispatcher
│   └── watchdog.py              # Process health monitor
├── mcp_servers/                 # External action servers
│   ├── email_mcp/               # Gmail OAuth2 (send, draft, list)
│   └── linkedin_mcp/            # LinkedIn REST API (post, feed, notifs)
├── dashboard/                   # Web Dashboard UI ← NEW
│   ├── server.py                # Python HTTP server + JSON API
│   └── index.html               # Real-time web dashboard
├── skills/                      # Agent Skill descriptors
│   ├── process-inbox.md
│   ├── ceo-briefing.md
│   ├── post-linkedin.md
│   ├── send-email.md
│   ├── create-plan.md
│   ├── weekly-audit.md
│   └── ralph-loop.md
├── .claude/commands/            # Claude Code slash commands
│   ├── process-inbox.md
│   ├── ceo-briefing.md
│   ├── post-linkedin.md
│   ├── send-email.md
│   ├── create-plan.md
│   ├── weekly-audit.md
│   └── ralph-loop.md
├── scheduling/
│   ├── pm2.config.js            # PM2 process management (all 6 processes)
│   └── setup_windows_scheduler.ps1  # Windows Task Scheduler
├── credentials/                 # Gmail credentials (gitignored)
├── sessions/                    # WhatsApp session data (gitignored)
├── .mcp.json                    # MCP server registration
├── .env                         # Credentials (gitignored)
├── .env.example                 # Template
├── requirements.txt
└── PLAN.md                      # Development roadmap
```

---

## Silver Tier Checklist

| Requirement | Status |
|-------------|--------|
| Two or more Watcher scripts | ✅ Gmail + WhatsApp + LinkedIn + Filesystem |
| Automatically Post on LinkedIn | ✅ `/post-linkedin` skill + LinkedIn MCP |
| Claude reasoning loop → Plan.md | ✅ `/create-plan` skill + orchestrator |
| One working MCP server | ✅ Email MCP + LinkedIn MCP |
| Human-in-the-loop approval | ✅ Pending_Approval → Approved → Dispatch |
| Basic scheduling | ✅ PM2 + Windows Task Scheduler |
| All AI as Agent Skills | ✅ 7 skills in `.claude/commands/` |
| Dashboard UI | ✅ `dashboard/server.py` + `dashboard/index.html` |

---

## Human-in-the-Loop (HITL) Workflow

```
1. Claude reads Needs_Action file
2. Claude creates: Pending_Approval/APPROVAL_*.md
3. You review the approval file in Obsidian or Dashboard UI
4. Move to /Approved  → Orchestrator dispatches action via MCP
   Move to /Rejected  → Action cancelled, logged
```

Actions that ALWAYS require approval:
- Sending emails to new contacts
- LinkedIn posts
- Any payment > $50

---

## Security

| Measure | Implementation |
|---------|----------------|
| Credentials | `.env` file, never committed |
| Default mode | `DRY_RUN=true` — no real actions until ready |
| Payments | Always require human approval |
| Audit trail | JSON logs in `Vault/Logs/YYYY-MM-DD.json` |
| Rate limiting | Max 10 emails/hr, max 3 payments/day |
| Sessions | WhatsApp session in `sessions/` (gitignored) |

---

## Tier Status

| Tier | Status | Key Feature |
|------|--------|-------------|
| Bronze | ✅ Complete | Vault + Watchers + Claude reads/writes |
| **Silver** | **✅ Complete** | **WhatsApp + LinkedIn + MCP + HITL + Dashboard** |
| Gold | Planned | Odoo ERP + Finance Watcher + Ralph Wiggum hook |
| Platinum | Future | Cloud 24/7 + Cloud/Local split |

---

## Submission
**Tier:** Silver
Submit to: https://forms.gle/JR9T1SJq5rmQyGkGA
