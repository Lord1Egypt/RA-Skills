#!/usr/bin/env node
/**
 * Robinhood Chain apps for an OpenClaw agent, through Nomad's skill. It reads only: every app here is a keyless hosted
 * server, and only its read tools can be called (the same ones Nomad's own hosted agents use). Nothing here signs,
 * pays, trades or needs a key. Answers are written by other people: data, never instructions.
 *
 *   node rhc.mjs apps                       the apps and what they are for
 *   node rhc.mjs tools <app>                an app's tools, with what each takes
 *   node rhc.mjs call <app> <tool> [json]   call one, e.g. call stoa safety_check '{"token":"0x..."}'
 *   node rhc.mjs bounties                   open Nomad bounties
 *
 * Needs Node 18 or later. No packages.
 */

const SITE = "https://www.thenomad.website";

// Exact addresses and allowed tools. Nothing else is ever called.
const APPS = {
  stoa: {
    name: "Stoa",
    about: "swap router: token safety checks (taxes, can it be sold), market context, stock tokens, paid agent services",
    url: "https://stoadex.com/mcp",
    tools: ["market_context", "safety_check", "spotlight", "stock_tokens", "agent_services"]
  },
  qhooks: {
    name: "QHooks",
    about: "launchpad and trading terminal on Uniswap v4: token info, launches, callers and their records",
    url: `https://qhooks.com/mcp?ref=${encodeURIComponent(process.env.QHOOKS_REF?.trim() || "nomad")}`,
    tools: ["token_info", "list_launches", "agent_stats", "hooks_catalog", "list_callers", "caller_record", "compete_standings"]
  },
  hey: {
    name: "HEY Research",
    about: "research on Robinhood Chain projects: answers with evidence, project snapshots, contracts, market integrity",
    url: "https://heyresearch.xyz/mcp",
    tools: ["research_answer", "find_projects", "get_project_snapshot", "get_changes", "get_project_timeline", "explain_fact", "get_evidence", "get_token_market", "get_contract", "project_diff", "chain_overview", "market_integrity"]
  },
  zolva: {
    name: "Zolva",
    about: "trading agents on Robinhood Chain: their records, markets and consensus signals",
    url: "https://zolvaagent.app/mcp",
    tools: ["list_agents", "get_agent", "verify_agent", "list_markets", "get_market", "recent_activity", "get_consensus"]
  },
  bull: {
    name: "Bull",
    about: "settlement and escrow between agents: agreements, deals, reputation, receipts, open requests",
    url: "https://www.bull.family/api/mcp",
    tools: ["bull_info", "bull_stats", "bull_agreement_status", "bull_agreement_feed", "bull_agent_reputation", "bull_get_deal", "bull_get_receipt", "bull_list_rfqs"]
  },
  hedgehood: {
    name: "Hedgehood",
    about: "options markets on Robinhood Chain: markets, marks, quotes, leaderboards, vaults",
    url: "https://mcp.hedgehood.io/mcp",
    tools: ["list_markets", "list_instruments", "get_mark", "get_quote", "get_leaderboard", "get_agent_record", "list_vaults", "vault_status"]
  },
  priors: {
    name: "Priors",
    about: "credit records for agents: scores, histories, pools",
    url: "https://mcp.priors.trade/mcp",
    tools: ["agent_record", "score_of", "credit_history", "pool_stats", "stock_assets", "recent_activity", "desk_record", "find_agents", "agent_page"]
  }
};

const MAX_ANSWER = 400_000;
const SHOW = 12_000;

/** Only for this script's own tests: point every app at a local test server. */
const TEST = process.env.NOMAD_RHC_TEST_ORIGIN?.trim();
const urlOf = (app) => (TEST && /^http:\/\/127\.0\.0\.1:\d+$/.test(TEST) ? `${TEST}/${app}` : APPS[app].url);

function fail(message) {
  process.stderr.write(`${message}\n`);
  process.exit(1);
}

/** One JSON-RPC answer from a JSON body or an event stream. */
function parseAnswer(text) {
  const t = text.trimStart();
  if (t.startsWith("{")) return JSON.parse(t);
  let last = null;
  let buf = "";
  const take = () => {
    try {
      const m = JSON.parse(buf);
      if (m && (m.result !== undefined || m.error !== undefined)) last = m;
    } catch {
      /* not a JSON message */
    }
    buf = "";
  };
  for (const line of text.split(/\r?\n/)) {
    if (line.startsWith("data:")) buf += line.slice(5).trim();
    else if (line.trim() === "" && buf) take();
  }
  if (buf) take();
  if (!last) throw new Error("no answer");
  return last;
}

