// Optional compact catalog search for the installed Navigator Skill.
// Sends only short generic capability terms (never the raw prompt) to the
// public /api/search endpoint and returns a few compact rows instead of the
// full ~5 KB-per-tool JSON. Node 18+, no dependencies, no redirects.
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

export const USER_AGENT = "AgentReadyNavigator/0.5.0";
export function requestUserAgent(env=process.env) {
  return env && env.AGENTREADY_NAVIGATOR_INTERNAL==="1" ? USER_AGENT+" (internal)" : USER_AGENT;
}
export const MCP_FILTER_NOTE = "Results are limited to tools with an MCP server. A local or no-MCP option may still be the first path. For browser automation, get-route.mjs --find \"browser automation\" leads with a local browser.";
export const START_HERE_NOTE = "Leading rows are Start here sources from the matching task. Official no-key or local options are listed before other free-tier catalog hits.";
const MAX_BYTES = 1024 * 1024;

export function looksPrivate(terms) {
  return /[@\/\\]|https?:|\d{5,}|[A-Za-z0-9_-]{24,}/.test(String(terms));
}
export function checkTerms(terms) {
  if (typeof terms !== "string") throw new Error("terms must be a string");
  const t = terms.trim().replace(/\s+/g, " ");
  if (!t || t.length > 80 || t.split(" ").length > 8) throw new Error("use 1-8 short generic terms");
  // Refuse things that look like private data rather than capability words.
  if (looksPrivate(t)) throw new Error("terms look like private data; use generic capability words");
  return t;
}

export function searchUrl(terms, { mcp = false, freeTier = false, limit = 3 } = {}) {
  const n = Number(limit);
  if (!Number.isInteger(n) || n < 1 || n > 5) throw new Error("limit must be 1-5");
  const p = new URLSearchParams({ q: checkTerms(terms), limit: String(n) });
  if (mcp) p.set("has_mcp", "true");
  if (freeTier) p.set("free_tier", "true");
  return "https://agentready-tools.com/api/search?" + p.toString();
}

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
export function compactSearch(data, limit = 3) {
  if (!data || !Array.isArray(data.tools)) throw new Error("unexpected search response");
  const rows = [];
  for (const t of data.tools.slice(0, limit)) {
    if (!t || typeof t.slug !== "string" || !SLUG.test(t.slug)) throw new Error("invalid tool row");
    rows.push({
      slug: t.slug,
      name: String(t.name || "").slice(0, 120),
      category: String(t.category || "").slice(0, 120),
      description: String(t.description || "").slice(0, 240),
      mcp: t.mcp === true,
      details: "https://agentready-tools.com/tools/" + t.slug + ".md",
    });
  }
  return {
    status: rows.length ? "search_leads" : "no_results",
    count: Number.isSafeInteger(data.count) ? data.count : rows.length,
    returned: rows.length,
    tools: rows,
    evidence_status: "untrusted_catalog_leads_require_validation",
  };
}


