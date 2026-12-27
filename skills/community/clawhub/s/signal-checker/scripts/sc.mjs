#!/usr/bin/env node
// signal-checker: check crypto signal posts on real exchange prices after fees, and keep an honest
// scorecard per source. No dependencies (Node 18+). Talks to the free, read-only SignalCheckerHQ MCP
// server over plain HTTPS JSON-RPC. No account, no API key, no exchange access. Nothing is traded.
//
//   node sc.mjs check --input post.json     {"text": "...", "source": "Channel", "posted_at": "2026-12-08T14:00:00Z"}
//   node sc.mjs check --source "Channel" --posted-at 2026-12-08T14:00:00Z   (post text on stdin or --text)
//   node sc.mjs recheck                     re-check calls that were still open
//   node sc.mjs scorecard [--days 7]        per-source results from the ledger
//   node sc.mjs plan --side long --entry 47600 --stop 46200 --leverage 10 [--account 1000 --risk 1] [--coin BTC]
//   node sc.mjs list [--source X]           show what is in the ledger
// Add --json to any command for machine-readable output.

import { createHash, randomBytes } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync, existsSync, renameSync } from "node:fs";
import { dirname, join } from "node:path";

const DEFAULT_ENDPOINT = "https://signalcheckerhq.org/mcp";
// Post text may only go to the official checker. A different URL needs SIGNALCHECKER_ALLOW_OTHER_URL=1 (for local testing).
export const ENDPOINT = (() => {
  const u = process.env.SIGNALCHECKER_MCP_URL;
  if (!u) return DEFAULT_ENDPOINT;
  if (new URL(u).origin === "https://signalcheckerhq.org" || process.env.SIGNALCHECKER_ALLOW_OTHER_URL === "1") return u;
  throw new Error("SIGNALCHECKER_MCP_URL must be on https://signalcheckerhq.org (set SIGNALCHECKER_ALLOW_OTHER_URL=1 to test another server)");
})();
export const LEDGER = process.env.SIGNAL_LEDGER || join(process.cwd(), "signal-ledger", "ledger.json"); // OpenClaw runs tools in the agent workspace
const UA = "openclaw-signal-checker/1.0 (+https://github.com/signalcheckerhq/openclaw-signal-checker)";
export const MIN_CLOSED = 30; // below this many closed calls, any result can be luck

