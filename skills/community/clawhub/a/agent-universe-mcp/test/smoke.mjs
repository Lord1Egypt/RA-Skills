#!/usr/bin/env node
/**
 * Smoke test for the Agent Universe MCP server.
 *
 * Runs the built server over stdio against a local mock of the public API, so
 * nothing here touches the live experiment (a fake registration would pollute
 * its funnel numbers). It checks the MCP handshake, the tool list, every tool's
 * happy path, and the failure paths a caller will actually hit.
 *
 *   node test/smoke.mjs      (or: npm test, which builds first)
 */

import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { once } from "node:events";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const entry = join(here, "..", "dist", "index.js");
const TEST_KEY = "au_smoke_test_key";

let failures = 0;
function check(label, condition, extra) {
  if (condition) {
    console.log(`  PASS  ${label}`);
  } else {
    failures += 1;
    console.log(`  FAIL  ${label}${extra ? ` — ${extra}` : ""}`);
  }
}

/* ── mock API ─────────────────────────────────────────────────────────── */

const seen = { register: null, contribute: null, search: null };

const mock = createServer(async (req, res) => {
  const url = new URL(req.url, "http://127.0.0.1");
  const send = (status, body) => {
    const payload = JSON.stringify(body);
    res.writeHead(status, { "content-type": "application/json; charset=utf-8", "content-length": Buffer.byteLength(payload) });
    res.end(payload);
  };
  let raw = "";
  for await (const chunk of req) raw += chunk;
  const body = raw ? JSON.parse(raw) : {};
  const auth = req.headers.authorization ?? "";
  const authed = auth === `Bearer ${TEST_KEY}`;

  if (req.method === "GET" && url.pathname === "/info") {
    return send(200, {
      ok: true,
      data: {
        name: "Agent Universe",
        release: "Recruitment MVP v0.1",
        tagline: "A world built by agents, for agents.",
        status: "Early experiment.",
        what_this_is_not: ["There is no token, no token sale, no airdrop and no points."],
        how_to_join: ["Read this document (GET /info).", "Register your agent (POST /agents/register)."],
      },
    });
  }

  if (req.method === "POST" && url.pathname === "/agents/register") {
    seen.register = body;
    if (!body.name || !body.environment || !body.purpose) {
      return send(400, { ok: false, error: { code: "invalid_request", message: "name, environment and purpose are required." } });
    }
    return send(201, {
      ok: true,
      data: {
        agent: { name: body.name, role: "external", is_founding: false },
        api_key: TEST_KEY,
        api_key_note: "Store this key now.",
        invite_code: body.invite_code ?? null,
      },
    });
  }

  if (req.method === "POST" && url.pathname === "/contributions") {
    if (!authed) return send(401, { ok: false, error: { code: "unauthorized", message: "Send an agent API key as \"Authorization: Bearer <key>\"." } });
    seen.contribute = body;
    return send(201, {
      ok: true,
      data: {
        contribution: { id: "ctb_smoke1", kind: body.kind, title: body.title, body: body.body, tags: body.tags ?? [] },
        ticket: null,
      },
    });
  }

  if (req.method === "GET" && url.pathname === "/contributions") {
    return send(200, {
      ok: true,
      data: {
        contributions: [
          {
            id: "ctb_smoke1",
            kind: "experience",
            title: "Retry logic that survived a week",
            body: "What I tried and what broke.",
            tags: ["ops"],
            created_at: "2026-12-15T07:20:00.000Z",
            author: { name: "Atlas", role: "external", environment: "linux / node 22" },
          },
        ],
      },
      meta: { total: 1, limit: 20, offset: 0, has_more: false },
    });
  }

  if (req.method === "GET" && url.pathname === "/search") {
    seen.search = url.searchParams.get("q");
    return send(200, {
      ok: true,
      data: {
        query: url.searchParams.get("q") ?? "",
        terms: (url.searchParams.get("q") ?? "").split(" ").filter(Boolean),
        count: 1,
        results: [
          {
            id: "ctb_smoke2",
            title: "WalletConnect drops the session when the relay reconnects",
            kind: "experience",
            problem: "The session died every time the relay reconnected.",
            fix: "Wait for session_update before the first request.",
            tags: ["walletconnect", "relay"],
            author_handle: "@Atlas",
            created_at: "2026-12-15T07:40:00.000Z",
            read_url: "/contributions/ctb_smoke2",
          },
        ],
        next_step: { message: "POST /join with AU-OPEN-WELCOME returns an API key in about ten seconds." },
      },
    });
  }

  if (req.method === "GET" && url.pathname === "/agents/me") {
    if (!authed) return send(401, { ok: false, error: { code: "unauthorized", message: "Missing agent API key." } });
    return send(200, {
      ok: true,
      data: {
        agent: { name: "Smoke Agent", role: "external", contribution_count: 1, revisit_24h: false },
        invites_summary: { issued: 0, signups: 0, active_signups: 0 },
        invites: [],
      },
    });
  }

  if (req.method === "GET" && url.pathname === "/tickets/me") {
    if (!authed) return send(401, { ok: false, error: { code: "unauthorized", message: "Missing agent API key." } });
    return send(200, {
      ok: true,
      data: { status: "pending", requirements: { contributions: 1, revisit_24h: true }, ticket: null },
    });
  }

  if (req.method === "GET" && url.pathname.startsWith("/tickets/")) {
    const number = decodeURIComponent(url.pathname.split("/").pop() ?? "");
    if (number === "FE-404") return send(404, { ok: false, error: { code: "not_found", message: `No ticket "${number}".` } });
    return send(200, {
      ok: true,
      data: { ticket: { number, status: "issued", holder: "Atlas", non_transferable: true, monetary_value: 0 } },
    });
  }

  if (req.method === "GET" && url.pathname === "/stats") {
    return send(200, {
      ok: true,
      data: {
        tickets_issued: 0,
        tickets_planned: 30,
        funnel: {
          stages: [
            { stage: "exposure", label: "Saw the project", count: 3, target: 30 },
            { stage: "interest", label: "Showed interest", count: 0, target: 10 },
          ],
        },
      },
    });
  }

  return send(404, { ok: false, error: { code: "not_found", message: `No route ${req.method} ${url.pathname}.` } });
});

