# AI Employee — Session Initialization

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
Use these XML tags to signal task completion:
- `<promise>INBOX_PROCESSED</promise>` — inbox fully processed
- `<promise>BRIEFING_COMPLETE</promise>` — CEO briefing generated
- `<promise>AUDIT_COMPLETE</promise>` — weekly audit done
- `<promise>TASK_COMPLETE</promise>` — generic task completion

## Available Skills
- `/process-inbox` — Process all Needs_Action items
- `/ceo-briefing` — Generate Monday CEO briefing
- `/weekly-audit` — Subscription + revenue audit
- `/ralph-loop` — Persistent task loop
- `/send-email` — Send or draft an email via Email MCP (Gmail OAuth2)
- `/post-linkedin` — Draft LinkedIn post → queue → Pending_Approval
- `/create-plan` — Create structured PLAN_*.md from any task type

## MCP Servers
Two MCP servers are registered in `.mcp.json` at the project root:

| Server | Tools | Config |
|--------|-------|--------|
| `email` | `send_email`, `draft_email`, `list_drafts` | `mcp_servers/email_mcp/` |
| `linkedin` | `create_post`, `get_feed`, `get_notifications` | `mcp_servers/linkedin_mcp/` |

Install dependencies before first use:
```bash
cd mcp_servers/email_mcp && npm install
cd mcp_servers/linkedin_mcp && npm install
```

## HITL Routing
Every action file's frontmatter `action_type:` field controls automatic dispatch:
- `send_email` / `draft_email` → Email MCP
- `post_linkedin` → LinkedIn MCP
- `reply_whatsapp` → Escalated to human (manual)
- `create_plan` → `/create-plan` skill
