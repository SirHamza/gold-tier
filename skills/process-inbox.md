# process-inbox

**Trigger:** `/process-inbox`
**Category:** Inbox Management
**Tier:** Bronze+

## What It Does
Scans the `/Needs_Action` folder in the AI Employee Vault and processes all pending items — emails, WhatsApp messages, file drops, and system alerts.

## When to Use
- When watchers have deposited new files in `/Needs_Action`
- At the start of a work session
- As part of the Ralph Wiggum loop for continuous processing

## Steps Executed
1. List all `.md` files in `AI_Employee_Vault/Needs_Action/`
2. For each file: read, classify (email/whatsapp/file_drop), apply handbook rules
3. Create `Plan_<filename>.md` in `AI_Employee_Vault/Plans/`
4. Route to `Pending_Approval/` (HITL) or auto-execute + log
5. Update `Dashboard.md` task counts
6. Move fully processed items to `Done/`

## Completion Signal
`<promise>INBOX_PROCESSED</promise>`

## Dependencies
- `Company_Handbook.md` — action rules
- Email MCP (`send_email` tool) — for auto-approved replies
- LinkedIn MCP (`create_post` tool) — for approved posts