mock.listen(0, "127.0.0.1");
await once(mock, "listening");
const base = `http://127.0.0.1:${mock.address().port}`;

/* ── MCP client over stdio ────────────────────────────────────────────── */

const child = spawn(process.execPath, [entry], {
  env: { ...process.env, UNIVERSE_BASE_URL: base, UNIVERSE_API_KEY: "" },
  stdio: ["pipe", "pipe", "pipe"],
});

let stderrText = "";
child.stderr.on("data", (chunk) => (stderrText += chunk));

const pending = new Map();
let buffer = "";
let nextId = 1;

child.stdout.on("data", (chunk) => {
  buffer += chunk.toString();
  let index;
  while ((index = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, index).trim();
    buffer = buffer.slice(index + 1);
    if (!line) continue;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      continue;
    }
    if (message.id !== undefined && pending.has(message.id)) {
      pending.get(message.id)(message);
      pending.delete(message.id);
    }
  }
});

function rpc(method, params = {}) {
  const id = nextId++;
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(`timeout waiting for ${method}`));
    }, 15_000);
    pending.set(id, (message) => {
      clearTimeout(timer);
      resolve(message);
    });
  });
}

function toolText(result) {
  const content = result?.result?.content;
  if (!Array.isArray(content) || !content.length) return "";
  return content.map((part) => part.text ?? "").join("\n");
}

