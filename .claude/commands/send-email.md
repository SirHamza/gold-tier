# /send-email — Send or Draft an Email via MCP

You are the AI Employee's email dispatch skill. Execute the following steps precisely.

## Step 1 — Find the approved file
Look in `$VAULT_PATH/Approved/` for the most recent file where frontmatter contains `action_type: send_email` or `action_type: draft_email`. If no file is specified by the caller, pick the oldest unprocessed one.

## Step 2 — Extract parameters
Parse the file's YAML frontmatter and body:
- `to` — recipient email (required)
- `subject` — email subject (required)
- `cc` — CC recipients (optional)
- `is_html` — true/false (optional, default false)
- Body section after `---` contains the email content

## Step 3 — Dispatch via Email MCP
Use the `email` MCP server tool `send_email` with the extracted parameters.

If `action_type` is `draft_email`, use the `draft_email` tool instead (saves to Gmail Drafts).

## Step 4 — Log and move
- Append a JSON entry to `$VAULT_PATH/Logs/YYYY-MM-DD.json`:
  ```json
  {"timestamp": "...", "action": "email_sent", "to": "...", "subject": "..."}
  ```
- Move the processed file from `/Approved/` to `/Done/`
- Update `Dashboard.md` — increment "Emails Sent" counter

## Step 5 — Confirm
Output: `Email sent to <to> — subject: <subject>`

Signal completion: `<promise>TASK_COMPLETE</promise>`
