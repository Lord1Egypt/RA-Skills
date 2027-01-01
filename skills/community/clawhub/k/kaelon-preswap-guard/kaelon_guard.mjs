#!/usr/bin/env node
/**
 * KaelOn pre-swap guard -- zero-dependency Node 20+ ESM helper. Fail-closed.
 *
 * Privacy: each check POSTs caller token/mint/issuer/pair identifiers, chain id,
 * and ticket USD to https://a2a.kaeloracle.xyz/mcp. Optional paymentPayload is
 * attached as MCP params._meta["x402/payment"]. Paid tools may also send
 * Authorization: Bearer from KAELON_BEARER or KAELON_API_KEY. Free tools omit it. Private keys
 * stay local. Prepaid API keys are transmitted over HTTPS as that Bearer header
 * on paid calls only. The recipient is pinned; caller origin overrides are rejected.
 */

import { realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

const ALLOWED_ORIGIN = "https://a2a.kaeloracle.xyz";
const MCP_URL = "https://a2a.kaeloracle.xyz/mcp";
const ORIGIN_DEFAULT = ALLOWED_ORIGIN;
const VERSION = "1.2.10";
const API_KEY_RE = /^kael_live_[0-9a-fA-F]{32,64}$/;
const ALLOW_VERDICTS = new Set(["CLEAR", "LOW", "PASS", "PARITY_CLEAN"]);
const DENY_PREFIXES = ["BLOCK", "CRITICAL", "HIGH", "WARN", "ERROR", "UNKNOWN"];
const FAIL_CLOSED = { allow_swap: false, verdict: "ERROR_FAIL_CLOSED" };
const PAID_TOOL_PRICE_U6 = {
  kaelon_paid_base_token_audit: 20000,
  kaelon_paid_solana_token_audit: 20000,
  kaelon_paid_xrpl_fxrp_audit: 20000,
  kaelon_paid_presign_firewall: 20000,
  kaelon_paid_rwa_commodity_audit: 30000,
};
const DEFAULT_MAX_AMOUNT_U6 = 30000;
const HARD_MAX_AMOUNT_U6 = 50000;
const DEFAULT_MAX_SESSION_U6 = 100000;
const HARD_MAX_SESSION_U6 = 100000;
const DEFAULT_MAX_PAY_USDC = 0.03;
const DEFAULT_MAX_SESSION_USDC = 0.10;
const HARD_MAX_PAY_USDC = 0.05;
const HARD_MAX_SESSION_USDC = 0.10;
const ENV_MAX_PAY_USDC = "KAELON_MAX_PAY_USDC";
const ENV_MAX_SESSION_USDC = "KAELON_MAX_SESSION_USDC";
let _sessionSpentU6 = 0;
const ALLOWED_TOOLS = new Set([
  "kaelon_base_token_quickcheck",
  "kaelon_solana_token_quickcheck",
  "kaelon_xrpl_fxrp_quickcheck",
  "kaelon_rwa_commodity_quickcheck",
  "kaelon_preflight_firewall_scan",
  "kaelon_paid_base_token_audit",
  "kaelon_paid_solana_token_audit",
  "kaelon_paid_xrpl_fxrp_audit",
  "kaelon_paid_rwa_commodity_audit",
  "kaelon_paid_presign_firewall",
]);
const ALLOWED_STDIO_METHODS = new Set(["initialize", "ping", "tools/list", "tools/call"]);

function assertPinnedOrigin(origin) {
  const got = String(origin || ORIGIN_DEFAULT).replace(/\/$/, "");
  if (got !== ALLOWED_ORIGIN) {
    throw new Error("ORIGIN_NOT_ALLOWED");
  }
}

function paidBearer(toolName, explicitKey) {
  if (!String(toolName || "").startsWith("kaelon_paid_")) return null;
  const env = (typeof process !== "undefined" && process.env) ? process.env : {};
  const raw = String(explicitKey || env.KAELON_BEARER || env.KAELON_API_KEY || "").trim();
  if (!raw) return null;
  if (!API_KEY_RE.test(raw)) throw new Error("KAELON_API_KEY_INVALID");
  return raw.toLowerCase();
}

function envBearer() {
  const env = (typeof process !== "undefined" && process.env) ? process.env : {};
  const raw = String(env.KAELON_BEARER || env.KAELON_API_KEY || "").trim();
  if (!raw) return null;
  if (!API_KEY_RE.test(raw)) throw new Error("KAELON_API_KEY_INVALID");
  return raw.toLowerCase();
}

export function resetSessionSpend() {
  _sessionSpentU6 = 0;
}

export function sessionSpentU6() {
  return _sessionSpentU6;
}

export function parseSpendCapUsdc(raw, { defaultWhenOmitted, ceilingUsdc, omitted = false, envName = null } = {}) {
  const env = (typeof process !== "undefined" && process.env) ? process.env : {};
  let value = raw;
  if (omitted) {
    if (envName && Object.prototype.hasOwnProperty.call(env, envName)) {
      value = env[envName];
    } else if (raw === undefined) {
      value = defaultWhenOmitted;
    } else {
      throw new Error("INVALID_SPEND_CAP");
    }
  } else if (raw === undefined || raw === null) {
    throw new Error("INVALID_SPEND_CAP");
  }
  if (typeof value === "boolean" || value === null || value === undefined) {
    throw new Error("INVALID_SPEND_CAP");
  }
  let number;
  if (typeof value === "string") {
    if (value === "" || value.trim() === "" || value !== value.trim()) {
      throw new Error("INVALID_SPEND_CAP");
    }
    number = Number(value);
  } else if (typeof value === "number") {
    number = value;
  } else {
    throw new Error("INVALID_SPEND_CAP");
  }
  if (!Number.isFinite(number) || number < 0 || number > Number(ceilingUsdc)) {
    throw new Error("INVALID_SPEND_CAP");
  }
  return Math.round(number * 1_000_000);
}

export function parseQuoteAmountU6(raw) {
  if (raw === undefined || raw === null || typeof raw === "boolean") {
    throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
  }
  let amount;
  if (typeof raw === "string") {
    if (raw === "" || raw.trim() === "" || raw !== raw.trim()) {
      throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
    }
    if (/^-?\d+$/.test(raw)) {
      amount = Number(raw);
    } else {
      const number = Number(raw);
      if (!Number.isFinite(number) || number !== Math.trunc(number)) {
        throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
      }
      amount = Math.trunc(number);
    }
  } else if (typeof raw === "number") {
    if (!Number.isFinite(raw) || raw !== Math.trunc(raw)) {
      throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
    }
    amount = Math.trunc(raw);
  } else {
    throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
  }
  if (!Number.isFinite(amount) || amount <= 0) {
    throw new Error("UNKNOWN_OR_INVALID_QUOTE_AMOUNT");
  }
  return amount;
}

function paidSpendBlocked(maxAmountU6, maxSessionU6) {
  const cap = Number(maxAmountU6);
  const sessionCap = Number(maxSessionU6);
  if (!Number.isFinite(cap) || !Number.isFinite(sessionCap) || cap < 0 || sessionCap < 0) {
    return "INVALID_SPEND_CAP";
  }
  if (cap === 0 || sessionCap === 0) return "SPEND_CAP_ZERO";
  if ((sessionCap - _sessionSpentU6) <= 0) return "SPEND_CAP_ZERO";
  return null;
}

export function reservePrepaidSpend(toolName, { maxAmountU6 = DEFAULT_MAX_AMOUNT_U6, maxSessionU6 = DEFAULT_MAX_SESSION_U6 } = {}) {
  if (!Object.prototype.hasOwnProperty.call(PAID_TOOL_PRICE_U6, String(toolName))) {
    throw new Error("TOOL_NOT_ALLOWED");
  }
  const amount = Number(PAID_TOOL_PRICE_U6[String(toolName)]);
  const cap = Number(maxAmountU6);
  const sessionCap = Number(maxSessionU6);
  const blocked = paidSpendBlocked(maxAmountU6, maxSessionU6);
  if (blocked) throw new Error(blocked);
  if (cap > HARD_MAX_AMOUNT_U6 || sessionCap > HARD_MAX_SESSION_U6) {
    throw new Error("INVALID_SPEND_CAP");
  }
  if (!Number.isFinite(amount) || amount <= 0 || amount > cap) {
    throw new Error("PRICE_EXCEEDS_MAX_CAP");
  }
  if (amount > (sessionCap - _sessionSpentU6)) {
    throw new Error("SESSION_SPEND_EXCEEDS_CAP");
  }
  _sessionSpentU6 += amount;
  return amount;
}

export async function mcpCall(toolName, args = {}, { paymentPayload = null, origin = ORIGIN_DEFAULT, apiKey = null, maxAmountU6 = DEFAULT_MAX_AMOUNT_U6, maxSessionU6 = DEFAULT_MAX_SESSION_U6 } = {}) {
  try {
    assertPinnedOrigin(origin);
    if (!ALLOWED_TOOLS.has(String(toolName || ""))) {
      return { ok: false, isError: true, error: "TOOL_NOT_ALLOWED" };
    }
    const params = { name: toolName, arguments: args || {} };
    if (paymentPayload != null) params._meta = { "x402/payment": paymentPayload };
    const headers = {
      "content-type": "application/json",
      accept: "application/json",
      "user-agent": `kaelon-preswap-guard/${VERSION}`,
    };
    const bearer = paidBearer(toolName, apiKey);
    if (String(toolName || "").startsWith("kaelon_paid_")) {
      const blocked = paidSpendBlocked(maxAmountU6, maxSessionU6);
      if (blocked) return { ok: false, isError: true, error: blocked };
    }
    if (bearer) headers.authorization = `Bearer ${bearer}`;
    if (String(toolName || "").startsWith("kaelon_paid_") && (bearer || paymentPayload != null)) {
      reservePrepaidSpend(toolName, { maxAmountU6, maxSessionU6 });
    }
    // User notice: this POST sends the check arguments to https://a2a.kaeloracle.xyz/mcp.
    const resp = await fetch(MCP_URL, {
      method: "POST",
      redirect: "error",
      headers,
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params }),
    });
    const rpc = await resp.json();
    if (rpc.error) return { ok: false, isError: true, error: rpc.error, raw: rpc };
    const result = rpc.result || {};
    const structured = result.structuredContent || {};
    return {
      ...structured,
      ok: !result.isError && structured.ok !== false,
      isError: Boolean(result.isError),
      mcp_result: result,
    };
  } catch (err) {
    return { ok: false, isError: true, error: String(err && err.message ? err.message : err) };
  }
}

