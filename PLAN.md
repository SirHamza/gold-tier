# Personal AI Employee — Project Plan

**Tier Target:** Bronze → Silver → Gold (incremental)

---

## Phase 1: Bronze Tier (Foundation) ✅ COMPLETE

### Completed
- [x] Project folder structure created
- [x] Obsidian vault initialized with all required folders
- [x] Dashboard.md, Company_Handbook.md, Business_Goals.md created
- [x] Base watcher template (base_watcher.py)
- [x] Gmail Watcher script
- [x] Filesystem Watcher script
- [x] Orchestrator.py (master process)
- [x] Watchdog.py (process health monitor)
- [x] Claude Code Agent Skills (7 skills)
- [x] .env.example with all credential placeholders
- [x] requirements.txt

---

## Phase 2: Silver Tier (Functional Assistant) ✅ COMPLETE

### Completed
- [x] WhatsApp Watcher (Playwright-based) — `watchers/whatsapp_watcher.py`
- [x] LinkedIn Watcher — `watchers/linkedin_watcher.py`
- [x] LinkedIn posting MCP server — `mcp_servers/linkedin_mcp/`
- [x] Email MCP server — `mcp_servers/email_mcp/`
- [x] Cron job / Task Scheduler setup — `scheduling/setup_windows_scheduler.ps1`
- [x] PM2 process management — `scheduling/pm2.config.js`
- [x] Human-in-the-loop approval workflow (orchestrator watches /Approved)
- [x] `/ceo-briefing` skill — Monday morning CEO briefing
- [x] `/process-inbox` skill — Process Needs_Action items
- [x] `/post-linkedin` skill — Draft + queue LinkedIn post
- [x] `/send-email` skill — Dispatch email via Email MCP
- [x] `/create-plan` skill — Convert any task to structured PLAN_*.md
- [x] `/weekly-audit` skill — Revenue + subscription audit
- [x] `/ralph-loop` skill — Persistent task completion loop
- [x] Dashboard Web UI — `dashboard/server.py` + `dashboard/index.html`
- [x] All AI functionality implemented as Agent Skills

---

## Phase 3: Gold Tier (Autonomous Employee) ✅ COMPLETE

### Completed
- [x] Finance Watcher with bank CSV + API integration — `watchers/finance_watcher.py`
- [x] Twitter (X) MCP server — `mcp_servers/twitter_mcp/`
- [x] Twitter Watcher — `watchers/twitter_watcher.py`
- [x] Facebook/Instagram MCP server — `mcp_servers/facebook_mcp/`
- [x] Facebook/Instagram Watcher — `watchers/facebook_watcher.py`
- [x] Odoo Community MCP server (JSON-RPC) — `mcp_servers/odoo_mcp/`
- [x] Ralph Wiggum Stop Hook — `hooks/stop_hook.py` + `.claude/settings.json`
- [x] Comprehensive audit logging (90-day retention + summary) — `orchestrator/audit_logger.py`
- [x] Error recovery & graceful degradation + retry handler — `orchestrator/retry_handler.py`
- [x] 5 MCP servers total: email, linkedin, twitter, facebook, odoo
- [x] 7 Watchers: gmail, whatsapp, linkedin, filesystem, finance, twitter, facebook
- [x] 10 Agent Skills: all Silver + post-twitter, post-facebook, odoo-accounting
- [x] Full orchestrator MCP routing for all action types
- [x] PM2 config updated with Gold tier watchers
- [x] `.env.example` updated with all Gold tier credentials

---

## Architecture Overview

```
External Sources (Gmail, WhatsApp, LinkedIn, Bank)
    ↓
Perception Layer (Python Watchers × 4)
    ↓
Obsidian Vault (Needs_Action/)
    ↓
Reasoning Layer (Claude Code + 7 Agent Skills)
    ↓ ↓
Human-in-Loop    Action Layer (MCP Servers)
(Approval files)     ↓
                External Actions (Send email, Post LinkedIn)
                     ↓
                Logs + Done/ + Dashboard update
                     ↓
                Web Dashboard UI (real-time)
```

---

## Security Checklist
- [x] .env added to .gitignore
- [x] credentials/ folder added to .gitignore
- [x] sessions/ folder added to .gitignore
- [x] DRY_RUN=true by default
- [x] All payments require human approval (no auto-approve)
- [x] Audit logs retained 90 days minimum
- [x] Rate limiting implemented (max 10 emails/hr, max 3 payments/day)

---

## Submission Requirements
- [ ] GitHub repository (public or private with judge access)
- [x] README.md with setup instructions and Gold tier architecture
- [ ] Demo video (5-10 minutes)
- [ ] Security disclosure document
- [x] Tier declaration: **GOLD**
- [ ] Submit: https://forms.gle/JR9T1SJq5rmQyGkGA