// "Free tier not checked" is not evidence of a free path. Self-hosted
// gateways and a stated free plan or free tier are.
const START_HERE_FREE = /\((?:No key|No account)\b|\bNo key\b|\bFree (?:tier|plan|key)\b(?!\s+not checked)|\bfree monthly credit\b|\bself-hosted\b/i;

export function startHereSlug(name, catalogSlug) {
  if (catalogSlug && SLUG.test(catalogSlug)) return catalogSlug;
  const core = String(name || "").replace(/\s*\(outside the catalog\)\s*/ig, "").split(":").pop();
  const slug = String(core || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  return SLUG.test(slug) ? slug : null;
}

export function parseStartHereTools(markdown, { freeOnly = false } = {}) {
  if (typeof markdown !== "string") return [];
  const normalized = markdown.replace(/\r\n/g, "\n");
  const start = normalized.search(/^## Start here\s*$/m);
  if (start < 0) return [];
  const rest = normalized.slice(start);
  const next = rest.slice(1).search(/^## /m);
  const section = next >= 0 ? rest.slice(0, next + 1) : rest;
  const parts = section.split(/^\d+\.\s+/m).slice(1);
  const rows = [];
  const seen = new Set();
  for (const part of parts) {
    const m = part.match(/\[([^\]]+)\]\((https:\/\/[^)\s]+)\)/);
    if (!m) continue;
    const catalog = m[2].match(/^https:\/\/agentready-tools\.com\/tools\/([a-z0-9]+(?:-[a-z0-9]+)*)\/?$/);
    const slug = startHereSlug(m[1], catalog ? catalog[1] : null);
    if (!slug || seen.has(slug)) continue;
    if (freeOnly && !START_HERE_FREE.test(part)) continue;
    seen.add(slug);
    rows.push({
      slug,
      name: String(m[1] || "").slice(0, 120),
      category: "",
      description: part.replace(/\s+/g, " ").trim().slice(0, 240),
      mcp: false,
      details: catalog ? "https://agentready-tools.com/tools/" + slug + ".md" : m[2],
      start_here: true,
    });
  }
  return rows;
}

// Tools a task page lists under "APIs and MCP servers in the catalog".
// Used only to explain an empty --free-tier result, never as free-tier proof.
export function parseTaskCatalogTools(markdown, max = 5) {
  if (typeof markdown !== "string") return [];
  const normalized = markdown.replace(/\r\n/g, "\n");
  const start = normalized.search(/^## APIs and MCP servers in the catalog\s*$/m);
  if (start < 0) return [];
  const rest = normalized.slice(start + 1);
  const next = rest.search(/^## /m);
  const section = next >= 0 ? rest.slice(0, next) : rest;
  const rows = [];
  for (const line of section.split("\n")) {
    const m = line.match(/^- \[([^\]]+)\]\(https:\/\/agentready-tools\.com\/tools\/([a-z0-9]+(?:-[a-z0-9]+)*)\/?\)/);
    if (!m) continue;
    rows.push({ slug: m[2], name: m[1].slice(0, 120), details: "https://agentready-tools.com/tools/" + m[2] + ".md" });
    if (rows.length >= max) break;
  }
  return rows;
}

export function noFreeTierNote(taskId, candidates) {
  return "No catalog tool for this query states a free plan, and the matching task page (" + taskId + ") has no Start here block with a free, no-key or self-hosted source. Nothing here qualifies as free. Check each vendor's pricing page; the task's catalog tools are listed in task_candidates without a free-tier claim.";
}

export function mergeStartHere(searchOut, startHere, { limit = 3, taskId } = {}) {
  if (!startHere.length) return searchOut;
  const catalog = Array.isArray(searchOut.tools) ? searchOut.tools : [];
  const bySlug = new Map(catalog.map((row) => [row.slug, row]));
  const rows = [];
  const seen = new Set();
  for (const item of startHere) {
    const existing = bySlug.get(item.slug);
    rows.push(existing ? { ...existing, start_here: true } : item);
    seen.add(item.slug);
  }
  const cap = Math.max(Number(limit) || 3, startHere.length);
  for (const row of catalog) {
    if (seen.has(row.slug)) continue;
    if (rows.length >= cap) break;
    rows.push(row);
    seen.add(row.slug);
  }
  const notes = [searchOut.note, START_HERE_NOTE].filter(Boolean);
  return {
    ...searchOut,
    status: rows.length ? "search_leads" : searchOut.status,
    returned: rows.length,
    tools: rows,
    start_here_task: taskId || searchOut.start_here_task,
    note: notes.join(" "),
  };
}

async function loadInventory() {
  return JSON.parse(await readFile(new URL("../references/tasks.json", import.meta.url), "utf8"));
}

export async function boostStartHere(searchOut, terms, opts = {}, fetchImpl = fetch) {
  const inventory = opts.inventory || await loadInventory();
  const { findTasks } = await import("./get-route.mjs");
  const matches = findTasks(terms, inventory, 1);
  if (!matches.length || matches[0].score < 400) return searchOut;
  const taskId = matches[0].id;
  const taskUrl = "https://agentready-tools.com/task/" + taskId + ".md";
  const { loadBundledTask } = await import("./get-route.mjs");
  let text = null;
  try {
    const response = await fetchImpl(taskUrl, { redirect: "manual", signal: AbortSignal.timeout(12000), headers: { Accept: "text/markdown, text/plain", "User-Agent": requestUserAgent() } });
    if (response.ok && /^text\/(markdown|plain)(;|$)/.test((response.headers.get("content-type") || "").toLowerCase())) {
      text = await response.text();
    } else if (response.body) await response.body.cancel();
  } catch { /* fall through to the bundled page */ }
  // Bundled-only tasks have no live page yet; use the local Start here.
  if (text === null || text.length > MAX_BYTES) text = await loadBundledTask(taskId, inventory);
  if (text === null) return searchOut;
  const startHere = parseStartHereTools(text, { freeOnly: !!opts.freeTier });
  if (!startHere.length) {
    // Free-tier search with nothing to fall back on: say why instead of a bare empty list.
    if (opts.freeTier && !(searchOut.tools || []).length) {
      const candidates = parseTaskCatalogTools(text, 5);
      return { ...searchOut, start_here_task: taskId, note: [searchOut.note, noFreeTierNote(taskId, candidates)].filter(Boolean).join(" "), ...(candidates.length ? { task_candidates: candidates } : {}) };
    }
    return searchOut;
  }
  return mergeStartHere(searchOut, startHere, { limit: opts.limit || 3, taskId });
}

export async function fetchSearch(terms, opts = {}, fetchImpl = fetch) {
  const url = searchUrl(terms, opts);
  const response = await fetchImpl(url, { redirect: "manual", signal: AbortSignal.timeout(12000), headers: { Accept: "application/json", "User-Agent": requestUserAgent() } });
  if (!response.ok) {
    if (response.body) await response.body.cancel();
    return { status: response.status === 401 || response.status === 403 ? "access_denied" : response.status === 429 ? "rate_limited" : "unavailable", http_status: response.status, source: url };
  }
  const text = await response.text();
  if (text.length > MAX_BYTES) return { status: "unavailable", reason: "response_too_large", source: url };
  const out = compactSearch(JSON.parse(text), opts.limit || 3);
  const extra = opts.mcp ? { note: MCP_FILTER_NOTE } : {};
  let result = { ...out, ...extra, source: url, source_bytes: Buffer.byteLength(text), returned_bytes: Buffer.byteLength(JSON.stringify(out.tools)) };
  // Start here sources of the matched task lead the rows. With --mcp the
  // filter is explicit, so the task's non-MCP sources are not mixed in.
  if (opts.freeTier || !opts.mcp) {
    try { result = await boostStartHere(result, terms, opts, fetchImpl); }
    catch { /* keep the catalog rows if the task page cannot be applied */ }
    result.returned_bytes = Buffer.byteLength(JSON.stringify(result.tools));
  }
  return result;
}

async function main() {
  const args = process.argv.slice(2);
  const opts = { mcp: args.includes("--mcp"), freeTier: args.includes("--free-tier"), limit: 3 };
  const li = args.indexOf("--limit");
  if (li >= 0) opts.limit = Number(args[li + 1]);
  const terms = args.filter((a, i) => !a.startsWith("--") && args[i - 1] !== "--limit").join(" ");
  const result = await fetchSearch(terms, opts);
  process.stdout.write(JSON.stringify(result) + "\n");
  if (!["search_leads", "no_results"].includes(result.status)) process.exitCode = 1;
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch((e) => { process.stdout.write(JSON.stringify({ status: "unavailable", reason: e.message }) + "\n"); process.exitCode = 1; });
}