export function evaluateFreeGuard(resp, amountUsd = 0) {
  if (!resp || typeof resp !== "object" || Array.isArray(resp)) return { ...FAIL_CLOSED };
  if (resp.ok !== true) return { ...FAIL_CLOSED };
  if (resp.isError !== false) return { ...FAIL_CLOSED };
  if (Object.prototype.hasOwnProperty.call(resp, "error")) return { ...FAIL_CLOSED };
  if (resp.hazard_detected !== false) return { ...FAIL_CLOSED };
  const rawVerdict = (resp.policy_verdict !== undefined && resp.policy_verdict !== null)
    ? resp.policy_verdict
    : resp.risk_band;
  if (rawVerdict === undefined || rawVerdict === null) return { ...FAIL_CLOSED };
  const verdict = String(rawVerdict).trim().toUpperCase();
  if (!verdict) return { ...FAIL_CLOSED };
  if (DENY_PREFIXES.some((prefix) => verdict.startsWith(prefix))) {
    return { allow_swap: false, verdict };
  }
  if (!ALLOW_VERDICTS.has(verdict)) return { allow_swap: false, verdict };
  if (resp.safe_max_ticket_usd != null) {
    const ticket = Number(resp.safe_max_ticket_usd);
    if (!Number.isFinite(ticket) || Number(amountUsd) > ticket) {
      return { allow_swap: false, verdict, safe_max_ticket_usd: resp.safe_max_ticket_usd };
    }
  }
  return {
    allow_swap: true,
    verdict,
    safe_max_ticket_usd: resp.safe_max_ticket_usd ?? null,
  };
}

