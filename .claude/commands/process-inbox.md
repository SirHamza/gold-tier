# Process Inbox Skill

Scan the `/Needs_Action` folder in the AI Employee Vault and process all pending items.

## Instructions

1. List all `.md` files in `AI_Employee_Vault/Needs_Action/`
2. For each file:
   - Read the file and understand the type (email, whatsapp, file_drop, system_alert)
   - Determine the appropriate action based on `Company_Handbook.md` rules
   - Create a `Plan_<filename>.md` in `AI_Employee_Vault/Plans/`
   - If the action requires human approval (per handbook thresholds), create an approval request in `AI_Employee_Vault/Pending_Approval/`
   - If the action can be auto-approved, execute it and log to `AI_Employee_Vault/Logs/`
3. Update `AI_Employee_Vault/Dashboard.md` with current counts
4. Move fully processed items to `AI_Employee_Vault/Done/`

## Completion Signal
Output `<promise>INBOX_PROCESSED</promise>` when all items are handled.
