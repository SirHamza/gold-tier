# weekly-audit

**Trigger:** `/weekly-audit`
**Category:** Business Audit
**Tier:** Silver

## What It Does
Runs a comprehensive weekly business audit covering revenue tracking, task completion rate, subscription usage analysis, and risk identification.

## When to Use
- Every Sunday at 23:00 (scheduled via Windows Task Scheduler)
- Before generating the Monday CEO Briefing
- On-demand for a mid-week business health check

## Steps Executed
1. Read `Accounting/Current_Month.md` — transaction data
2. Identify subscriptions and cross-reference with usage data
3. Flag subscriptions matching audit rules in `Company_Handbook.md`
4. Check active projects in `Business_Goals.md` vs `Done/` completions
5. Calculate % of revenue target achieved
6. Identify overdue tasks (plans past expected completion)
7. Create approval requests for flagged subscriptions in `Pending_Approval/`
8. Write `Plans/Weekly_Audit_<YYYY-MM-DD>.md`

## Audit Rules (from Company_Handbook.md)
- No login in 30 days → flag for cancellation
- Cost increased >20% → flag for review
- Duplicate functionality → flag for consolidation

## Completion Signal
`<promise>AUDIT_COMPLETE</promise>`