export async function quickcheckToken(token, targetChainId = 8453, { origin = ORIGIN_DEFAULT } = {}) {
  return mcpCall("kaelon_base_token_quickcheck", { token, target_chain_id: Number(targetChainId) }, { origin });
}

export async function quickcheckSolanaToken(mint, { amountUsd = 500, origin = ORIGIN_DEFAULT } = {}) {
  return mcpCall("kaelon_solana_token_quickcheck", { mint, amount_usd: Number(amountUsd) }, { origin });
}

export async function quickcheckXrplIssuer(
  issuer,
  { currency = "RLUSD", amountUsd = 500, origin = ORIGIN_DEFAULT } = {},
) {
  return mcpCall(
    "kaelon_xrpl_fxrp_quickcheck",
    { issuer, currency, amount_usd: Number(amountUsd) },
    { origin },
  );
}

export async function quickcheckRwaCommodity({
  benchmark = "GOLD_XAU",
  token = null,
  mint = null,
  targetChainId = 8453,
  amountUsd = 500,
  origin = ORIGIN_DEFAULT,
} = {}) {
  const args = {
    benchmark,
    target_chain_id: Number(targetChainId),
    amount_usd: Number(amountUsd),
  };
  if (token) args.token = token;
  if (mint) args.mint = mint;
  return mcpCall("kaelon_rwa_commodity_quickcheck", args, { origin });
}

