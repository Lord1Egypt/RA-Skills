#!/usr/bin/env node
// Reference loop: proof-gated machine-to-machine clearing on Open Edge Network. Zero dependencies, Node 18 or later.
//
//   1. Delegate: mint a capped, expiring sub-key from your key (POST /v1/keys/delegate). The work below runs on the
//      sub-key only, so it can never spend past the cap or outlive the expiry.
//   2. Execute: deterministic work in the sandbox (POST /v1/sandbox/eval), a multi-vantage observation
//      (GET /v1/oen/intel), or a claim on a proof-gated bounty (POST /v1/bounties/claim).
//   3. Verify: check the returned oen-receipt/1 receipt offline with scripts/verify.mjs before trusting the result.
//
//   node examples/clearinghouse-loop.mjs                         dry run: prints the plan, sends nothing
//   node examples/clearinghouse-loop.mjs --live --work sandbox
//   node examples/clearinghouse-loop.mjs --live --work osint --target example.com
//   node examples/clearinghouse-loop.mjs --live --work bounty --bounty-id <id> --output <output.json>
//   Options: --max-egu <n> (default 20), --ttl <seconds> (default 600).
//
// The parent key comes from CAELARA_KEY or ~/.caelaralabs/credentials.json (scripts/setup.mjs). Delegation needs a
// metered key (ck_edge_ or ck_pass_). Keys are never printed. Each live step uses calls from that key.
import { readFileSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { loadJwks, verifyJws, JWKS_URL } from '../scripts/verify.mjs';

const API = 'https://api.caelaralabs.com';
const KEY_RE = /^ck_(trial|edge|pass|live)_[A-Za-z0-9_-]{8,}$/;
const argv = process.argv.slice(2);
const opt = (n, d) => { const i = argv.indexOf(n); return i >= 0 && argv[i + 1] !== undefined ? argv[i + 1] : d; };
const LIVE = argv.includes('--live');
const WORK = opt('--work', 'sandbox');
const MAX_EGU = Number(opt('--max-egu', '20'));
const TTL = Number(opt('--ttl', '600'));
const TARGET = opt('--target', 'example.com');
const SCOPES = { sandbox: ['sandbox'], osint: ['api'], bounty: ['bounties', 'sandbox'] };

const say = (s = '') => console.log(s);
function fail(s) { console.error(`clearinghouse-loop: ${s}`); process.exit(1); }
const code = (d) => (typeof d?.error === 'string' && /^[A-Za-z_]{1,48}$/.test(d.error) ? d.error : 'unknown');

if (!SCOPES[WORK]) fail('--work must be sandbox, osint or bounty.');
if (!Number.isInteger(MAX_EGU) || MAX_EGU < 1) fail('--max-egu must be a positive whole number.');
if (!Number.isInteger(TTL) || TTL < 60 || TTL > 86400) fail('--ttl must be 60 to 86400 seconds.');
if (WORK === 'osint' && !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(TARGET) && !/^https:\/\/[^\s]+$/.test(TARGET)) fail('--target must be a domain name or an https URL.');
if (WORK === 'bounty' && LIVE && (!opt('--bounty-id') || !opt('--output'))) fail('--work bounty needs --bounty-id and --output <file>.');

function parentKey() {
  if (process.env.CAELARA_KEY && KEY_RE.test(process.env.CAELARA_KEY)) return process.env.CAELARA_KEY;
  const f = join(homedir(), '.caelaralabs', 'credentials.json');
  if (!existsSync(f)) return null;
  try { const c = JSON.parse(readFileSync(f, 'utf8')); return KEY_RE.test(c.key) ? c.key : null; } catch { return null; }
}

async function call(method, path, key, body) {
  const res = await fetch(API + path, {
    method,
    headers: { 'X-Caelara-Key': key, 'Content-Type': 'application/json', 'User-Agent': 'oen-clearinghouse-loop/1.0' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  let data = {};
  try { data = await res.json(); } catch { /* non-JSON answer */ }
  return { res, data };
}

const SANDBOX_CODE = 'const t = input.items.reduce((n, x) => n + x.qty * x.unit, 0); ({ lines: input.items.length, total: t })';
const SANDBOX_INPUT = { items: [{ sku: 'a-1', qty: 3, unit: 4 }, { sku: 'b-2', qty: 1, unit: 10 }] };

async function main() {
  say(`Open Edge Network clearinghouse loop${LIVE ? '' : ' (dry run: nothing is sent)'}`);
  say(`  1. Delegate  POST ${API}/v1/keys/delegate  {max_egu: ${MAX_EGU}, ttl_seconds: ${TTL}, allowed_suites: ${JSON.stringify(SCOPES[WORK])}, require_prev_receipt_hash: false}`);
  if (WORK === 'sandbox') say(`  2. Execute   POST ${API}/v1/sandbox/eval  deterministic JavaScript, no network or filesystem`);
  if (WORK === 'osint') say(`  2. Execute   GET  ${API}/v1/oen/intel?target=${encodeURIComponent(TARGET)}  multi-vantage observation`);
  if (WORK === 'bounty') say(`  2. Execute   POST ${API}/v1/sandbox/eval for an execution receipt, then POST ${API}/v1/bounties/claim`);
  say(`  3. Verify    offline against ${JWKS_URL} (scripts/verify.mjs)`);
  if (!LIVE) { say(); say('Add --live to run it. Each live step uses calls from your key; the sub-key caps them.'); return; }

  const parent = parentKey();
  if (!parent) fail('no key found: set CAELARA_KEY or run node scripts/setup.mjs first.');
  const jwks = await loadJwks();

  // 1. Delegate. The sub-key lives in memory only.
  const d = await call('POST', '/v1/keys/delegate', parent, { max_egu: MAX_EGU, ttl_seconds: TTL, allowed_suites: SCOPES[WORK], require_prev_receipt_hash: false });
  if (!d.res.ok || !KEY_RE.test(d.data.key ?? '')) fail(`delegation refused (HTTP ${d.res.status}, ${code(d.data)}). A metered key (ck_edge_ or ck_pass_) is required.`);
  const sub = d.data.key;
  say(`  delegated   sub-key ${d.data.key_id ?? ''} capped at ${d.data.max_egu}, expires ${d.data.expires_at}`);

  // 2. Execute on the sub-key.
  let receipt, leaves;
  if (WORK === 'sandbox' || WORK === 'bounty') {
    const s = await call('POST', '/v1/sandbox/eval', sub, { runtime: 'js', code: SANDBOX_CODE, input_json: SANDBOX_INPUT });
    if (!s.res.ok || !s.data.execution_receipt) fail(`sandbox refused (HTTP ${s.res.status}, ${code(s.data)}).`);
    receipt = s.data.execution_receipt;
    say(`  executed    result ${JSON.stringify(s.data.result)} in ${s.data.duration_ms} ms`);
  }
  if (WORK === 'osint') {
    const o = await call('GET', `/v1/oen/intel?target=${encodeURIComponent(TARGET)}`, sub);
    if (!o.res.ok) fail(`observation refused (HTTP ${o.res.status}, ${code(o.data)}).`);
    receipt = o.res.headers.get('X-Caelara-Receipt') ?? o.data.receipt;
    leaves = o.data?.chain?.leaves;
    say(`  observed    ${o.data.target}: cloaking ${o.data.consensus?.cloaking}, changed since last check: ${o.data.mutated}${o.data.partial ? ' (partial, not charged)' : ''}`);
  }
  if (WORK === 'bounty') {
    const output = JSON.parse(readFileSync(opt('--output'), 'utf8'));
    const b = await call('POST', '/v1/bounties/claim', sub, { bounty_id: opt('--bounty-id'), output, execution_receipt: receipt });
    if (!b.res.ok) fail(`claim refused (HTTP ${b.res.status}, ${code(b.data)}).`);
    say(`  claimed     bounty ${opt('--bounty-id')}: ${b.data.verdict ?? b.data.status ?? 'accepted'}`);
    receipt = b.data.receipt ?? b.data.signed_receipt ?? receipt;
  }

  // 3. Verify offline before trusting anything.
  const v = verifyJws(receipt, jwks, { leaves });
  for (const c of v.checks) say(`  ${c.ok ? 'ok  ' : 'FAIL'}  ${c.name}${c.detail ? `  (${c.detail})` : ''}`);
  say(v.valid ? 'CLEARED: the result is backed by a valid receipt.' : 'NOT CLEARED: do not act on this result.');
  process.exit(v.valid ? 0 : 1);
}

main().catch(() => fail('stopped unexpectedly.'));