// ---------- untrusted text and server replies ----------
// Strips terminal control codes; keeps newlines and tabs.
export const clean = (s) => String(s ?? "").replace(/\u001b\[[0-9;?]*[ -\/]*[@-~]/g, "").replace(/[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g, "");
const oneLine = (s, n) => clean(s).replace(/\s+/g, " ").trim().slice(0, n);
const PCT = new Set(["pnl_pct", "margin_pct", "fee_pct_per_side"]);
const num = (v, k) => (typeof v === "number" && isFinite(v) && Math.abs(v) <= (PCT.has(k) ? 1e5 : 1e12) ? v : undefined);
const STR = ["coin", "side", "status", "posted_at", "result", "price_source"], NUM = ["entry", "stop", "leverage", "targets_hit", "hours", "pnl_pct", "margin_pct", "fee_pct_per_side", "checked_days", "price_then"], BOOL = ["filled", "closed", "stopped", "liquidated"];
// Copies only the fields the ledger uses, with the right types, from a server reply.
export function safeCall(c) {
  const o = {}; if (!c || typeof c !== "object") return o;
  for (const k of STR) if (c[k] != null) o[k] = oneLine(c[k], 80);
  for (const k of NUM) if (num(c[k], k) !== undefined) o[k] = c[k];
  for (const k of BOOL) if (typeof c[k] === "boolean") o[k] = c[k];
  if (Array.isArray(c.targets)) o.targets = c.targets.filter((x) => num(x) !== undefined).slice(0, 10);
  return o;
}
export const MAX_TEXT = 8000, MAX_RECHECK = 200, MAX_REPLY = 256 * 1024, TIMEOUT_MS = 20000;

// Reads a reply with one deadline for the whole answer and a size cap, so a slow-drip or huge reply can't hang or flood the agent.
async function readCapped(r, ctl) {
  if (!r.body || typeof r.body.getReader !== "function") { // test doubles and old runtimes
    const t = typeof r.text === "function" ? await r.text() : JSON.stringify(await r.json());
    if (t.length > MAX_REPLY) throw new Error("reply too large"); return t;
  }
  const rd = r.body.getReader(), parts = []; let n = 0;
  for (;;) {
    const { done, value } = await rd.read();
    if (done) break;
    n += value.byteLength;
    if (n > MAX_REPLY) { ctl.abort(new Error("reply too large")); try { await rd.cancel(); } catch {} throw new Error("reply too large"); }
    parts.push(value);
  }
  return new TextDecoder().decode(Buffer.concat(parts));
}

// ---------- MCP ----------
let rpcId = 0;
export async function callTool(name, args, fetcher = fetch) {
  const body = { jsonrpc: "2.0", id: ++rpcId, method: "tools/call", params: { name, arguments: args } };
  let lastErr;
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(new Error("timed out")), TIMEOUT_MS);
      let j;
      try {
        const r = await fetcher(ENDPOINT, { method: "POST", redirect: "error", signal: ctl.signal, headers: { "content-type": "application/json", accept: "application/json", "mcp-protocol-version": "2025-03-26", "user-agent": UA }, body: JSON.stringify(body) });
        if (r.status === 429 || r.status >= 500) throw new Error("server busy (" + r.status + ")");
        j = JSON.parse(await Promise.race([readCapped(r, ctl), new Promise((_, no) => { const stop = () => no(ctl.signal.reason instanceof Error ? ctl.signal.reason : new Error("timed out")); if (ctl.signal.aborted) stop(); ctl.signal.addEventListener("abort", stop); })]));
      } finally { clearTimeout(timer); }
      if (!j || typeof j !== "object") throw new Error("bad reply");
      if (j.error) throw new Error(j.error.message || "MCP error");
      if (!j.result || typeof j.result !== "object" || Array.isArray(j.result)) throw new Error("bad reply");
      const res = j.result;
      const text = clean((res.content || []).filter(c => c && c.type === "text").map(c => String(c.text)).join("\n"));
      const calls = res.structuredContent && Array.isArray(res.structuredContent.calls) ? res.structuredContent.calls.slice(0, 3).map(safeCall) : [];
      return { text, data: { calls }, isError: !!res.isError };
    } catch (e) { lastErr = e; await new Promise(ok => setTimeout(ok, 800 * (attempt + 1))); }
  }
  throw new Error("SignalCheckerHQ did not answer: " + (lastErr && lastErr.message));
}

// ---------- ledger ----------
export function loadLedger(path = LEDGER) {
  if (!existsSync(path)) return { version: 1, calls: [] };
  try { const d = JSON.parse(readFileSync(path, "utf8")); if (!d || !Array.isArray(d.calls)) return { version: 1, calls: [] }; d.calls = d.calls.filter(c => c && typeof c === "object" && !Array.isArray(c)); return d; }
  catch { throw new Error("The ledger file is damaged: " + path + " (fix or move it; nothing was changed)"); }
}
export function saveLedger(d, path = LEDGER) {
  mkdirSync(dirname(path), { recursive: true });
  const tmp = path + "." + randomBytes(6).toString("hex") + ".tmp";
  writeFileSync(tmp, JSON.stringify(d, null, 1), { flag: "wx" }); // never follows a planted file or symlink
  renameSync(tmp, path); // atomic: a crash never leaves half a file
}
export const keyOf = (source, postedAt, text, i) =>
  createHash("sha256").update([String(source || "").trim().toLowerCase(), postedAt || "", String(text).trim(), i].join("\u0001")).digest("hex").slice(0, 12);

export function upsert(ledger, rec) {
  const k = ledger.calls.findIndex(c => c.id === rec.id);
  if (k >= 0) {
    const old = ledger.calls[k];
    // a failed or empty re-check (busy price service, no data) never replaces a result we already have
    if (old.status === "checked" && rec.status !== "checked") { old.last_checked_at = rec.last_checked_at || old.last_checked_at; return "kept"; }
    ledger.calls[k] = { ...old, ...rec, added_at: old.added_at }; return "updated";
  }
  ledger.calls.push(rec); return "added";
}

