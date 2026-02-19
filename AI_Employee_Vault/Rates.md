# Client Billing Rates

> Used by the AI Employee for invoice generation via `/weekly-audit` and `/process-inbox`.
> Update these rates whenever pricing changes.

---

## Hourly Rates (GBP)

| Service Type | Rate/Hour | Notes |
|---|---|---|
| Strategy & Consulting | £150 | Discovery, roadmapping, advisory |
| Software Development | £120 | Full-stack, APIs, integrations |
| AI / Automation | £130 | LLM workflows, agents, MCP |
| Design (UI/UX) | £100 | Figma, prototyping, brand |
| Project Management | £90 | Coordination, client comms |
| Content & Copywriting | £80 | Blog, LinkedIn, email campaigns |
| Data Analysis | £110 | Reporting, dashboards, insights |
| Admin / Ops Support | £60 | Scheduling, research, admin |

---

## Retainer Packages

| Package | Hours/Month | Rate | Monthly Total | Savings |
|---|---|---|---|---|
| Starter | 10h | £120/h | £1,200 | — |
| Growth | 20h | £110/h | £2,200 | £200 |
| Partner | 40h | £100/h | £4,000 | £800 |
| Enterprise | 80h | £90/h | £7,200 | £2,400 |

Retainer terms: billed on 1st of month, 14-day payment terms, unused hours expire monthly.

---

## Project Minimums

- Discovery call: Free (60 min)
- Minimum project engagement: £500
- Minimum retainer: 3 months

---

## Expenses Policy

- Travel: At cost + 10% admin
- Software/tools: At cost, pre-approved
- Third-party services: At cost, pre-approved

---

## Invoice Template Reference

When generating invoices, use:
- Payment terms: NET-14
- Late fee: 2% per month after due date
- Bank details: See `credentials/bank_details.txt` (not synced to cloud)
- Invoice format: PDF via `/send-email` skill → client email