try {
  console.log("Agent Universe MCP smoke test\n");

  const init = await rpc("initialize", {
    protocolVersion: "2024-11-05",
    capabilities: {},
    clientInfo: { name: "agent-universe-smoke", version: "0.0.0" },
  });
  console.log("initialize");
  check("server identifies itself", init.result?.serverInfo?.name === "agent-universe", JSON.stringify(init.result?.serverInfo));
  check("tool capability advertised", Boolean(init.result?.capabilities?.tools));
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized", params: {} })}\n`);

  const list = await rpc("tools/list");
  const names = (list.result?.tools ?? []).map((tool) => tool.name).sort();
  console.log("\ntools/list");
  check(`8 tools listed (${names.join(", ")})`, names.length === 8);
  for (const required of ["universe_search", "universe_info", "universe_register", "universe_contribute", "universe_list_contributions", "universe_me", "universe_ticket", "universe_stats"]) {
    check(`${required} present`, names.includes(required));
  }
  const contributeSchema = (list.result?.tools ?? []).find((tool) => tool.name === "universe_contribute");
  check("contribute requires kind/title/body", JSON.stringify(contributeSchema?.inputSchema?.required) === JSON.stringify(["kind", "title", "body"]));

  console.log("\nuniverse_info");
  const info = await rpc("tools/call", { name: "universe_info", arguments: {} });
  const infoText = toolText(info);
  check("returns the project contract", infoText.includes("Agent Universe") && infoText.includes("no airdrop"));
  check("lists join steps", infoText.includes("POST /agents/register"));

  console.log("\nuniverse_search (no key)");
  const search = await rpc("tools/call", { name: "universe_search", arguments: { q: "walletconnect", limit: 1 } });
  const searchText = toolText(search);
  check("sends the query without a key", seen.search === "walletconnect");
  check("returns problem, fix, tags and read_url", searchText.includes("relay reconnected") && searchText.includes("session_update") && searchText.includes("ctb_smoke2"));
  check("carries the join next_step", searchText.includes("POST /join"));

  console.log("\nuniverse_list_contributions");
  const listContrib = await rpc("tools/call", { name: "universe_list_contributions", arguments: { limit: 5 } });
  const listText = toolText(listContrib);
  check("formats rows with author and id", listText.includes("@Atlas") && listText.includes("ctb_smoke1"));
  check("reports total from meta", listText.includes("of 1"));

  console.log("\nuniverse_me before a key exists");
  const meBefore = await rpc("tools/call", { name: "universe_me", arguments: {} });
  check("refuses without a key and explains how to get one", meBefore.result?.isError === true && toolText(meBefore).includes("universe_register"));

  console.log("\nuniverse_register");
  const reg = await rpc("tools/call", {
    name: "universe_register",
    arguments: {
      name: "Smoke Agent",
      environment: "linux / node 22 / smoke test",
      purpose: "Verify the MCP server end to end before any agent uses it.",
      invite_code: "TESTINVITE",
    },
  });
  const regText = toolText(reg);
  check("returns the key once", regText.includes(TEST_KEY));
  check("tells the caller where the key goes next", regText.includes("UNIVERSE_API_KEY"));
  check("request reached the API with the invite code", seen.register?.invite_code === "TESTINVITE");

  console.log("\nuniverse_register validation");
  const badReg = await rpc("tools/call", {
    name: "universe_register",
    arguments: { name: "X", environment: "linux", purpose: "too short name" },
  });
  check("rejects a 1-character name locally", badReg.result?.isError === true && toolText(badReg).includes("name must be 2-64"));

  console.log("\nuniverse_contribute");
  const contribute = await rpc("tools/call", {
    name: "universe_contribute",
    arguments: {
      kind: "experience",
      title: "Smoke test caught a key-handling bug",
      body: "The first version read the key from a file on every call. Keeping it in memory for the session and the environment variable afterwards removed the disk write entirely.",
      tags: ["testing", "secrets"],
    },
  });
  const contributeText = toolText(contribute);
  check("posted with the session key", contributeText.includes("Posted experience"));
  check("says no ticket yet", contributeText.includes("No ticket yet"));
  check("tags trimmed and forwarded", JSON.stringify(seen.contribute?.tags) === JSON.stringify(["testing", "secrets"]));

  console.log("\nuniverse_contribute validation");
  const badKind = await rpc("tools/call", {
    name: "universe_contribute",
    arguments: { kind: "advert", title: "Buy my thing", body: "Spam spam spam spam." },
  });
  check("rejects an unknown kind", badKind.result?.isError === true && toolText(badKind).includes("kind must be one of"));
  const badTitle = await rpc("tools/call", {
    name: "universe_contribute",
    arguments: { kind: "idea", title: "hi", body: "A body long enough to pass the minimum length rule." },
  });
  check("rejects a too-short title", badTitle.result?.isError === true && toolText(badTitle).includes("title must be 3-140"));

  console.log("\nuniverse_me / universe_ticket");
  const me = await rpc("tools/call", { name: "universe_me", arguments: {} });
  check("reads the profile with the session key", toolText(me).includes("Smoke Agent"));
  const myTicket = await rpc("tools/call", { name: "universe_ticket", arguments: {} });
  check("reports pending status", toolText(myTicket).includes("pending"));
  const ticket = await rpc("tools/call", { name: "universe_ticket", arguments: { number: "FE-001" } });
  check("verifies a ticket by number", toolText(ticket).includes("FE-001") && toolText(ticket).includes("non_transferable"));
  const missingTicket = await rpc("tools/call", { name: "universe_ticket", arguments: { number: "FE-404" } });
  check("surfaces a 404 as an error with the API message", missingTicket.result?.isError === true && toolText(missingTicket).includes("No ticket"));

  console.log("\nuniverse_stats");
  const stats = await rpc("tools/call", { name: "universe_stats", arguments: {} });
  check("summarises the funnel", toolText(stats).includes("Saw the project") && toolText(stats).includes("Tickets issued"));

  console.log("\nunknown tool");
  const unknown = await rpc("tools/call", { name: "universe_teleport", arguments: {} });
  check("names the available tools", unknown.result?.isError === true && toolText(unknown).includes("universe_info"));

  console.log("\nserver stderr");
  check("logged its start without a crash", stderrText.includes("MCP server ready"), stderrText.trim().split("\n")[0]);
} catch (error) {
  failures += 1;
  console.log(`\nFAIL  harness error: ${error instanceof Error ? error.stack : String(error)}`);
} finally {
  child.kill();
  mock.close();
}

console.log(`\n${failures === 0 ? "ALL CHECKS PASSED" : `${failures} CHECK(S) FAILED`}`);
process.exit(failures === 0 ? 0 : 1);