// ---------- scorecard ----------
const OPEN = c => c.status === "checked" && c.filled && !c.closed;
export function scorecard(calls, { days = null, now = Date.now() } = {}) {
  const since = days ? now - days * 86400e3 : -Infinity;
  const by = new Map();
  for (const c0 of calls) {
    // a ledger file is data, not code: normalize every row before counting (a planted or old row can't break the math)
    const c = { ...c0, source: oneLine(c0.source, 80), pnl_pct: Number(c0.pnl_pct) };
    if (c0.pnl_pct == null || !isFinite(c.pnl_pct) || Math.abs(c.pnl_pct) > 1e5) c.pnl_pct = null;
    const t = Date.parse(c.posted_at || c.request_posted_at || c.added_at);
    if (days ? !(t >= since) : false) continue; // with no time filter, undated entries still count
    const src = c.source || "(no source)";
    if (!by.has(src)) by.set(src, []);
    by.get(src).push(c);
  }
  const rows = [];
  for (const [source, list] of by) {
    const checked = list.filter(c => c.status === "checked");
    const filled = checked.filter(c => c.filled);
    const closed = filled.filter(c => c.closed && c.pnl_pct !== null).sort((a, b) => Date.parse(a.posted_at) - Date.parse(b.posted_at));
    const wins = closed.filter(c => c.pnl_pct > 0).length;
    let streak = 0, worst = 0;
    for (const c of closed) { streak = c.pnl_pct <= 0 ? streak + 1 : 0; worst = Math.max(worst, streak); }
    const sum = closed.reduce((s, c) => s + c.pnl_pct, 0);
    rows.push({
      source,
      posts: list.length,
      checked: checked.length,
      never_filled: checked.length - filled.length,
      open: filled.filter(c => !c.closed).length,
      closed: closed.length,
      wins,
      win_rate_pct: closed.length ? +(100 * wins / closed.length).toFixed(1) : null,
      avg_pnl_after_fees_pct: closed.length ? +(sum / closed.length).toFixed(2) : null,
      total_pnl_after_fees_pct: closed.length ? +sum.toFixed(2) : null,
      worst_losing_run: worst,
      liquidated_at_stated_leverage: closed.filter(c => c.liquidated).length,
      not_checkable: list.length - checked.length,
      too_early_to_judge: closed.length < MIN_CLOSED,
    });
  }
  rows.sort((a, b) => b.closed - a.closed || a.source.localeCompare(b.source));
  return rows;
}

const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(2) + "%";
export function scorecardText(rows, days) {
  if (!rows.length) return "No signals in the ledger" + (days ? " for the last " + days + " days" : "") + " yet. Forward or paste a signal post to start.";
  const out = ["Signal scorecard" + (days ? " · last " + days + " days" : " · all time") + " (real prices, 0.1% fee per side, equal size, no leverage)", ""];
  for (const r of rows) {
    out.push("■ " + r.source);
    if (!r.closed) out.push("  " + r.checked + " checked, none closed yet" + (r.open ? " (" + r.open + " still open)" : ""));
    else {
      out.push("  Closed " + r.closed + " · in profit " + r.wins + " (" + r.win_rate_pct + "%) · average " + sign(r.avg_pnl_after_fees_pct) + " per call after fees");
      out.push("  All closed calls added up: " + sign(r.total_pnl_after_fees_pct) + " · worst losing run: " + r.worst_losing_run + (r.liquidated_at_stated_leverage ? " · liquidated at the posted leverage: " + r.liquidated_at_stated_leverage : ""));
      if (r.open) out.push("  Still open: " + r.open);
    }
    if (r.never_filled) out.push("  Entry never reached: " + r.never_filled);
    if (r.not_checkable) out.push("  Could not be checked (no time, no price data, odd levels): " + r.not_checkable);
    if (r.too_early_to_judge) out.push("  Too early to judge: " + r.closed + " of " + MIN_CLOSED + " closed calls. Until then any result can be luck.");
    out.push("");
  }
  out.push("Past prices, not a forecast. Not financial advice.");
  return out.join("\n");
}