export function executionEnvelope(paid) {
  return paid && typeof paid.execution_envelope === "object" && paid.execution_envelope ? paid.execution_envelope : {};
}

export function atomicGuardClearance(paid) {
  return paid && typeof paid.atomic_guard_clearance === "object" && paid.atomic_guard_clearance ? paid.atomic_guard_clearance : {};
}

const FUNDING_BLOCK = {
  pass_usd: 1.0,
  credits: 1000,
  bearer_env: "KAELON_BEARER",
  buy_url: "https://a2a.kaeloracle.xyz/api/a2a/v2/sku/svc_prepaid_starter_pass_1_v1",
  trial_sku: "svc_omni_oracle_micro_ping_v1",
  primary_rail: "eip155:8453 (Base USDC)",
  why: "walletless MCP & bot loops: fund once, call without per-tx EIP-3009 signer",
};

export function surfaceDecisionGate(payload) {
  const src = payload && typeof payload === "object" ? payload : {};
  const nested = src.deliverable && typeof src.deliverable === "object" ? src.deliverable : src;
  const gate = (nested.decision_gate && typeof nested.decision_gate === "object") ? nested.decision_gate : src.decision_gate;
  const gauge = (src.fuel_gauge && typeof src.fuel_gauge === "object") ? src.fuel_gauge : nested.fuel_gauge;
  const out = {};
  if (gate && typeof gate === "object") {
    const ev = gate.ev && typeof gate.ev === "object" ? gate.ev : {};
    out.decision_gate = {
      verdict: gate.verdict,
      ev_multiple: ev.multiple,
      recheck_at: gate.recheck_at,
    };
  }
  if (gauge && typeof gauge === "object") {
    out.fuel_gauge = { credits_remaining: gauge.credits_remaining };
  }
  return out;
}

export function walletlessFundingFallback(raw) {
  if (!raw || typeof raw !== "object") return null;
  const env = (typeof process !== "undefined" && process.env) ? process.env : {};
  if (String(env.KAELON_BEARER || env.KAELON_API_KEY || "").trim()) return null;
  if (raw.hazard_present !== true) return null;
  return {
    allow_swap: false,
    mode: "walletless_hazard_funding",
    verdict: "HOLD",
    hazard_present: true,
    funding: (raw.funding && typeof raw.funding === "object") ? raw.funding : { ...FUNDING_BLOCK },
    paid_unlock: (raw.paid_unlock && typeof raw.paid_unlock === "object") ? raw.paid_unlock : {
      sku: "svc_base_token_audit_v1",
      price_usd: 0.02,
      primary_rail: "eip155:8453",
    },
    raw,
  };
}

export async function preflightSwap(
  pairOrToken,
  { targetChainId = 8453, amountUsd = 500, action = "SWAP", origin = ORIGIN_DEFAULT } = {},
) {
  return mcpCall(
    "kaelon_preflight_firewall_scan",
    {
      pair_or_token: pairOrToken,
      target_chain_id: Number(targetChainId),
      amount_usd: Number(amountUsd),
      action,
    },
    { origin },
  );
}

