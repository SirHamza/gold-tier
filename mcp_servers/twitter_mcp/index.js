/**
 * twitter_mcp/index.js — Twitter/X MCP Server
 *
 * Tools exposed:
 *   create_tweet     — Post a tweet via Twitter API v2
 *   get_timeline     — Fetch recent tweets from home timeline
 *   get_mentions     — Fetch recent mentions of the authenticated user
 *   get_user_tweets  — Fetch tweets by the authenticated user
 *
 * Auth:
 *   Set TWITTER_BEARER_TOKEN for read-only endpoints
 *   Set TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET
 *   for write operations (OAuth 1.0a User Context)
 */

import "dotenv/config";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import crypto from "crypto";

const BEARER_TOKEN = process.env.TWITTER_BEARER_TOKEN;
const API_KEY = process.env.TWITTER_API_KEY;
const API_SECRET = process.env.TWITTER_API_SECRET;
const ACCESS_TOKEN = process.env.TWITTER_ACCESS_TOKEN;
const ACCESS_TOKEN_SECRET = process.env.TWITTER_ACCESS_TOKEN_SECRET;
const BASE_URL = "https://api.twitter.com/2";
const DRY_RUN = process.env.DRY_RUN?.toLowerCase() === "true";

// ---------------------------------------------------------------------------
// OAuth 1.0a helpers (required for tweet creation)
// ---------------------------------------------------------------------------

function percentEncode(str) {
  return encodeURIComponent(String(str))
    .replace(/!/g, "%21")
    .replace(/'/g, "%27")
    .replace(/\(/g, "%28")
    .replace(/\)/g, "%29")
    .replace(/\*/g, "%2A");
}

function buildOAuthHeader(method, url, bodyParams = {}) {
  const oauthParams = {
    oauth_consumer_key: API_KEY,
    oauth_nonce: crypto.randomBytes(16).toString("hex"),
    oauth_signature_method: "HMAC-SHA1",
    oauth_timestamp: Math.floor(Date.now() / 1000).toString(),
    oauth_token: ACCESS_TOKEN,
    oauth_version: "1.0",
  };

  const allParams = { ...oauthParams, ...bodyParams };
  const sortedKeys = Object.keys(allParams).sort();
  const paramStr = sortedKeys
    .map((k) => `${percentEncode(k)}=${percentEncode(allParams[k])}`)
    .join("&");

  const baseStr = [method.toUpperCase(), percentEncode(url), percentEncode(paramStr)].join("&");
  const signingKey = `${percentEncode(API_SECRET)}&${percentEncode(ACCESS_TOKEN_SECRET)}`;
  const signature = crypto.createHmac("sha1", signingKey).update(baseStr).digest("base64");

  oauthParams.oauth_signature = signature;

  const headerStr = Object.keys(oauthParams)
    .sort()
    .map((k) => `${percentEncode(k)}="${percentEncode(oauthParams[k])}"`)
    .join(", ");

  return `OAuth ${headerStr}`;
}

async function twitterFetch(path, options = {}, useBearer = true) {
  const url = `${BASE_URL}${path}`;
  const headers = useBearer
    ? { Authorization: `Bearer ${BEARER_TOKEN}`, "Content-Type": "application/json" }
    : {
        Authorization: buildOAuthHeader(options.method || "GET", url, options.bodyParams || {}),
        "Content-Type": "application/json",
      };

  const res = await fetch(url, { headers, ...options });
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
  name: "twitter",
  version: "1.0.0",
});

// ---- create_tweet ----------------------------------------------------------

server.tool(
  "create_tweet",
  {
    text: z.string().max(280).describe("Tweet text (max 280 characters)"),
    reply_to_id: z
      .string()
      .optional()
      .describe("Tweet ID to reply to (optional)"),
  },
  async ({ text, reply_to_id }) => {
    if (DRY_RUN) {
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ dry_run: true, message: `Would tweet: "${text}"` }),
          },
        ],
      };
    }

    if (!API_KEY || !API_SECRET || !ACCESS_TOKEN || !ACCESS_TOKEN_SECRET) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: "Missing OAuth credentials. Set TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET.",
          },
        ],
      };
    }

    try {
      const payload = { text };
      if (reply_to_id) {
        payload.reply = { in_reply_to_tweet_id: reply_to_id };
      }

      const url = `${BASE_URL}/tweets`;
      const oauthHeader = buildOAuthHeader("POST", url);
      const res = await fetch(url, {
        method: "POST",
        headers: {
          Authorization: oauthHeader,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });
      const body = await res.json();

      if (res.ok) {
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify({ success: true, tweet_id: body.data?.id, text: body.data?.text }),
            },
          ],
        };
      }

      return {
        isError: true,
        content: [{ type: "text", text: `create_tweet failed (HTTP ${res.status}): ${JSON.stringify(body)}` }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `create_tweet error: ${err.message}` }],
      };
    }
  }
);

