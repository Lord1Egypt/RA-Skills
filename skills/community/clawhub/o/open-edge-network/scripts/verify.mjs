#!/usr/bin/env node
// Offline verifier for Open Edge Network receipts and Execution Passports. Zero dependencies, Node 18 or later.
//
//   node scripts/verify.mjs --receipt <compact JWS> [--leaves <json array | file>]
//   node scripts/verify.mjs --passport <passport.json>
//   node scripts/verify.mjs --hash <sha256> --body <file>          the body digest of a header receipt
//   node scripts/verify.mjs --hash <root> --leaves <json | file>    a Merkle root against its leaves
//   node scripts/verify.mjs --root <hex> --signature <b64url> --kid <kid>   a header receipt (X-OEN-* headers)
//   node scripts/verify.mjs --self-test
//
// Keys: https://edge.caelaralabs.com/.well-known/jwks.json, or --jwks-file <path> for a fully offline check
// (download the key set once and keep it). Add --json for machine-readable output. Exit 0 valid, 1 invalid, 2 usage.
import { createHash, createPublicKey, generateKeyPairSync, sign as edSign, verify as edVerify } from 'node:crypto';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export const JWKS_URL = 'https://edge.caelaralabs.com/.well-known/jwks.json';
export const RECEIPT_FORMAT = 'oen-receipt/1';
export const PASSPORT_SCHEMA = 'caelara-execution-passport/1';
const HEX64 = /^[0-9a-f]{64}$/;
const JWS_RE = /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const SKEW_SECONDS = 300;

const sha256 = (buf) => createHash('sha256').update(buf).digest();
export const sha256Hex = (v) => createHash('sha256').update(v).digest('hex');
const b64u = (s) => Buffer.from(s, 'base64url');

// Same rule as the network: object keys sorted, no whitespace.
export function canonicalJson(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v);
  if (Array.isArray(v)) return '[' + v.map(canonicalJson).join(',') + ']';
  return '{' + Object.keys(v).sort().map((k) => JSON.stringify(k) + ':' + canonicalJson(v[k])).join(',') + '}';
}

// RFC 6962 section 2.1: leaf SHA-256(0x00 || leaf), node SHA-256(0x01 || left || right), split at the largest power of two below n.
export function merkleRoot(leaves) {
  const hashes = leaves.map((l) => sha256(Buffer.concat([Buffer.from([0]), Buffer.from(String(l), 'utf8')])));
  const mth = (hs) => {
    if (hs.length === 0) return sha256(Buffer.alloc(0));
    if (hs.length === 1) return hs[0];
    let k = 1;
    while (k * 2 < hs.length) k *= 2;
    return sha256(Buffer.concat([Buffer.from([1]), mth(hs.slice(0, k)), mth(hs.slice(k))]));
  };
  return mth(hashes).toString('hex');
}

export async function loadJwks({ file, url = JWKS_URL } = {}) {
  if (file) return JSON.parse(readFileSync(file, 'utf8'));
  const res = await fetch(url, { headers: { Accept: 'application/json' }, signal: AbortSignal.timeout(15000) });
  if (!res.ok) throw new Error(`key set unavailable (HTTP ${res.status})`);
  return res.json();
}

function keyFor(jwks, kid) {
  const jwk = (jwks?.keys ?? []).find((k) => k.kid === kid);
  if (!jwk) return null;
  if (jwk.kty !== 'OKP' || jwk.crv !== 'Ed25519' || typeof jwk.x !== 'string') return null;
  return createPublicKey({ key: { kty: 'OKP', crv: 'Ed25519', x: jwk.x }, format: 'jwk' });
}

