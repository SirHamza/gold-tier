# post-linkedin

**Trigger:** `/post-linkedin`
**Category:** Social Media / Lead Generation
**Tier:** Silver

## What It Does
Drafts a high-quality LinkedIn post aligned with business goals, saves it to `Content_Queue/`, and routes it through the HITL approval workflow before publishing via LinkedIn MCP.

## When to Use
- To generate inbound leads via thought leadership content
- When a business milestone or insight should be shared
- As part of a content calendar automation

## Steps Executed
1. Read `Business_Goals.md`, `Dashboard.md`, `Company_Handbook.md`
2. Draft a 150–400 word post with strong hook + 3-5 hashtags
3. Save to `Content_Queue/POST_<YYYYMMDD>_<slug>.md`
4. Create `Pending_Approval/APPROVAL_LINKEDIN_<timestamp>.md`
5. Await human approval (move file to `/Approved/`)
6. Orchestrator dispatches to LinkedIn MCP → `create_post` tool

## HITL Gate
Post is NEVER published without human review. Move approval file to `/Approved/` to publish.

## Completion Signal
`<promise>TASK_COMPLETE</promise>`
