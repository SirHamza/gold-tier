/**
 * facebook_mcp/index.js — Facebook & Instagram MCP Server
 *
 * Tools exposed:
 *   create_facebook_post    — Publish a post to a Facebook Page
 *   get_facebook_posts      — Fetch recent posts from a Facebook Page
 *   get_page_insights       — Get engagement metrics for a Page
 *   create_instagram_post   — Publish a photo/caption post to Instagram (via Graph API)
 *   get_instagram_posts     — Fetch recent Instagram posts
 *
 * Auth:
 *   FACEBOOK_PAGE_ACCESS_TOKEN  — Long-lived Page access token
 *   FACEBOOK_PAGE_ID            — Facebook Page ID
 *   INSTAGRAM_ACCOUNT_ID        — Instagram Business Account ID (linked to Page)
 *   Graph API version: v21.0
 */

import "dotenv/config";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const PAGE_TOKEN = process.env.FACEBOOK_PAGE_ACCESS_TOKEN;
const PAGE_ID = process.env.FACEBOOK_PAGE_ID;
const IG_ACCOUNT_ID = process.env.INSTAGRAM_ACCOUNT_ID;
const GRAPH_VERSION = "v21.0";
const BASE_URL = `https://graph.facebook.com/${GRAPH_VERSION}`;
const DRY_RUN = process.env.DRY_RUN?.toLowerCase() === "true";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function graphFetch(path, options = {}) {
  const separator = path.includes("?") ? "&" : "?";
  const url = `${BASE_URL}${path}${separator}access_token=${PAGE_TOKEN}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const text = await res.text();
  let body;
  try {
    body = JSON.parse(text);
  } catch {
    body = text;
  }
  return { status: res.status, ok: res.ok, body };
}

// ---------------------------------------------------------------------------
// MCP Server
// ---------------------------------------------------------------------------

const server = new McpServer({
  name: "facebook",
  version: "1.0.0",
});

// ---- create_facebook_post --------------------------------------------------

server.tool(
  "create_facebook_post",
  {
    message: z.string().describe("Post text content"),
    link: z.string().url().optional().describe("Optional URL to attach to the post"),
  },
  async ({ message, link }) => {
    if (DRY_RUN) {
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ dry_run: true, message: `Would post to Facebook: "${message.slice(0, 80)}..."` }),
          },
        ],
      };
    }

    if (!PAGE_TOKEN || !PAGE_ID) {
      return {
        isError: true,
        content: [{ type: "text", text: "FACEBOOK_PAGE_ACCESS_TOKEN and FACEBOOK_PAGE_ID are required." }],
      };
    }

    try {
      const payload = { message };
      if (link) payload.link = link;

      const res = await graphFetch(`/${PAGE_ID}/feed`, {
        method: "POST",
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify({ success: true, post_id: res.body.id }),
            },
          ],
        };
      }

      return {
        isError: true,
        content: [{ type: "text", text: `create_facebook_post failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `create_facebook_post error: ${err.message}` }],
      };
    }
  }
);

// ---- get_facebook_posts ----------------------------------------------------

server.tool(
  "get_facebook_posts",
  {
    limit: z.number().min(1).max(100).optional().default(10).describe("Number of posts to retrieve"),
  },
  async ({ limit }) => {
    if (!PAGE_TOKEN || !PAGE_ID) {
      return {
        isError: true,
        content: [{ type: "text", text: "FACEBOOK_PAGE_ACCESS_TOKEN and FACEBOOK_PAGE_ID are required." }],
      };
    }

    try {
      const res = await graphFetch(
        `/${PAGE_ID}/posts?fields=id,message,created_time,likes.summary(true),comments.summary(true)&limit=${limit}`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_facebook_posts failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_facebook_posts error: ${err.message}` }],
      };
    }
  }
);

// ---- get_page_insights -----------------------------------------------------

server.tool(
  "get_page_insights",
  {
    metrics: z
      .array(z.string())
      .optional()
      .default(["page_impressions", "page_engaged_users", "page_fans"])
      .describe("Metrics to retrieve"),
    period: z
      .enum(["day", "week", "month"])
      .optional()
      .default("week")
      .describe("Time period for insights"),
  },
  async ({ metrics, period }) => {
    if (!PAGE_TOKEN || !PAGE_ID) {
      return {
        isError: true,
        content: [{ type: "text", text: "FACEBOOK_PAGE_ACCESS_TOKEN and FACEBOOK_PAGE_ID are required." }],
      };
    }

    try {
      const metricStr = metrics.join(",");
      const res = await graphFetch(
        `/${PAGE_ID}/insights?metric=${metricStr}&period=${period}`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_page_insights failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_page_insights error: ${err.message}` }],
      };
    }
  }
);

// ---- create_instagram_post -------------------------------------------------

server.tool(
  "create_instagram_post",
  {
    image_url: z.string().url().describe("Publicly accessible image URL"),
    caption: z.string().max(2200).describe("Post caption (max 2200 characters)"),
  },
  async ({ image_url, caption }) => {
    if (DRY_RUN) {
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ dry_run: true, message: `Would post to Instagram: "${caption.slice(0, 80)}..."` }),
          },
        ],
      };
    }

    if (!PAGE_TOKEN || !IG_ACCOUNT_ID) {
      return {
        isError: true,
        content: [{ type: "text", text: "FACEBOOK_PAGE_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID are required." }],
      };
    }

    try {
      // Step 1: Create media container
      const containerRes = await graphFetch(`/${IG_ACCOUNT_ID}/media`, {
        method: "POST",
        body: JSON.stringify({ image_url, caption }),
      });

      if (!containerRes.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `IG container creation failed (HTTP ${containerRes.status}): ${JSON.stringify(containerRes.body)}` }],
        };
      }

      const containerId = containerRes.body.id;

      // Step 2: Publish the container
      const publishRes = await graphFetch(`/${IG_ACCOUNT_ID}/media_publish`, {
        method: "POST",
        body: JSON.stringify({ creation_id: containerId }),
      });

      if (!publishRes.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `IG publish failed (HTTP ${publishRes.status}): ${JSON.stringify(publishRes.body)}` }],
        };
      }

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ success: true, media_id: publishRes.body.id }),
          },
        ],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `create_instagram_post error: ${err.message}` }],
      };
    }
  }
);

// ---- get_instagram_posts ---------------------------------------------------

server.tool(
  "get_instagram_posts",
  {
    limit: z.number().min(1).max(50).optional().default(10).describe("Number of posts to retrieve"),
  },
  async ({ limit }) => {
    if (!PAGE_TOKEN || !IG_ACCOUNT_ID) {
      return {
        isError: true,
        content: [{ type: "text", text: "FACEBOOK_PAGE_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID are required." }],
      };
    }

    try {
      const res = await graphFetch(
        `/${IG_ACCOUNT_ID}/media?fields=id,caption,media_type,timestamp,like_count,comments_count,permalink&limit=${limit}`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_instagram_posts failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_instagram_posts error: ${err.message}` }],
      };
    }
  }
);

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

const transport = new StdioServerTransport();
await server.connect(transport);