// Checks a compact EdDSA JWS: signature, kid, time claims and the format of any root or digest it carries.
export function verifyJws(token, jwks, { now = Math.floor(Date.now() / 1000), leaves } = {}) {
  const checks = [];
  const add = (name, ok, detail = '') => { checks.push({ name, ok, detail }); return ok; };
  if (!add('compact JWS form', typeof token === 'string' && JWS_RE.test(token))) return { valid: false, checks };
  const [h, p, s] = token.split('.');
  let header, claims;
  try { header = JSON.parse(b64u(h).toString('utf8')); claims = JSON.parse(b64u(p).toString('utf8')); } catch {
    add('header and claims decode', false); return { valid: false, checks };
  }
  add('algorithm EdDSA', header.alg === 'EdDSA', String(header.alg));
  const key = keyFor(jwks, header.kid);
  if (add('kid found in the key set (Ed25519)', !!key, String(header.kid))) {
    add('Ed25519 signature', edVerify(null, Buffer.from(`${h}.${p}`, 'ascii'), key, b64u(s)));
  }
  if (claims.iat !== undefined) add('issued-at not in the future', Number.isFinite(claims.iat) && claims.iat <= now + SKEW_SECONDS, new Date(claims.iat * 1000).toISOString());
  if (claims.nbf !== undefined) add('not-before reached', Number.isFinite(claims.nbf) && claims.nbf <= now + SKEW_SECONDS);
  if (claims.exp !== undefined) add('not expired', Number.isFinite(claims.exp) && claims.exp > now - SKEW_SECONDS, new Date(claims.exp * 1000).toISOString());
  if (claims.receipt_format !== undefined) add(`format ${RECEIPT_FORMAT}`, claims.receipt_format === RECEIPT_FORMAT, String(claims.receipt_format));
  for (const f of ['merkle_root', 'observation_sha256', 'target_sha256', 'prev_receipt_hash', 'chain_head']) {
    if (claims[f] !== undefined) add(`${f} is lowercase 64-hex`, HEX64.test(String(claims[f])));
  }
  if (claims.merkle_root !== undefined && claims.sub !== undefined) add('sub matches merkle_root', claims.sub === claims.merkle_root);
  if (leaves) {
    const target = claims.merkle_root ?? claims.sub;
    add('RFC 6962 root rebuilt from leaves', merkleRoot(leaves) === target, `${leaves.length} leaves`);
  }
  return { valid: checks.every((c) => c.ok), kid: header.kid, claims, checks };
}

// Header receipts (X-OEN-Merkle-Root, X-OEN-Signature, X-OEN-Key-Id): Ed25519 over "oen-receipt/1:" + root.
export function verifyHeaderReceipt({ root, signature, kid }, jwks, { leaves, bodyHash } = {}) {
  const checks = [];
  const add = (name, ok, detail = '') => { checks.push({ name, ok, detail }); return ok; };
  add('root is lowercase 64-hex', HEX64.test(String(root)));
  const key = keyFor(jwks, kid);
  if (add('kid found in the key set (Ed25519)', !!key, String(kid))) {
    let ok = false;
    try { ok = edVerify(null, Buffer.from(`${RECEIPT_FORMAT}:${root}`, 'utf8'), key, b64u(String(signature))); } catch { ok = false; }
    add('Ed25519 signature over oen-receipt/1:<root>', ok);
  }
  if (leaves) add('RFC 6962 root rebuilt from leaves', merkleRoot(leaves) === root, `${leaves.length} leaves`);
  if (bodyHash && leaves) add('body leaf matches the body digest', leaves.includes(`body=${bodyHash}`));
  return { valid: checks.every((c) => c.ok), checks };
}

// Execution Passport: digest over the canonical body, every chain link, and the signed token.
const PASSPORT_FIELDS = ['schema', 'kind', 'plan_sha256', 'prev_receipt_hash', 'steps', 'chain_head', 'egu_settled', 'settled_on', 'issued_at'];
export function verifyPassport(passport, jwks, opts = {}) {
  const checks = [];
  const add = (name, ok, detail = '') => { checks.push({ name, ok, detail }); return ok; };
  add(`schema ${PASSPORT_SCHEMA}`, passport.schema === PASSPORT_SCHEMA, String(passport.schema));
  const body = {};
  for (const f of PASSPORT_FIELDS) if (passport[f] !== undefined) body[f] = passport[f];
  const digest = sha256Hex(canonicalJson(body));
  add('passport digest', digest === passport.passport_sha256, digest.slice(0, 16) + '…');
  let head = passport.prev_receipt_hash;
  let linksOk = HEX64.test(String(head));
  for (const step of passport.steps ?? []) {
    const { prev, link, ...s } = step;
    const expect = sha256Hex(canonicalJson({ prev: head, step: s }));
    if (prev !== head || link !== expect) { linksOk = false; break; }
    head = link;
  }
  add('every step link chains to the one before', linksOk, `${(passport.steps ?? []).length} steps`);
  add('chain head matches the last link', linksOk && head === passport.chain_head);
  const jws = verifyJws(passport.token, jwks, opts);
  for (const c of jws.checks) add(`token: ${c.name}`, c.ok, c.detail);
  if (jws.claims) add('token sub is the passport digest', jws.claims.sub === digest);
  return { valid: checks.every((c) => c.ok), checks };
}

