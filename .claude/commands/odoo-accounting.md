# odoo-accounting

**Trigger:** `/odoo-accounting`
**Category:** Accounting & ERP
**Tier:** Gold

## What It Does
Interfaces with Odoo Community ERP via JSON-RPC MCP server to manage invoicing, customers, and accounting summaries. All write operations (confirm invoice, create payment) require human approval via the HITL workflow.

## When to Use
- Create a draft invoice for a client
- Retrieve monthly accounting summary for CEO Briefing
- Add a new customer to Odoo
- List outstanding invoices (unpaid receivables)
- Sync Odoo data with `Accounting/Current_Month.md`

## Steps Executed
1. Parse `$ARGUMENTS` for operation type and parameters
2. **Read operations** (safe, auto-execute):
   - `get_accounting_summary` — pulls monthly revenue, expenses, net profit
   - `list_invoices` — shows invoices filtered by state/date
   - `list_products` — available products/services catalog
3. **Write operations** (HITL — creates approval file first):
   - `create_invoice` → writes `Pending_Approval/ODOO_INVOICE_<date>.md`
   - `create_customer` → writes `Pending_Approval/ODOO_CUSTOMER_<date>.md`
   - `confirm_invoice` → ALWAYS requires approval (posts to ledger)
4. On approval: Orchestrator calls appropriate MCP tool
5. Results synced to `Accounting/Current_Month.md`
6. Log all operations to `Logs/<date>.json`

## Usage
```
/odoo-accounting summary month=2026-02
/odoo-accounting create_invoice partner_id=5 "Consulting January — $2,500"
/odoo-accounting list_invoices state=posted date_from=2026-02-01
/odoo-accounting create_customer name="Acme Corp" email="billing@acme.com"
```

## Odoo Setup
- Self-hosted: http://localhost:8069 (Community Edition)
- Set ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD in .env
- API key generated in Settings → Technical → API Keys (Odoo 19+)

## Completion Signal
`<promise>ODOO_OPERATION_COMPLETE</promise>`