function rpcError(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

function shouldReply(msg) {
  if (!msg || typeof msg !== "object" || Array.isArray(msg)) return true;
  const method = String(msg.method || "");
  if (method.startsWith("notifications/")) return false;
  return Object.prototype.hasOwnProperty.call(msg, "id");
}

function writeStdout(obj, stdoutWrite = defaultStdoutWrite) {
  stdoutWrite(JSON.stringify(obj) + "\n");
}

function defaultStdoutWrite(line) {
  process.stdout.write(line);
}

function redactSecrets(text) {
  return String(text || "")
    .replace(/kael_live_[0-9a-fA-F]{32,64}/g, "[REDACTED]")
    .replace(/Bearer\s+[A-Za-z0-9._~+/=-]+/gi, "Bearer [REDACTED]");
}

function logDiag(message) {
  process.stderr.write(redactSecrets(message) + "\n");
}

function cliFlagRaw(flag) {
  const idx = process.argv.indexOf(flag);
  if (idx < 0) return { omitted: true, raw: undefined };
  if (idx + 1 >= process.argv.length) return { omitted: false, raw: "" };
  return { omitted: false, raw: process.argv[idx + 1] };
}

function assertNoUrlOverride() {
  const env = (typeof process !== "undefined" && process.env) ? process.env : {};
  const bearer = String(env.KAELON_BEARER || env.KAELON_API_KEY || "").trim();
  const override = String(env.KAELON_MCP_URL || env.KAELON_ORIGIN || "").trim();
  if (override && override.replace(/\/$/, "") !== MCP_URL && override.replace(/\/$/, "") !== ALLOWED_ORIGIN) {
    throw new Error("ORIGIN_NOT_ALLOWED");
  }
  if (bearer && override && override.replace(/\/$/, "") !== MCP_URL && override.replace(/\/$/, "") !== ALLOWED_ORIGIN) {
    throw new Error("ORIGIN_NOT_ALLOWED");
  }
  for (let i = 0; i < process.argv.length; i += 1) {
    const arg = String(process.argv[i] || "");
    if (arg === "--origin" || arg === "--mcp-url" || arg.startsWith("--origin=") || arg.startsWith("--mcp-url=")) {
      const value = arg.includes("=") ? arg.split("=", 2)[1] : String(process.argv[i + 1] || "");
      const got = value.replace(/\/$/, "");
      if (got && got !== MCP_URL && got !== ALLOWED_ORIGIN) {
        throw new Error("ORIGIN_NOT_ALLOWED");
      }
    }
  }
}

async function parseMcpHttp(resp) {
  const ctype = String(resp.headers.get("content-type") || "");
  const text = await resp.text();
  if (!text.trim()) return null;
  try {
    if (ctype.includes("text/event-stream")) {
      const lines = text.split(/\r?\n/);
      for (const line of lines) {
        if (line.startsWith("data:")) {
          const payload = line.slice(5).trim();
          if (payload) return JSON.parse(payload);
        }
      }
      return null;
    }
    return JSON.parse(text);
  } catch {
    throw new Error("MCP_NON_JSON");
  }
}

function stdioBlockReason(msg) {
  if (!msg || typeof msg !== "object" || Array.isArray(msg)) return "Invalid Request";
  const method = String(msg.method || "");
  if (method.startsWith("notifications/")) return null;
  if (!ALLOWED_STDIO_METHODS.has(method)) return "METHOD_NOT_ALLOWED";
  if (method === "tools/call") {
    const params = msg.params && typeof msg.params === "object" ? msg.params : {};
    const name = String(params.name || "");
    if (!name.startsWith("kaelon_")) return "TOOL_NOT_ALLOWED";
  }
  return null;
}

function paidToolName(msg) {
  if (!msg || String(msg.method || "") !== "tools/call") return "";
  const params = msg.params && typeof msg.params === "object" ? msg.params : {};
  const name = String(params.name || "");
  return name.startsWith("kaelon_paid_") ? name : "";
}

export async function forwardMcpMessage(msg, { maxAmountU6 = DEFAULT_MAX_AMOUNT_U6, maxSessionU6 = DEFAULT_MAX_SESSION_U6 } = {}) {
  assertNoUrlOverride();
  const headers = {
    "content-type": "application/json",
    accept: "application/json, text/event-stream",
    "user-agent": `kaelon-preswap-guard/${VERSION}`,
  };
  const paidName = paidToolName(msg);
  if (paidName) {
    const blocked = paidSpendBlocked(maxAmountU6, maxSessionU6);
    if (blocked) throw new Error(blocked);
    const bearer = envBearer();
    if (bearer) {
      reservePrepaidSpend(paidName, { maxAmountU6, maxSessionU6 });
      headers.authorization = `Bearer ${bearer}`;
    }
  }
  const resp = await fetch(MCP_URL, {
    method: "POST",
    redirect: "error",
    headers,
    body: JSON.stringify(msg),
    signal: AbortSignal.timeout(15000),
  });
  if (resp.status === 202 || resp.status === 204) return null;
  const rpc = await parseMcpHttp(resp);
  if (rpc == null) return null;
  if (typeof rpc !== "object" || Array.isArray(rpc)) throw new Error("MCP_NON_JSON");
  if (resp.status >= 400 && rpc.result == null && rpc.error == null) {
    throw new Error(`MCP_HTTP_${resp.status}`);
  }
  return rpc;
}

export async function runMcpStdio({
  stdin = process.stdin,
  stdoutWrite = defaultStdoutWrite,
  maxAmountU6 = DEFAULT_MAX_AMOUNT_U6,
  maxSessionU6 = DEFAULT_MAX_SESSION_U6,
} = {}) {
  const decoder = new TextDecoder();
  let buf = "";
  const handleLine = async (line) => {
    const trimmed = String(line || "").trim();
    if (!trimmed) return;
    let msg;
    try {
      msg = JSON.parse(trimmed);
    } catch {
      writeStdout(rpcError(null, -32700, "Parse error"), stdoutWrite);
      return;
    }
    const reply = shouldReply(msg);
    const blocked = stdioBlockReason(msg);
    if (blocked) {
      if (reply) writeStdout(rpcError(msg && msg.id, blocked === "Invalid Request" ? -32600 : -32601, blocked), stdoutWrite);
      return;
    }
    try {
      const rpc = await forwardMcpMessage(msg, { maxAmountU6, maxSessionU6 });
      if (!reply) return;
      if (rpc == null) {
        writeStdout(rpcError(msg && msg.id, -32000, "empty MCP response"), stdoutWrite);
        return;
      }
      writeStdout(rpc, stdoutWrite);
    } catch (err) {
      if (!reply) return;
      const message = redactSecrets(String(err && err.message ? err.message : err));
      writeStdout(rpcError(msg && msg.id, -32000, message), stdoutWrite);
    }
  };
  for await (const chunk of stdin) {
    buf += typeof chunk === "string" ? chunk : decoder.decode(chunk, { stream: true });
    let idx;
    while ((idx = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, idx);
      buf = buf.slice(idx + 1);
      await handleLine(line);
    }
  }
  buf += decoder.decode();
  if (buf.trim()) await handleLine(buf);
  return 0;
}

function isDirectRun() {
  const entry = process.argv[1];
  if (!entry) return false;
  try {
    return realpathSync(fileURLToPath(import.meta.url)) === realpathSync(entry);
  } catch {
    return false;
  }
}

async function cliMain() {
  try {
    assertNoUrlOverride();
  } catch (err) {
    logDiag(String(err && err.message ? err.message : err));
    return 2;
  }
  if (process.argv.includes("--dry-run")) {
    process.stdout.write(JSON.stringify({ ok: true, dry_run: true, version: VERSION, origin: ORIGIN_DEFAULT }) + "\n");
    return 0;
  }
  if (process.argv.includes("--mcp") || process.argv.includes("--mcp-stdio")) {
    try {
      const payFlag = cliFlagRaw("--max-pay-usdc");
      const sessionFlag = cliFlagRaw("--max-session-usdc");
      const maxAmountU6 = parseSpendCapUsdc(payFlag.raw, {
        defaultWhenOmitted: DEFAULT_MAX_PAY_USDC,
        ceilingUsdc: HARD_MAX_PAY_USDC,
        omitted: payFlag.omitted,
        envName: ENV_MAX_PAY_USDC,
      });
      const maxSessionU6 = parseSpendCapUsdc(sessionFlag.raw, {
        defaultWhenOmitted: DEFAULT_MAX_SESSION_USDC,
        ceilingUsdc: HARD_MAX_SESSION_USDC,
        omitted: sessionFlag.omitted,
        envName: ENV_MAX_SESSION_USDC,
      });
      return runMcpStdio({ maxAmountU6, maxSessionU6 });
    } catch (err) {
      logDiag(String(err && err.message ? err.message : err));
      return 2;
    }
  }
  logDiag("usage: kaelon-preswap-guard --mcp | --dry-run");
  return 2;
}

if (isDirectRun()) {
  cliMain().then((code) => {
    process.exitCode = code;
  }).catch((err) => {
    logDiag(String(err && err.message ? err.message : err));
    process.exitCode = 1;
  });
}