// ---- get_user_tweets -------------------------------------------------------

server.tool(
  "get_user_tweets",
  {
    username: z.string().optional().describe("Twitter username (without @). Defaults to authenticated user."),
    max_results: z.number().min(5).max(100).optional().default(10).describe("Number of tweets to return"),
  },
  async ({ username, max_results }) => {
    try {
      if (!BEARER_TOKEN) {
        return {
          isError: true,
          content: [{ type: "text", text: "TWITTER_BEARER_TOKEN is required for get_user_tweets" }],
        };
      }

      // Resolve user ID from username
      let userId;
      if (username) {
        const userRes = await twitterFetch(`/users/by/username/${username}`);
        if (!userRes.ok) {
          return {
            isError: true,
            content: [{ type: "text", text: `Could not find user @${username}: ${JSON.stringify(userRes.body)}` }],
          };
        }
        userId = userRes.body.data?.id;
      } else {
        // Use authenticated user
        const meRes = await twitterFetch("/users/me");
        if (!meRes.ok) {
          return {
            isError: true,
            content: [{ type: "text", text: `Could not get authenticated user: ${JSON.stringify(meRes.body)}` }],
          };
        }
        userId = meRes.body.data?.id;
      }

      const res = await twitterFetch(
        `/users/${userId}/tweets?max_results=${max_results}&tweet.fields=created_at,public_metrics`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_user_tweets failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_user_tweets error: ${err.message}` }],
      };
    }
  }
);

// ---- get_mentions ----------------------------------------------------------

server.tool(
  "get_mentions",
  {
    max_results: z.number().min(5).max(100).optional().default(10).describe("Number of mentions to return"),
  },
  async ({ max_results }) => {
    try {
      if (!BEARER_TOKEN) {
        return {
          isError: true,
          content: [{ type: "text", text: "TWITTER_BEARER_TOKEN is required" }],
        };
      }

      const meRes = await twitterFetch("/users/me");
      if (!meRes.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `Could not get authenticated user: ${JSON.stringify(meRes.body)}` }],
        };
      }
      const userId = meRes.body.data?.id;

      const res = await twitterFetch(
        `/users/${userId}/mentions?max_results=${max_results}&tweet.fields=created_at,author_id,public_metrics`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_mentions failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_mentions error: ${err.message}` }],
      };
    }
  }
);

// ---- get_timeline ----------------------------------------------------------

server.tool(
  "get_timeline",
  {
    max_results: z.number().min(5).max(100).optional().default(10).describe("Number of timeline tweets to return"),
  },
  async ({ max_results }) => {
    try {
      if (!BEARER_TOKEN) {
        return {
          isError: true,
          content: [{ type: "text", text: "TWITTER_BEARER_TOKEN is required" }],
        };
      }

      const meRes = await twitterFetch("/users/me");
      if (!meRes.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `Could not get authenticated user: ${JSON.stringify(meRes.body)}` }],
        };
      }
      const userId = meRes.body.data?.id;

      const res = await twitterFetch(
        `/users/${userId}/timelines/reverse_chronological?max_results=${max_results}&tweet.fields=created_at,author_id,public_metrics`
      );

      if (!res.ok) {
        return {
          isError: true,
          content: [{ type: "text", text: `get_timeline failed (HTTP ${res.status}): ${JSON.stringify(res.body)}` }],
        };
      }

      return {
        content: [{ type: "text", text: JSON.stringify(res.body) }],
      };
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text", text: `get_timeline error: ${err.message}` }],
      };
    }
  }
);

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

const transport = new StdioServerTransport();
await server.connect(transport);