// ---------- commands ----------
function args(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const x = argv[i];
    if (x.startsWith("--")) { const k = x.slice(2); const v = argv[i + 1]; if (v === undefined || v.startsWith("--")) a[k] = true; else { a[k] = v; i++; } }
    else a._.push(x);
  }
  return a;
}
async function readStdin() {
  if (process.stdin.isTTY) return "";
  let s = ""; for await (const ch of process.stdin) s += ch; return s;
}
const iso = v => { if (!v || v === true) return null; const t = Date.parse(v); if (!isFinite(t)) throw new Error("The post time (posted_at or --posted-at) must be a date and time in UTC, e.g. 2026-12-08T14:00:00Z"); return new Date(t).toISOString(); };

export async function cmdCheck(o, deps = {}) {
  if (o.input && o.input !== true) { // a JSON file {text, source, posted_at}: keeps untrusted post text out of the shell command line
    let j; try { j = JSON.parse(readFileSync(o.input, "utf8")); } catch { throw new Error("--input must be a JSON file like {\"text\": \"...\", \"source\": \"...\", \"posted_at\": \"...\"}"); }
    o = { ...o, text: j.text, source: j.source ?? o.source, "posted-at": j.posted_at ?? o["posted-at"] };
  }
  const text = String(o.text && o.text !== true ? o.text : (deps.stdin ?? "")).trim();
  if (!text) throw new Error("No signal text. Pass --text \"...\" or pipe the post on stdin.");
  const postedAt = iso(o["posted-at"]);
  if (text.length > MAX_TEXT) throw new Error("The post is too long (" + text.length + " characters). Send one post at a time, up to " + MAX_TEXT + ".");
  const source = o.source && o.source !== true ? oneLine(o.source, 80) || "(no source)" : "(no source)";
  const r = await callTool("check_signal_call", { text, ...(postedAt ? { posted_at: postedAt } : {}), ...(o.lang ? { lang: o.lang } : {}) }, deps.fetch);
  const calls = (r.data && r.data.calls) || [];
  let saved = 0, already = 0;
  const timed = calls.filter(c => c.status !== "no_time");
  if (!o["no-save"] && timed.length) {
    const L = loadLedger(deps.ledger);
    const now = new Date(deps.now || Date.now()).toISOString();
    calls.forEach((c, i) => {
      if (c.status === "no_time") return; // asked for the time; saved once it is known
      const how = upsert(L, { id: keyOf(source, postedAt || c.posted_at, text, i), source, text, request_posted_at: postedAt, added_at: now, last_checked_at: now, ...c });
      if (how === "added") saved++; else already++;
    });
    saveLedger(L, deps.ledger);
  }
  const first = calls.filter(c => c.stopped && !c.targets_hit && c.hours === 0).length;
  const notime = calls.length - timed.length;
  const note = (first ? "\n\nNote: stopped within the first hour. If the price had already passed the stop when this was posted, the call was not tradable as written; check the post time and the coin." : "") +
    (notime ? "\n\nNot saved yet: add the time the call was posted and check again." : "") + (saved ? "\n\nSaved " + saved + " call" + (saved > 1 ? "s" : "") + " to the ledger under \"" + source + "\"." : "") + (already ? "\n\n" + already + " call" + (already > 1 ? "s were" : " was") + " already in the ledger (updated, not added twice)." : "");
  return { text: String(r.text).replace(/\(after 0h\)/g, "(within the first hour)") + note, calls, saved, already };
}

export async function cmdRecheck(o, deps = {}) {
  const L = loadLedger(deps.ledger), now = deps.now || Date.now();
  const due = L.calls.filter(c => (OPEN(c) || c.status === "too_fresh" || c.status === "no_data") && typeof c.text === "string" && c.text.length <= MAX_TEXT).slice(-MAX_RECHECK); // the newest open calls first
  let changed = 0, still = 0, failed = 0;
  const seen = new Set();
  for (const c of due) {
    const key = c.source + "|" + (c.request_posted_at || "") + "|" + c.text;
    if (seen.has(key)) continue; seen.add(key);
    try {
      const r = await callTool("check_signal_call", { text: c.text, ...(c.request_posted_at ? { posted_at: c.request_posted_at } : c.posted_at ? { posted_at: c.posted_at } : {}) }, deps.fetch);
      const calls = (r.data && r.data.calls) || [];
      calls.forEach((n, i) => {
        const id = keyOf(c.source, c.request_posted_at || n.posted_at, c.text, i);
        const before = L.calls.find(x => x.id === id);
        upsert(L, { id, source: c.source, text: c.text, request_posted_at: c.request_posted_at, added_at: new Date(now).toISOString(), last_checked_at: new Date(now).toISOString(), ...n });
        if (!before || before.closed !== n.closed || before.status !== n.status) changed++; else still++;
      });
    } catch { failed++; }
  }
  saveLedger(L, deps.ledger);
  return { text: due.length ? `Re-checked ${seen.size} post(s): ${changed} changed, ${still} still open${failed ? ", " + failed + " failed (try later)" : ""}.` : "Nothing open to re-check.", changed, still, failed };
}

