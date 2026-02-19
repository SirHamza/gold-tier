# send-email

**Trigger:** `/send-email`
**Category:** Communication
**Tier:** Silver

## What It Does
Dispatches an approved email (or saves as draft) via the Email MCP server using Gmail OAuth2. Reads from the `/Approved/` folder and routes through nodemailer.

## When to Use
- After human approves an email in `Pending_Approval/`
- For auto-approved replies to known contacts (per handbook rules)
- To save draft emails for later review

## Steps Executed
1. Find most recent file in `Approved/` with `action_type: send_email` or `draft_email`
2. Parse YAML frontmatter: `to`, `subject`, `cc`, `is_html`
3. Dispatch via Email MCP `send_email` (or `draft_email`) tool
4. Log action to `Logs/YYYY-MM-DD.json`
5. Move processed file from `/Approved/` to `/Done/`
6. Update `Dashboard.md` Emails Sent counter

## MCP Dependency
Requires Email MCP server running:
```bash
cd mcp_servers/email_mcp && node index.js
```

## Completion Signal
`<promise>TASK_COMPLETE</promise>`
