import { test } from "node:test";
import assert from "node:assert";
import { parseQuote, checkCaps, caps } from "./call.mjs";

const headers = new Headers();
test("parseQuote reads EVM amount from body accepts", () => {
  const q = parseQuote(402, headers, JSON.stringify({ accepts: [
    { network: "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp", amount: "5000", payTo: "x" },
    { network: "eip155:8453", amount: "5000", payTo: "0xabc" },
  ]}));
  assert.equal(q.usd, 0.005);
  assert.equal(q.network, "eip155:8453");
});
test("parseQuote refuses unreadable amount", () => {
  assert.throws(() => parseQuote(402, headers, JSON.stringify({ accepts: [{ network: "eip155:8453" }] })), /refusing/);
});
test("parseQuote non-402 is null", () => assert.equal(parseQuote(200, headers, "{}"), null));
test("per-call cap refuses", () => assert.throws(() => checkCaps(0.50, { perCall: 0.10, daily: 1 }, 0), /per-call cap/));
test("daily cap refuses", () => assert.throws(() => checkCaps(0.05, { perCall: 0.10, daily: 1 }, 0.98), /daily cap/));
test("within caps passes", () => checkCaps(0.005, { perCall: 0.10, daily: 1 }, 0.5));
test("caps fail closed on bad env", () => {
  process.env.X402_MAX_PER_CALL_USD = "abc";
  assert.throws(() => caps(), /positive/);
  delete process.env.X402_MAX_PER_CALL_USD;
});
import { spentToday, recordSpend } from "./call.mjs";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
test("ledger: missing is first-run zero, malformed refuses, record accumulates", () => {
  const dir = mkdtempSync(join(tmpdir(), "x402-ledger-"));
  process.env.X402_LEDGER_PATH = join(dir, "spend.json");
  assert.equal(spentToday(), 0);
  recordSpend(0.005); recordSpend(0.005);
  assert.equal(spentToday(), 0.01);
  writeFileSync(process.env.X402_LEDGER_PATH, "not json");
  assert.throws(() => spentToday(), /malformed/);
  writeFileSync(process.env.X402_LEDGER_PATH, JSON.stringify({ date: "x", usd: -1 }));
  assert.throws(() => spentToday(), /invalid/);
  delete process.env.X402_LEDGER_PATH;
});
