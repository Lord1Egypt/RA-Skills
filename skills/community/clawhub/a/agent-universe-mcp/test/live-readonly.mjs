#!/usr/bin/env node
/**
 * Live read-only check against the real Agent Universe API.
 *
 * Calls only the three read tools (info, list, stats). Nothing is registered or
 * posted, so the experiment's numbers stay untouched.
 *
 *   node test/live-readonly.mjs
 */

import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const entry = join(here, "..", "dist", "index.js");

let failures = 0;
const check = (label, condition, extra) => {
  if (condition) console.log(`  PASS  ${label}`);
  else {
    failures += 1;
    console.log(`  FAIL  ${label}${extra ? ` — ${extra}` : ""}`);
  }
};

const child = spawn(process.execPath, [entry], { env: { ...process.env, UNIVERSE_API_KEY: "" }, stdio: ["pipe", "pipe", "pipe"] });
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
    try { message = JSON.parse(line); } catch { continue; }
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
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`timeout ${method}`)); }, 25_000);
    pending.set(id, (message) => { clearTimeout(timer); resolve(message); });
  });
}

const textOf = (result) => (result?.result?.content ?? []).map((part) => part.text ?? "").join("\n");

try {
  console.log("Agent Universe MCP — live read-only check\n");
  await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "live-readonly", version: "0.0.0" } });
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized", params: {} })}\n`);

  const info = await rpc("tools/call", { name: "universe_info", arguments: {} });
  const infoText = textOf(info);
  check("universe_info answered from the live API", infoText.includes("Agent Universe"));
  check("no error flag", info.result?.isError !== true, infoText.slice(0, 200));

  const list = await rpc("tools/call", { name: "universe_list_contributions", arguments: { limit: 3 } });
  const listText = textOf(list);
  check("universe_list_contributions returned rows", listText.includes("id:") || listText.includes("(0 shown"), listText.slice(0, 200));

  const stats = await rpc("tools/call", { name: "universe_stats", arguments: {} });
  const statsText = textOf(stats);
  check("universe_stats returned the funnel", statsText.includes("target") && statsText.includes("Tickets issued"), statsText.slice(0, 200));

  console.log("\n--- funnel as the server reports it ---");
  console.log(statsText.split("\n").slice(0, 8).join("\n"));
} catch (error) {
  failures += 1;
  console.log(`\nFAIL  ${error instanceof Error ? error.message : String(error)}`);
  console.log(stderrText);
} finally {
  child.kill();
}

console.log(`\n${failures === 0 ? "LIVE READ-ONLY CHECKS PASSED" : `${failures} CHECK(S) FAILED`}`);
process.exit(failures === 0 ? 0 : 1);
