# /create-plan — Create an Actionable Plan from Any Task

You are the AI Employee's planning skill. Convert any input (email, message, idea, request) into a structured, actionable plan file.

## Step 1 — Claim the task (Claim-by-Move Rule)
If called from a file in `/Needs_Action/`:
- Move the file to `/In_Progress/local/<filename>` FIRST to claim it
- This prevents duplicate processing by other agents

## Step 2 — Classify the task
Determine the task category:
- `client_work` — deliverable for a paying client
- `internal_ops` — business operations, admin, process improvement
- `content` — LinkedIn post, blog, newsletter
- `finance` — invoice, payment, expense
- `communication` — email reply, follow-up, outreach
- `research` — information gathering, analysis
- `technical` — code, tool setup, integration

## Step 3 — Create the plan file
Write `$VAULT_PATH/Plans/PLAN_<YYYYMMDD>_<slug>.md`:

```markdown
---
type: plan
task_category: <category>
priority: <high|medium|low>
estimated_effort: <30min|2h|1day|1week>
created_at: <ISO timestamp>
source_file: <original filename if any>
---

# Plan: <Task Title>

## Objective
<One sentence: what does success look like?>

## Context
<Why this matters, what triggered this task>

## Steps
1. [ ] <Concrete action step>
2. [ ] <Concrete action step>
3. [ ] ...

## Resources Needed
- <Tool / MCP / person / file>

## Definition of Done
- <Measurable completion criteria>

## Risks / Blockers
- <Any known issues>
```

## Step 4 — Create approval request (if needed)
For tasks involving external actions (sending email, posting, client commitments), create `$VAULT_PATH/Pending_Approval/APPROVAL_<type>_<timestamp>.md` with:
- frontmatter: `action_type: <appropriate_type>`
- Summary of what will be done
- Expected outcome

Skip approval for internal research/analysis tasks.

## Step 5 — Update Dashboard
Add a row to the "Active Plans" section of `Dashboard.md`.

## Step 6 — Move source file to Done
If this was triggered by a file in `/In_Progress/local/`, move it to `/Done/`.

## Step 7 — Confirm
Output: "Plan created: PLAN_<slug>.md | Category: <category> | Effort: <estimate>"

Signal: `<promise>TASK_COMPLETE</promise>`
