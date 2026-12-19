#!/usr/bin/env node
// x402-gateway payer: quote first, enforce caps fail-closed, then pay.
// Usage:
//   node call.mjs --list
//   node call.mjs --quote <tool> '<json-body>'
//   node call.mjs <tool> '<json-body>'
import { readFileSync, writeFileSync, mkdirSync, renameSync, openSync, closeSync, unlinkSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const BASE = process.env.X402_GATEWAY_URL || "https://x402.freeq.one";

export function caps() {
  const perCall = Number(process.env.X402_MAX_PER_CALL_USD ?? "0.10");
  const daily = Number(process.env.X402_MAX_DAILY_USD ?? "1.00");
  if (!Number.isFinite(perCall) || perCall <= 0) throw new Error("X402_MAX_PER_CALL_USD must be a positive number");
  if (!Number.isFinite(daily) || daily <= 0) throw new Error("X402_MAX_DAILY_USD must be a positive number");
  return { perCall, daily };
}

const ledgerPath = () => process.env.X402_LEDGER_PATH || join(homedir(), ".x402-gateway", "spend.json");
export function spentToday(now = new Date()) {
  let raw;
  try { raw = readFileSync(ledgerPath(), "utf8"); }
  catch (e) {
    if (e.code === "ENOENT") return 0; // first run only
    throw new Error(`Spend ledger unreadable (${e.code || e.message}) — refusing to sign`);
  }
  let data;
  try { data = JSON.parse(raw); } catch { throw new Error("Spend ledger malformed — refusing to sign"); }
  if (!data || typeof data.date !== "string" || !Number.isFinite(data.usd) || data.usd < 0)
    throw new Error("Spend ledger invalid — refusing to sign");
  return data.date === now.toISOString().slice(0, 10) ? data.usd : 0;
}
export function recordSpend(usd, now = new Date()) {
  if (!Number.isFinite(usd) || usd < 0) throw new Error("Refusing to record invalid spend amount");
  const p = ledgerPath();
  mkdirSync(dirname(p), { recursive: true });
  const lock = `${p}.lock`;
  let fd = null;
  for (let i = 0; i < 100 && fd === null; i++) {
    try { fd = openSync(lock, "wx"); }
    catch (e) {
      if (e.code !== "EEXIST") throw e;
      try { if (Date.now() - statSync(lock).mtimeMs > 30000) { unlinkSync(lock); continue; } } catch {}
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 50);
    }
  }
  if (fd === null) throw new Error("Spend ledger locked — refusing to sign");
  try {
    const total = spentToday(now) + usd;
    const tmp = `${p}.tmp-${process.pid}`;
    writeFileSync(tmp, JSON.stringify({ date: now.toISOString().slice(0, 10), usd: total }));
    renameSync(tmp, p); // atomic replace
  } finally { closeSync(fd); try { unlinkSync(lock); } catch {} }
}

// Parse a 402 challenge: JSON body {accepts:[...]} or Payment-Required header (base64 JSON).
export function parseQuote(status, headers, bodyText) {
  if (status !== 402) return null;
  let accepts = null;
  try { accepts = JSON.parse(bodyText)?.accepts; } catch {}
  if (!accepts) {
    const h = headers.get("payment-required") || headers.get("x-payment-required");
    if (h) { try { accepts = JSON.parse(Buffer.from(h, "base64").toString("utf8"))?.accepts; } catch {} }
  }
  const evm = (accepts || []).find((a) => String(a.network || "").startsWith("eip155:"));
  if (!evm) throw new Error("402 challenge has no EVM payment option");
  const micro = Number(evm.amount ?? evm.maxAmountRequired);
  if (!Number.isFinite(micro) || micro < 0) throw new Error("402 challenge amount unreadable — refusing to sign");
  return { usd: micro / 1e6, micro, network: evm.network, payTo: evm.payTo };
}

export function checkCaps(quoteUsd, { perCall, daily }, alreadySpent) {
  if (quoteUsd > perCall) throw new Error(`Quote $${quoteUsd} exceeds per-call cap $${perCall} — refusing to sign`);
  if (alreadySpent + quoteUsd > daily) throw new Error(`Quote $${quoteUsd} would exceed daily cap $${daily} (spent $${alreadySpent} today) — refusing to sign`);
}

async function quote(tool, body) {
  const res = await fetch(`${BASE}/tools/${tool}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body ?? {}),
  });
  const text = await res.text();
  if (res.status === 200) return { free: true, result: text }; // free tool, already ran
  const q = parseQuote(res.status, res.headers, text);
  if (!q) throw new Error(`Unexpected ${res.status} from gateway: ${text.slice(0, 300)}`);
  return q;
}

async function main() {
  const [cmd, tool, bodyJson] = process.argv.slice(2);
  if (cmd === "--list") {
    const res = await fetch(`${BASE}/tools`);
    console.log(await res.text());
    return;
  }
  const name = cmd === "--quote" ? tool : cmd;
  const body = JSON.parse((cmd === "--quote" ? bodyJson : tool) || "{}");
  if (!name) { console.error("Usage: node call.mjs [--list|--quote] <tool> '<json>'"); process.exit(2); }

  const q = await quote(name, body);
  if (q.free) { console.log(q.result); return; }
  console.error(`Quote: $${q.usd} USDC on ${q.network} to ${q.payTo}`);
  if (cmd === "--quote") return;

  checkCaps(q.usd, caps(), spentToday());

  const key = process.env.X402_EVM_PRIVATE_KEY;
  if (!key) throw new Error("X402_EVM_PRIVATE_KEY not set — configure it in your agent host secret/environment settings (dedicated low-balance wallet)");
  const { wrapFetchWithPaymentFromConfig } = await import("@x402/fetch");
  const { ExactEvmScheme } = await import("@x402/evm");
  const { privateKeyToAccount } = await import("viem/accounts");
  let signedUsd = null;
  const payFetch = wrapFetchWithPaymentFromConfig(fetch, {
    schemes: [{ network: "eip155:8453", client: new ExactEvmScheme(privateKeyToAccount(key)) }],
    // Re-check the actual requirement being signed against caps (defense in depth).
    paymentRequirementsSelector: (_version, reqs) => {
      const r = reqs.find((x) => String(x.network).startsWith("eip155:")) || reqs[0];
      const micro = Number(r.amount ?? r.maxAmountRequired);
      if (!Number.isFinite(micro) || micro < 0) throw new Error("Payment requirement amount unreadable — refusing to sign");
      if (micro !== q.micro) throw new Error(`Payment requirement changed from quoted ${q.micro} to ${micro} micro-USDC — refusing to sign`);
      signedUsd = micro / 1e6;
      checkCaps(signedUsd, caps(), spentToday());
      return r;
    },
  });
  const res = await payFetch(`${BASE}/tools/${name}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
  });
  const text = await res.text();
  if (res.ok) { if (signedUsd === null) throw new Error("Paid response without a recorded signed amount"); recordSpend(signedUsd); }
  console.log(text);
  if (!res.ok) process.exit(1);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch((e) => { console.error(`Error: ${e.message}`); process.exit(1); });
}
