# create-plan

**Trigger:** `/create-plan`
**Category:** Planning & Reasoning
**Tier:** Silver

## What It Does
Converts any input (email, WhatsApp message, idea, request) into a structured, actionable `PLAN_*.md` file in the vault. Implements the Claim-by-Move rule to prevent duplicate processing.

## When to Use
- When Claude reads a new item from `/Needs_Action`
- To break down a complex task into executable steps
- Before dispatching any external action via MCP

## Steps Executed
1. Claim the task — move source file to `/In_Progress/local/`
2. Classify: `client_work` / `internal_ops` / `content` / `finance` / `communication` / `research` / `technical`
3. Write `Plans/PLAN_<YYYYMMDD>_<slug>.md` with objective, steps, resources, risks
4. If external action needed → create `Pending_Approval/APPROVAL_<type>_<timestamp>.md`
5. Update `Dashboard.md` Active Plans section
6. Move source file to `Done/`

## Output Format
Structured PLAN_*.md with YAML frontmatter (category, priority, effort estimate), objective, steps checklist, resources, definition of done.

## Completion Signal
`<promise>TASK_COMPLETE</promise>`