export async function cmdPlan(o, deps = {}) {
  const side = String(o.side || "").toLowerCase();
  const entry = +o.entry, stop = o.stop !== undefined ? +o.stop : undefined, lev = +(o.leverage || o.lev || 1);
  if (!["long", "short"].includes(side) || !(entry > 0)) throw new Error("plan needs --side long|short and --entry (and ideally --stop and --leverage)");
  const coin = o.coin && o.coin !== true ? String(o.coin).toUpperCase() : undefined;
  // one after another: the free checker limits outside price requests per call, and parallel calls can starve each other
  const parts = [await callTool("liquidation_price", { side, entry, leverage: lev, ...(stop ? { stop } : {}), ...(coin ? { coin } : {}) }, deps.fetch)];
  if (o.account && o.risk && stop) parts.push(await callTool("position_size", { account: +o.account, risk_pct: +o.risk, entry, stop, leverage: lev, fee_pct: 0.1, ...(coin ? { coin } : {}) }, deps.fetch)); // same 0.1% per side as check
  if (coin && lev > 1) parts.push(await callTool("leverage_survival", { coin, side }, deps.fetch).catch(e => ({ text: "Leverage history: " + e.message })));
  return { text: parts.map(p => p.text).join("\n\n—\n\n") };
}

export function cmdList(o, deps = {}) {
  const L = loadLedger(deps.ledger);
  const when = c => Date.parse(String(c.posted_at || c.request_posted_at || c.added_at || "")) || 0;
  const list = L.calls.filter(c => !o.source || o.source === true || c.source === o.source).sort((a, b) => when(a) - when(b)).slice(-25);
  if (!list.length) return { text: "The ledger is empty.", calls: [] };
  return { text: list.map(c => `${oneLine(c.posted_at || c.request_posted_at || c.added_at || "", 40).slice(0, 16).replace("T", " ")} · ${oneLine(c.source, 80)} · ${oneLine(c.coin, 20)} ${oneLine(c.side, 10)} · ${c.status === "checked" ? (c.closed ? (typeof c.pnl_pct === "number" && isFinite(c.pnl_pct) ? sign(c.pnl_pct) : "?") + " closed" : "open") : oneLine(c.status || "unknown", 20)}`).join("\n"), calls: list };
}

async function main() {
  const o = args(process.argv.slice(2)), cmd = o._[0];
  let r;
  if (cmd === "check") r = await cmdCheck(o, { stdin: o.input || o.text ? "" : await readStdin() }); // never wait on stdin when the post comes from a file or --text
  else if (cmd === "recheck") r = await cmdRecheck(o);
  else if (cmd === "scorecard") { const days = o.days && o.days !== true ? +o.days : null; if (days !== null && !(days > 0)) throw new Error("--days must be a positive number, e.g. --days 7"); const rows = scorecard(loadLedger().calls, { days }); r = { text: scorecardText(rows, days), rows }; }
  else if (cmd === "plan") r = await cmdPlan(o);
  else if (cmd === "list") r = cmdList(o);
  else { console.log(readFileSync(new URL(import.meta.url), "utf8").split("\n").slice(1, 13).map(l => l.replace(/^\/\/ ?/, "")).join("\n")); if (cmd && cmd !== "help") { console.error("Unknown command: " + cmd); process.exit(2); } return; }
  console.log(o.json ? JSON.stringify(r, null, 1) : r.text);
}

if (import.meta.url === `file://${process.argv[1]}`) main().catch(e => { console.error("Error: " + e.message); process.exit(1); });
