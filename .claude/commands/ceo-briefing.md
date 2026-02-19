# CEO Briefing Skill

Generate the Monday Morning CEO Briefing by auditing the past week's activity.

## Instructions

1. Read `AI_Employee_Vault/Business_Goals.md` for targets and KPIs
2. Read `AI_Employee_Vault/Accounting/Current_Month.md` for financial data
3. Scan `AI_Employee_Vault/Done/` for tasks completed this week
4. Scan `AI_Employee_Vault/Plans/` for any delayed or incomplete plans
5. Check `AI_Employee_Vault/Logs/` for all actions taken this week

6. Generate a briefing file at `AI_Employee_Vault/Briefings/<YYYY-MM-DD>_Monday_Briefing.md` with:
   - Executive Summary (2-3 sentences)
   - Revenue section (week + MTD vs target)
   - Completed Tasks list
   - Bottlenecks table (task, expected time, actual time, delay)
   - Proactive Suggestions (subscriptions to cancel, risks, deadlines)
   - Upcoming Deadlines

7. Update `AI_Employee_Vault/Dashboard.md` with a link to the new briefing

## Output Format
Follow the CEO Briefing Template from Company_Handbook.md.
Output `<promise>BRIEFING_COMPLETE</promise>` when done.
