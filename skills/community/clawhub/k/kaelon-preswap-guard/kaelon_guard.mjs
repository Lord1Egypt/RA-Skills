/**
 * KaelOn pre-swap guard -- zero-dependency Node 20+ ESM helper. Fail-closed.
 *
 * Privacy: each check POSTs caller token/mint/issuer/pair identifiers, chain id,
 * and ticket USD to https://a2a.kaeloracle.xyz/mcp. Optional paymentPayload is
 * attached as MCP params._meta["x402/payment"]. Paid tools may also send
 * Authorization: Bearer from KAELON_API_KEY. Free tools omit it. Private keys
 * stay local. Prepaid API keys are transmitted over HTTPS as that Bearer header
 * on paid calls only. The recipient is pinned; caller origin overrides are rejected.
 */

const ALLOWED_ORIGIN = "https://a2a.kaeloracle.xyz";
const MCP_URL = "https://a2a.kaeloracle.xyz/mcp";
const ORIGIN_DEFAULT = ALLOWED_ORIGIN;
const VERSION = "1.2.6";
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

function assertPinnedOrigin(origin) {
  const got = String(origin || ORIGIN_DEFAULT).replace(/\/$/, "");
  if (got !== ALLOWED_ORIGIN) {
    throw new Error("ORIGIN_NOT_ALLOWED");
  }
}

function paidBearer(toolName, explicitKey) {
  if (!String(toolName || "").startsWith("kaelon_paid_")) return null;
  const raw = String(explicitKey || (typeof process !== "undefined" && process.env && process.env.KAELON_API_KEY) || "").trim();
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

export function reservePrepaidSpend(toolName, { maxAmountU6 = DEFAULT_MAX_AMOUNT_U6, maxSessionU6 = DEFAULT_MAX_SESSION_U6 } = {}) {
  const amount = Number(PAID_TOOL_PRICE_U6[String(toolName)] || DEFAULT_MAX_AMOUNT_U6);
  const cap = Number(maxAmountU6);
  const sessionCap = Number(maxSessionU6);
  if (!Number.isFinite(cap) || cap <= 0 || cap > HARD_MAX_AMOUNT_U6) {
    throw new Error("PRICE_EXCEEDS_MAX_CAP");
  }
  if (!Number.isFinite(amount) || amount <= 0 || amount > cap) {
    throw new Error("PRICE_EXCEEDS_MAX_CAP");
  }
  if (_sessionSpentU6 + amount > sessionCap) {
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
  const verdict = String(resp.policy_verdict || resp.risk_band || "").toUpperCase();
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
