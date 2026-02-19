# ceo-briefing

**Trigger:** `/ceo-briefing`
**Category:** Business Intelligence
**Tier:** Silver

## What It Does
Generates the Monday Morning CEO Briefing by auditing the past week's activity across financials, task completion, and proactive suggestions.

## When to Use
- Every Monday at 08:00 AM (scheduled via Windows Task Scheduler / PM2)
- On-demand for a business status check

## Steps Executed
1. Read `Business_Goals.md` — targets and KPIs
2. Read `Accounting/Current_Month.md` — financial data
3. Scan `Done/` — tasks completed this week
4. Scan `Plans/` — delayed or incomplete plans
5. Check `Logs/` — all actions taken
6. Generate `Briefings/<YYYY-MM-DD>_Monday_Briefing.md`
7. Update `Dashboard.md` with briefing link

## Output
- Executive Summary
- Revenue (week + MTD vs target)
- Completed Tasks
- Bottlenecks table
- Proactive Suggestions (subscriptions, risks, deadlines)

## Completion Signal
`<promise>BRIEFING_COMPLETE</promise>`
