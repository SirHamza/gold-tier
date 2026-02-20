/**
 * odoo_mcp/index.js — Odoo Community ERP MCP Server
 *
 * Tools exposed:
 *   odoo_create_invoice       — Create a draft customer invoice
 *   odoo_list_invoices        — List invoices (with optional filter)
 *   odoo_create_customer      — Create a new res.partner (customer)
 *   odoo_get_accounting_summary — Get monthly revenue, receivables, expenses summary
 *   odoo_list_products        — List available products/services
 *   odoo_confirm_invoice      — Confirm (post) a draft invoice (REQUIRES APPROVAL)
 *
 * Auth:
 *   ODOO_URL      — e.g. http://localhost:8069
 *   ODOO_DB       — Database name
 *   ODOO_USERNAME — Login (usually email)
 *   ODOO_PASSWORD — API key (from Settings → Technical → API Keys in Odoo 19+)
 *
 * Protocol: JSON-RPC 2.0 over HTTPS (Odoo External API)
 */

import "dotenv/config";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const ODOO_URL = process.env.ODOO_URL || "http://localhost:8069";
const ODOO_DB = process.env.ODOO_DB || "odoo";
const ODOO_USERNAME = process.env.ODOO_USERNAME;
const ODOO_PASSWORD = process.env.ODOO_PASSWORD;
const DRY_RUN = process.env.DRY_RUN?.toLowerCase() === "true";

let cachedUid = null;

// ---------------------------------------------------------------------------
// JSON-RPC helpers
// ---------------------------------------------------------------------------

async function jsonRpc(endpoint, method, params) {
  const url = `${ODOO_URL}${endpoint}`;
  const body = JSON.stringify({
    jsonrpc: "2.0",
    method: "call",
    id: Date.now(),
    params,
  });

  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
  });

  const data = await res.json();

  if (data.error) {
    throw new Error(`Odoo RPC error: ${JSON.stringify(data.error)}`);
  }

  return data.result;
}

async function authenticate() {
  if (cachedUid) return cachedUid;
  const uid = await jsonRpc("/web/dataset/call_kw", "call", {
    service: "common",
    method: "authenticate",
    args: [ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, {}],
  });
  if (!uid) throw new Error("Odoo authentication failed. Check ODOO_USERNAME and ODOO_PASSWORD.");
  cachedUid = uid;
  return uid;
}

// Shortcut for model method calls
async function callModel(model, method, args = [], kwargs = {}) {
  const uid = await authenticate();
  return jsonRpc("/web/dataset/call_kw", "call", {
    service: "object",
    method: "execute_kw",
    args: [ODOO_DB, uid, ODOO_PASSWORD, model, method, args, kwargs],
  });
}

// ---------------------------------------------------------------------------
// MCP Server
// ---------------------------------------------------------------------------

const server = new McpServer({
  name: "odoo",
  version: "1.0.0",
});

// ---- odoo_create_customer --------------------------------------------------

server.tool(
  "odoo_create_customer",
  {
    name: z.string().describe("Customer full name or company name"),
    email: z.string().email().optional().describe("Customer email"),
    phone: z.string().optional().describe("Customer phone number"),
    is_company: z.boolean().optional().default(false).describe("True if this is a company"),
  },
  async ({ name, email, phone, is_company }) => {
    if (DRY_RUN) {
      return {
        content: [{ type: "text", text: JSON.stringify({ dry_run: true, message: `Would create customer: ${name}` }) }],
      };
    }

    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      const vals = { name, customer_rank: 1, is_company };
      if (email) vals.email = email;
      if (phone) vals.phone = phone;

      const partnerId = await callModel("res.partner", "create", [vals]);

      return {
        content: [{ type: "text", text: JSON.stringify({ success: true, partner_id: partnerId, name }) }],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_create_customer error: ${err.message}` }] };
    }
  }
);

// ---- odoo_list_products ----------------------------------------------------

server.tool(
  "odoo_list_products",
  {
    limit: z.number().min(1).max(100).optional().default(20).describe("Max products to return"),
    name_filter: z.string().optional().describe("Filter products by name (partial match)"),
  },
  async ({ limit, name_filter }) => {
    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      const domain = [["sale_ok", "=", true]];
      if (name_filter) domain.push(["name", "ilike", name_filter]);

      const products = await callModel("product.product", "search_read", [domain], {
        fields: ["id", "name", "list_price", "uom_id"],
        limit,
      });

      return {
        content: [{ type: "text", text: JSON.stringify({ count: products.length, products }) }],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_list_products error: ${err.message}` }] };
    }
  }
);

// ---- odoo_create_invoice ---------------------------------------------------

