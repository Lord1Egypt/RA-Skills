#!/usr/bin/env node
import readline from "node:readline";

const BASE_URL = (process.env.SFT_API_BASE || "https://startupfundingtracker.com").replace(/\/+$/, "");
const API_KEY = (process.env.SFT_API_KEY || "").trim();
const PROTOCOL_VERSION = "2025-03-26";

const TOOLS = [
  {
    name: "search_funded_companies",
    description: "Search SEC Form D funded US companies by keyword, industry, sub-industry, US state, round size (USD), and filing date range.",
    inputSchema: {
      type: "object",
      properties: {
        q: { type: "string", description: "Company name or one-line keyword search" },
        industry: { type: "string", description: "Industry name, e.g. 'AI', 'Biotech', 'Fintech', 'Healthcare'" },
        sub_industry: { type: "string", description: "Sub-industry name" },
        state: { type: "string", description: "2-letter US state code, e.g. 'CA', 'NY', 'TX'" },
        min_amount: { type: "number", description: "Minimum latest Form D amount sold in USD" },
        max_amount: { type: "number", description: "Maximum latest Form D amount sold in USD" },
        from: { type: "string", description: "Start filing date (YYYY-MM-DD)" },
        to: { type: "string", description: "End filing date (YYYY-MM-DD)" },
        startups_only: { type: "boolean", description: "Filter to operating startups only" },
        limit: { type: "integer", description: "Max results (up to 10 on Free, 50 on Pro/Max)" },
        offset: { type: "integer", description: "Pagination offset" },
      },
    },
  },
  {
    name: "get_company_profile",
    description: "Get full company details by slug: website, LinkedIn, industry, Form D offerings, research summary, and leadership team with LinkedIn URLs.",
    inputSchema: {
      type: "object",
      required: ["slug"],
      properties: {
        slug: { type: "string", description: "Company slug from startupfundingtracker.com/company/{slug}" },
      },
    },
  },
  {
    name: "search_startup_people",
    description: "Search founders, executives, and directors appearing on SEC Form D filings by name, company, industry, state, or role.",
    inputSchema: {
      type: "object",
      properties: {
        q: { type: "string", description: "Person name search" },
        company: { type: "string", description: "Company name filter" },
        industry: { type: "string", description: "Industry filter" },
        state: { type: "string", description: "2-letter US state code" },
        role: { type: "string", description: "Role filter, e.g. 'founder', 'ceo', 'director'" },
        limit: { type: "integer", description: "Max results (up to 10 on Free, 50 on Pro/Max)" },
        offset: { type: "integer", description: "Pagination offset" },
      },
    },
  },
  {
    name: "get_person_profile",
    description: "Get full profile for a founder, executive, or director by slug: LinkedIn URL, Form D roles, work experience, board seats, and education.",
    inputSchema: {
      type: "object",
      required: ["slug"],
      properties: {
        slug: { type: "string", description: "Person slug from startupfundingtracker.com/people/{slug}" },
      },
    },
  },
  {
    name: "get_daily_filings",
    description: "Get SEC Form D new funding filings for a specific date (YYYY-MM-DD), or the latest filing day if date is omitted.",
    inputSchema: {
      type: "object",
      properties: {
        date: { type: "string", description: "Filing date in YYYY-MM-DD format (defaults to latest available day)" },
        limit: { type: "integer", description: "Max rows to return (up to 10 on Free, 50 on Pro/Max)" },
        offset: { type: "integer", description: "Pagination offset" },
      },
    },
  },
];

function send(msg) {
  process.stdout.write(`${JSON.stringify(msg)}\n`);
}

function buildUrl(path, query = {}) {
  const u = new URL(`${BASE_URL}${path}`);
  for (const [k, v] of Object.entries(query)) {
    if (v !== undefined && v !== null && v !== "") u.searchParams.set(k, String(v));
  }
  return u.toString();
}

async function callApi(url) {
  if (!API_KEY) {
    return {
      ok: false,
      text: `Missing SFT_API_KEY environment variable. Create a free API key at ${BASE_URL}/account/api and set SFT_API_KEY in your MCP client config.`,
    };
  }
  const res = await fetch(url, {
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      Accept: "application/json",
      "User-Agent": "startupfundingtracker-mcp/1.0.0",
    },
  });
  const text = await res.text();
  if (!res.ok) {
    return { ok: false, text: `HTTP ${res.status}: ${text}` };
  }
  try {
    return { ok: true, text: JSON.stringify(JSON.parse(text), null, 2) };
  } catch {
    return { ok: true, text };
  }
}

async function callTool(name, args = {}) {
  switch (name) {
    case "search_funded_companies":
      return callApi(buildUrl("/api/v1/companies", args));
    case "get_company_profile":
      if (!args.slug) return { ok: false, text: "Missing required argument: slug" };
      return callApi(buildUrl(`/api/v1/companies/${encodeURIComponent(String(args.slug))}`));
    case "search_startup_people":
      return callApi(buildUrl("/api/v1/people", args));
    case "get_person_profile":
      if (!args.slug) return { ok: false, text: "Missing required argument: slug" };
      return callApi(buildUrl(`/api/v1/people/${encodeURIComponent(String(args.slug))}`));
    case "get_daily_filings":
      return callApi(buildUrl("/api/v1/filings/daily", args));
    default:
      return { ok: false, text: `Unknown tool: ${name}` };
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on("line", async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let req;
  try {
    req = JSON.parse(trimmed);
  } catch {
    send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } });
    return;
  }
  const { id, method, params } = req;
  if (method === "notifications/initialized" || String(method || "").startsWith("notifications/")) {
    return;
  }
  if (method === "initialize") {
    send({
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: {} },
        serverInfo: { name: "startupfundingtracker-mcp", version: "1.0.0" },
      },
    });
    return;
  }
  if (method === "ping") {
    send({ jsonrpc: "2.0", id, result: {} });
    return;
  }
  if (method === "tools/list") {
    send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    return;
  }
  if (method === "tools/call") {
    const res = await callTool(params?.name, params?.arguments || {});
    send({
      jsonrpc: "2.0",
      id,
      result: {
        content: [{ type: "text", text: res.text }],
        ...(res.ok ? {} : { isError: true }),
      },
    });
    return;
  }
  send({ jsonrpc: "2.0", id: id ?? null, error: { code: -32601, message: `Method not found: ${method}` } });
});
