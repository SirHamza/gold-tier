# AI Employee — Session Initialization (Gold Tier)

## IMPORTANT: Read These Files First
At the start of **every session**, before taking any action:
1. Read `Company_Handbook.md` — your rules of engagement
2. Read `Dashboard.md` — current system state
3. Read `Business_Goals.md` — targets and KPIs

## Claim-by-Move Rule
When picking up a task from `/Needs_Action`:
- Move the file to `/In_Progress/local/<filename>` FIRST to claim it
- Other agents must skip files already in `/In_Progress/`

## Single-Writer Rule
- Only the Local agent writes to `Dashboard.md`
- Cloud agent writes to `/Updates/` or `/Signals/`; Local merges into Dashboard

## Completion Signals
Use these XML tags to signal task completion (Ralph Wiggum loop detects these):
- `<promise>INBOX_PROCESSED</promise>` — inbox fully processed
- `<promise>BRIEFING_COMPLETE</promise>` — CEO briefing generated
- `<promise>AUDIT_COMPLETE</promise>` — weekly audit done
- `<promise>TASK_COMPLETE</promise>` — generic task completion
- `<promise>TWITTER_POST_PUBLISHED</promise>` — tweet posted
- `<promise>FACEBOOK_POST_PUBLISHED</promise>` — Facebook/Instagram posted
- `<promise>ODOO_OPERATION_COMPLETE</promise>` — Odoo action completed

## Available Skills (10 total)

### Core (Silver)
- `/process-inbox` — Process all Needs_Action items
- `/ceo-briefing` — Generate Monday CEO briefing (now includes Odoo data)
- `/weekly-audit` — Subscription + revenue + Odoo accounting audit
- `/ralph-loop` — Persistent task loop (backed by Stop Hook in Gold tier)
- `/send-email` — Send or draft an email via Email MCP (Gmail OAuth2)
- `/post-linkedin` — Draft LinkedIn post → queue → Pending_Approval
- `/create-plan` — Create structured PLAN_*.md from any task type

### Gold Tier
- `/post-twitter` — Draft and post tweet via Twitter API v2
- `/post-facebook` — Post to Facebook Page and/or Instagram Business
- `/odoo-accounting` — Odoo ERP: invoices, customers, accounting summary

## MCP Servers (5 total)

| Server | Tools | Notes |
|--------|-------|-------|
| `email` | `send_email`, `draft_email`, `list_drafts` | Gmail OAuth2 |
| `linkedin` | `create_post`, `get_feed`, `get_notifications` | LinkedIn REST API |
| `twitter` | `create_tweet`, `get_user_tweets`, `get_mentions`, `get_timeline` | Twitter API v2 |
| `facebook` | `create_facebook_post`, `get_facebook_posts`, `get_page_insights`, `create_instagram_post`, `get_instagram_posts` | Facebook Graph API v21.0 |
| `odoo` | `odoo_create_invoice`, `odoo_confirm_invoice`, `odoo_create_customer`, `odoo_list_invoices`, `odoo_list_products`, `odoo_get_accounting_summary` | Odoo JSON-RPC (Community) |

Install dependencies before first use:
```bash
cd mcp_servers/email_mcp && npm install
cd mcp_servers/linkedin_mcp && npm install
cd mcp_servers/twitter_mcp && npm install
cd mcp_servers/facebook_mcp && npm install
cd mcp_servers/odoo_mcp && npm install
```

## HITL Routing
Every approved action file's `action_type:` field controls dispatch:
- `send_email` / `draft_email` → Email MCP
- `post_linkedin` → LinkedIn MCP
- `post_twitter` → Twitter MCP
- `post_facebook` → Facebook MCP
- `post_instagram` → Facebook MCP (Instagram tools)
- `odoo_create_invoice` / `odoo_confirm_invoice` / `odoo_create_customer` → Odoo MCP
- `reply_whatsapp` → Escalated to human (manual)
- `create_plan` → `/create-plan` skill
- `finance_alert` → `/weekly-audit` skill for analysis

## Security Rules
- **NEVER** auto-approve payments — always create Pending_Approval file
- **NEVER** confirm Odoo invoices without human approval
- **DRY_RUN=true** by default — set to false only when ready for live actions
- Finance alerts (>$200 transactions) always go to Needs_Action, never auto-processed
- All actions logged to `Logs/YYYY-MM-DD.json` (90-day retention)