server.tool(
  "odoo_create_invoice",
  {
    partner_id: z.number().describe("Odoo partner (customer) ID"),
    lines: z
      .array(
        z.object({
          name: z.string().describe("Line item description"),
          quantity: z.number().default(1),
          price_unit: z.number().describe("Unit price"),
          product_id: z.number().optional().describe("Odoo product ID (optional)"),
        })
      )
      .min(1)
      .describe("Invoice line items"),
    currency_code: z.string().optional().default("USD").describe("Currency code (e.g. USD, EUR)"),
    notes: z.string().optional().describe("Internal notes on the invoice"),
  },
  async ({ partner_id, lines, currency_code, notes }) => {
    if (DRY_RUN) {
      const total = lines.reduce((s, l) => s + l.quantity * l.price_unit, 0);
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({
              dry_run: true,
              message: `Would create invoice for partner ${partner_id}, total: ${total} ${currency_code}`,
            }),
          },
        ],
      };
    }

    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      const invoiceLines = lines.map((l) => {
        const lineVals = {
          name: l.name,
          quantity: l.quantity,
          price_unit: l.price_unit,
        };
        if (l.product_id) lineVals.product_id = l.product_id;
        return [0, 0, lineVals];
      });

      const invoiceVals = {
        partner_id,
        move_type: "out_invoice",
        invoice_line_ids: invoiceLines,
      };
      if (notes) invoiceVals.narration = notes;

      const invoiceId = await callModel("account.move", "create", [invoiceVals]);

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({
              success: true,
              invoice_id: invoiceId,
              status: "draft",
              note: "Invoice created as DRAFT. Use odoo_confirm_invoice (requires approval) to post.",
            }),
          },
        ],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_create_invoice error: ${err.message}` }] };
    }
  }
);

// ---- odoo_confirm_invoice --------------------------------------------------

server.tool(
  "odoo_confirm_invoice",
  {
    invoice_id: z.number().describe("Odoo account.move ID to confirm/post"),
  },
  async ({ invoice_id }) => {
    if (DRY_RUN) {
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ dry_run: true, message: `Would confirm invoice ID ${invoice_id}` }),
          },
        ],
      };
    }

    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      await callModel("account.move", "action_post", [[invoice_id]]);

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ success: true, invoice_id, status: "posted" }),
          },
        ],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_confirm_invoice error: ${err.message}` }] };
    }
  }
);

// ---- odoo_list_invoices ----------------------------------------------------

server.tool(
  "odoo_list_invoices",
  {
    state: z
      .enum(["draft", "posted", "cancel", "all"])
      .optional()
      .default("all")
      .describe("Invoice state filter"),
    limit: z.number().min(1).max(100).optional().default(20).describe("Max invoices to return"),
    date_from: z.string().optional().describe("Start date filter (YYYY-MM-DD)"),
    date_to: z.string().optional().describe("End date filter (YYYY-MM-DD)"),
  },
  async ({ state, limit, date_from, date_to }) => {
    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      const domain = [["move_type", "=", "out_invoice"]];
      if (state !== "all") domain.push(["state", "=", state]);
      if (date_from) domain.push(["invoice_date", ">=", date_from]);
      if (date_to) domain.push(["invoice_date", "<=", date_to]);

      const invoices = await callModel("account.move", "search_read", [domain], {
        fields: ["id", "name", "partner_id", "amount_total", "state", "invoice_date", "payment_state"],
        limit,
        order: "invoice_date desc",
      });

      return {
        content: [{ type: "text", text: JSON.stringify({ count: invoices.length, invoices }) }],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_list_invoices error: ${err.message}` }] };
    }
  }
);

// ---- odoo_get_accounting_summary -------------------------------------------

server.tool(
  "odoo_get_accounting_summary",
  {
    month: z.string().optional().describe("Month in YYYY-MM format (defaults to current month)"),
  },
  async ({ month }) => {
    if (!ODOO_USERNAME || !ODOO_PASSWORD) {
      return { isError: true, content: [{ type: "text", text: "ODOO_USERNAME and ODOO_PASSWORD are required." }] };
    }

    try {
      const now = new Date();
      const targetMonth = month || `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
      const [year, mon] = targetMonth.split("-");
      const dateFrom = `${year}-${mon}-01`;
      const lastDay = new Date(parseInt(year), parseInt(mon), 0).getDate();
      const dateTo = `${year}-${mon}-${String(lastDay).padStart(2, "0")}`;

      // Total invoiced (posted)
      const postedInvoices = await callModel("account.move", "search_read", [
        [
          ["move_type", "=", "out_invoice"],
          ["state", "=", "posted"],
          ["invoice_date", ">=", dateFrom],
          ["invoice_date", "<=", dateTo],
        ],
      ], {
        fields: ["amount_total", "payment_state"],
      });

      const totalInvoiced = postedInvoices.reduce((s, i) => s + i.amount_total, 0);
      const totalPaid = postedInvoices
        .filter((i) => i.payment_state === "paid")
        .reduce((s, i) => s + i.amount_total, 0);
      const totalOutstanding = totalInvoiced - totalPaid;

      // Draft invoices
      const draftInvoices = await callModel("account.move", "search_read", [
        [
          ["move_type", "=", "out_invoice"],
          ["state", "=", "draft"],
          ["invoice_date", ">=", dateFrom],
          ["invoice_date", "<=", dateTo],
        ],
      ], { fields: ["amount_total"] });
      const totalDraft = draftInvoices.reduce((s, i) => s + i.amount_total, 0);

      // Vendor bills (expenses)
      const bills = await callModel("account.move", "search_read", [
        [
          ["move_type", "=", "in_invoice"],
          ["state", "=", "posted"],
          ["invoice_date", ">=", dateFrom],
          ["invoice_date", "<=", dateTo],
        ],
      ], { fields: ["amount_total"] });
      const totalExpenses = bills.reduce((s, b) => s + b.amount_total, 0);

      const summary = {
        period: targetMonth,
        date_from: dateFrom,
        date_to: dateTo,
        revenue: {
          invoiced: Math.round(totalInvoiced * 100) / 100,
          paid: Math.round(totalPaid * 100) / 100,
          outstanding: Math.round(totalOutstanding * 100) / 100,
          draft: Math.round(totalDraft * 100) / 100,
          invoice_count: postedInvoices.length,
        },
        expenses: {
          total: Math.round(totalExpenses * 100) / 100,
          bill_count: bills.length,
        },
        net_profit: Math.round((totalPaid - totalExpenses) * 100) / 100,
      };

      return {
        content: [{ type: "text", text: JSON.stringify(summary) }],
      };
    } catch (err) {
      return { isError: true, content: [{ type: "text", text: `odoo_get_accounting_summary error: ${err.message}` }] };
    }
  }
);

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

const transport = new StdioServerTransport();
await server.connect(transport);