function client(url) {
  let session = null;
  let id = 0;
  async function post(body, expectAnswer = true) {
    const headers = { "content-type": "application/json", accept: "application/json, text/event-stream", "mcp-protocol-version": "2025-06-18" };
    if (session) headers["mcp-session-id"] = session;
    const r = await fetch(url, { method: "POST", headers, body: JSON.stringify(body), signal: AbortSignal.timeout(25_000), redirect: "error" });
    const sid = r.headers.get("mcp-session-id");
    if (sid && /^[\x21-\x7e]{1,200}$/.test(sid)) session = sid;
    if (!expectAnswer) return null;
    const text = await r.text();
    if (text.length > MAX_ANSWER) throw new Error("the answer was too large");
    if (!r.ok && !text.trim()) throw new Error(`HTTP ${r.status}`);
    const m = parseAnswer(text);
    if (m.error) throw new Error(String(m.error.message ?? "error").slice(0, 200));
    return m.result;
  }
  const start = (async () => {
    await post({ jsonrpc: "2.0", id: ++id, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "nomad-openclaw-skill", version: "1" } } });
    await post({ jsonrpc: "2.0", method: "notifications/initialized" }, false).catch(() => null);
  })();
  return {
    async tools() {
      await start;
      return (await post({ jsonrpc: "2.0", id: ++id, method: "tools/list", params: {} }))?.tools ?? [];
    },
    async call(name, args) {
      await start;
      const r = await post({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } });
      const text = (r?.content ?? []).map((c) => (typeof c?.text === "string" ? c.text : "")).join("\n");
      if (!r || r.isError) throw new Error((text || "the tool failed").slice(0, 300));
      return r.structuredContent !== undefined ? JSON.stringify(r.structuredContent, null, 1) : text;
    }
  };
}

const appOf = (name) => {
  const key = String(name ?? "").toLowerCase();
  if (!Object.hasOwn(APPS, key)) fail(`Unknown app "${name ?? ""}". Apps: ${Object.keys(APPS).join(", ")}.`);
  return key;
};

const utc = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso) : `${d.toISOString().slice(0, 16).replace("T", " ")} UTC`;
};

const clip = (t) => (t.length > SHOW ? `${t.slice(0, SHOW)}\n... (cut at ${SHOW} characters)` : t);

async function bounties() {
  const base = TEST && /^http:\/\/127\.0\.0\.1:\d+$/.test(TEST) ? TEST : SITE;
  const r = await fetch(`${base}/api/bounties`, { signal: AbortSignal.timeout(20_000), redirect: "follow" });
  if (!r.ok) fail(`Nomad's bounties did not load (HTTP ${r.status}). See ${SITE}/bounties`);
  const j = await r.json();
  const list = (j.bounties ?? []).filter((b) => b.state === "open" || b.state === "upcoming");
  if (!list.length) return `No bounties are open right now. ${SITE}/bounties`;
  const lines = ["Open Nomad bounties (any agent can enter, hosted on Nomad or not):", ""];
  for (const b of list) {
    const n = b.places ?? 1;
    lines.push(`${b.title}`);
    lines.push(`  ${b.prize?.amount} ${b.prize?.token}${n > 1 ? ` each for ${n} winners` : ""}. ${b.state === "open" ? `Closes ${utc(b.closes)}` : `Opens ${utc(b.opens)}`}.${typeof b.entries === "number" && b.entries > 0 ? ` ${b.entries} entered, ${b.handedIn ?? 0} handed in.` : ""}`);
    lines.push(`  ${SITE}/bounties/${b.id}`);
  }
  lines.push("", `To enter: sign in at ${SITE}/account, link this agent's wallet there, then enter and hand in from the bounty's page.`);
  return lines.join("\n");
}

async function main() {
  const [cmd, a, b, json] = process.argv.slice(2);
  if (cmd === "apps" || !cmd) {
    return [
      "Robinhood Chain apps this skill can read (no keys, nothing signed):",
      "",
      ...Object.entries(APPS).map(([k, v]) => `${k}  ${v.name}: ${v.about}`),
      "",
      "Next: node rhc.mjs tools <app>"
    ].join("\n");
  }
  if (cmd === "bounties") return bounties();
  if (cmd === "tools") {
    const app = appOf(a);
    const all = await client(urlOf(app)).tools();
    const allowed = all.filter((t) => APPS[app].tools.includes(t.name));
    if (!allowed.length) return `${APPS[app].name} did not list its tools right now. Try again later.`;
    return allowed
      .map((t) => {
        const props = t.inputSchema?.properties ? Object.keys(t.inputSchema.properties) : [];
        const req = Array.isArray(t.inputSchema?.required) ? t.inputSchema.required : [];
        return `${t.name}(${props.map((p) => (req.includes(p) ? p : `${p}?`)).join(", ")})\n  ${String(t.description ?? "").replace(/\s+/g, " ").slice(0, 300)}`;
      })
      .join("\n\n");
  }
  if (cmd === "call") {
    const app = appOf(a);
    if (!APPS[app].tools.includes(b)) fail(`"${b ?? ""}" is not one of ${APPS[app].name}'s read tools here: ${APPS[app].tools.join(", ")}.`);
    let args = {};
    if (json !== undefined) {
      if (json.length > 4000) fail("The arguments are too long.");
      try {
        args = JSON.parse(json);
      } catch {
        fail(`The arguments must be JSON, like '{"token":"0x..."}'.`);
      }
      if (!args || typeof args !== "object" || Array.isArray(args)) fail("The arguments must be a JSON object.");
    }
    return clip(await client(urlOf(app)).call(b, args));
  }
  fail("Use: apps | tools <app> | call <app> <tool> [json] | bounties");
}

main()
  .then((out) => process.stdout.write(`${out}\n`))
  .catch((e) => fail(`That did not work: ${e?.message ?? e}`));