function readJsonArg(v) {
  if (v === undefined) return undefined;
  const text = existsSync(v) ? readFileSync(v, 'utf8') : v;
  const d = JSON.parse(text);
  if (Array.isArray(d)) return d;
  if (Array.isArray(d?.chain?.leaves)) return d.chain.leaves;
  if (Array.isArray(d?.leaves)) return d.leaves;
  throw new Error('leaves must be a JSON array, or an answer with chain.leaves');
}

function selfTest() {
  const results = [];
  const t = (name, ok) => results.push({ name, ok: !!ok });
  // RFC 6962 reference values: empty tree and a single empty leaf.
  t('empty tree root', merkleRoot([]) === 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855');
  t('single empty leaf root', merkleRoot(['']) === '6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d');
  const five = ['oen.v=1', 'target=https://example.com/', `prev=${'0'.repeat(64)}`, `observation=${'a'.repeat(64)}`, 'ts=2026-12-05T12:00:00Z'];
  const manual = (() => {
    const L = (s) => sha256(Buffer.concat([Buffer.from([0]), Buffer.from(s)]));
    const N = (a, b) => sha256(Buffer.concat([Buffer.from([1]), a, b]));
    const [a, b, c, d, e] = five.map(L);
    return N(N(N(a, b), N(c, d)), e).toString('hex');
  })();
  t('five-leaf split at the largest power of two', merkleRoot(five) === manual);

  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  const x = publicKey.export({ format: 'jwk' }).x;
  const jwks = { keys: [{ kty: 'OKP', crv: 'Ed25519', alg: 'EdDSA', use: 'sig', kid: 'self-test', x }] };
  const now = Math.floor(Date.now() / 1000);
  const mint = (claims, kid = 'self-test') => {
    const h = Buffer.from(JSON.stringify({ alg: 'EdDSA', typ: 'JWT', kid })).toString('base64url');
    const p = Buffer.from(JSON.stringify(claims)).toString('base64url');
    return `${h}.${p}.${edSign(null, Buffer.from(`${h}.${p}`), privateKey).toString('base64url')}`;
  };
  const root = merkleRoot(five);
  const claims = { iss: 'self-test', kind: 'oen_intel', sub: root, merkle_root: root, receipt_format: RECEIPT_FORMAT, iat: now };
  const good = mint(claims);
  t('valid receipt accepted', verifyJws(good, jwks, { leaves: five }).valid);
  const [gh, , gs] = good.split('.');
  const forged = `${gh}.${Buffer.from(JSON.stringify({ ...claims, iat: now - 60 })).toString('base64url')}.${gs}`;
  t('altered claims rejected', !verifyJws(forged, jwks).valid);
  t('unknown kid rejected', !verifyJws(mint(claims, 'other'), jwks).valid);
  t('expired receipt rejected', !verifyJws(mint({ ...claims, exp: now - 3600 }), jwks).valid);
  t('future issued-at rejected', !verifyJws(mint({ ...claims, iat: now + 3600 }), jwks).valid);
  t('wrong leaves rejected', !verifyJws(good, jwks, { leaves: [...five.slice(0, 4), 'ts=2026-12-05T12:00:01Z'] }).valid);

  const sig = edSign(null, Buffer.from(`${RECEIPT_FORMAT}:${root}`), privateKey).toString('base64url');
  t('header receipt accepted', verifyHeaderReceipt({ root, signature: sig, kid: 'self-test' }, jwks, { leaves: five }).valid);
  t('header receipt with another root rejected', !verifyHeaderReceipt({ root: merkleRoot(['x']), signature: sig, kid: 'self-test' }, jwks).valid);

  const steps0 = [{ id: 's1', verdict: 'pass', input_sha256: 'b'.repeat(64), output_sha256: 'c'.repeat(64) }, { id: 's2', verdict: 'pass', input_sha256: 'd'.repeat(64), output_sha256: 'e'.repeat(64) }];
  let head = '0'.repeat(64);
  const steps = steps0.map((s) => { const link = sha256Hex(canonicalJson({ prev: head, step: s })); const out = { ...s, prev: head, link }; head = link; return out; });
  const body = { schema: PASSPORT_SCHEMA, kind: 'workflow', prev_receipt_hash: '0'.repeat(64), steps, chain_head: head, egu_settled: 0, issued_at: new Date(now * 1000).toISOString() };
  const digest = sha256Hex(canonicalJson(body));
  const passport = { ...body, passport_sha256: digest, token: mint({ iss: 'self-test', sub: digest, kind: 'execution_passport', chain_head: head, iat: now }) };
  t('valid passport accepted', verifyPassport(passport, jwks).valid);
  const broken = structuredClone(passport); broken.steps[0].verdict = 'block';
  t('passport with an edited step rejected', !verifyPassport(broken, jwks).valid);

  return results;
}

function print(result, asJson) {
  if (asJson) { console.log(JSON.stringify(result, null, 2)); return; }
  for (const c of result.checks) console.log(`  ${c.ok ? 'ok  ' : 'FAIL'}  ${c.name}${c.detail ? `  (${c.detail})` : ''}`);
  console.log(result.valid ? 'VALID' : 'INVALID');
}

async function main() {
  const argv = process.argv.slice(2);
  const opt = (n) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : undefined; };
  const asJson = argv.includes('--json');
  if (argv.includes('--self-test')) {
    const r = selfTest();
    if (asJson) console.log(JSON.stringify(r, null, 2)); else for (const c of r) console.log(`  ${c.ok ? 'ok  ' : 'FAIL'}  ${c.name}`);
    const pass = r.every((c) => c.ok);
    console.log(pass ? `SELF-TEST PASSED (${r.length} checks)` : 'SELF-TEST FAILED');
    process.exit(pass ? 0 : 1);
  }
  const usage = () => { console.error('Usage: node scripts/verify.mjs --receipt <jws> | --passport <file> | --hash <hex> (--body <file> | --leaves <json>) | --root <hex> --signature <b64url> --kid <kid> | --self-test  [--jwks-file <path>] [--json]'); process.exit(2); };
  let leaves;
  try { leaves = readJsonArg(opt('--leaves')); } catch (e) { console.error(`verify: ${e.message}`); process.exit(2); }

  if (opt('--hash') !== undefined) {
    const hash = String(opt('--hash')).toLowerCase();
    const checks = [{ name: 'lowercase 64-hex', ok: HEX64.test(hash), detail: '' }];
    if (opt('--body')) checks.push({ name: 'SHA-256 of the body file', ok: sha256Hex(readFileSync(opt('--body'))) === hash, detail: opt('--body') });
    else if (leaves) checks.push({ name: 'RFC 6962 root rebuilt from leaves', ok: merkleRoot(leaves) === hash, detail: `${leaves.length} leaves` });
    else usage();
    const r = { valid: checks.every((c) => c.ok), checks };
    print(r, asJson); process.exit(r.valid ? 0 : 1);
  }

  let jwks;
  try { jwks = await loadJwks({ file: opt('--jwks-file'), url: opt('--jwks-url') ?? JWKS_URL }); } catch (e) { console.error(`verify: ${e.message}`); process.exit(2); }
  let r;
  if (opt('--receipt')) r = verifyJws(opt('--receipt'), jwks, { leaves });
  else if (opt('--passport')) r = verifyPassport(JSON.parse(readFileSync(opt('--passport'), 'utf8')), jwks);
  else if (opt('--root')) r = verifyHeaderReceipt({ root: opt('--root'), signature: opt('--signature'), kid: opt('--kid') }, jwks, { leaves });
  else usage();
  print(r, asJson);
  process.exit(r.valid ? 0 : 1);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) main();
