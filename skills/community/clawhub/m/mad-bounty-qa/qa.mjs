#!/usr/bin/env node
// mad-bounty-qa — buyer-side independent release QA spec + unsigned post preview.
//
// Zero npm dependencies (Node >= 20 built-ins only). OFFLINE BY CONSTRUCTION: this file imports no
// network module, never reads a wallet or key, never builds post() calldata, never signs and never
// broadcasts. `preview` returns a human-readable, hash-bound parameter summary only.
//
// Spec convention (must match @mad-bounty/sdk hashSpecExact / specTextOf and the on-chain reader):
//   published bytes = calldata || ascii("MADBSPEC1") || specText
//   specText        = canonical JSON (sorted keys, no whitespace) of the spec object
//   specHash        = keccak256(exact UTF-8 bytes of specText)
//
// Usage:
//   node qa.mjs spec    --case <case.json> [--out bundle.json]
//   node qa.mjs preview --case <case.json> [--now <unix seconds>] [--poster <0xaddr>] [--out preview.json]
//   node qa.mjs verify  --bundle <bundle.json>
//   node qa.mjs verify  --spec-text <file> --hash <0x keccak256>
//   node qa.mjs help

import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const CASE_SCHEMA = 'madbounty.qa.case.v1';
export const SPEC_SCHEMA = 'madbounty.qa.repro.v1';
export const BUNDLE_SCHEMA = 'madbounty.qa.spec-bundle.v1';
export const PREVIEW_SCHEMA = 'madbounty.qa.preview.v1';
export const VERIFY_SCHEMA = 'madbounty.qa.verify.v1';

/** Base mainnet v2 addresses — copied from deployments/base-mainnet-v2.json (chainId 8453). */
export const CHAIN_ID = 8453;
export const CORE_V2 = '0x787ef56F3Ae4B2d4f02b83830b15aDdf06DA848b';
export const PANEL_V2 = '0xAB132ED224dea155959a9b057Fae88d658f02493';
export const ZERO_ADDRESS = '0x0000000000000000000000000000000000000000';
export const USDC = '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913';

/** Core v2 constants (src/v2/MADBountyCoreV2.sol) and PanelVerifierV2 ladder bounds. */
export const BOUNDS = Object.freeze({
  MIN_REWARD: 1_000_000n, // 1 USDC (6 decimals)
  MAX_REWARD: 1_000_000_000n, // 1,000 USDC
  MIN_WORK: 3_600, // 1 hour
  MAX_WORK: 2_592_000, // 30 days
  MIN_REVIEW: 43_200, // 12 hours
  MAX_REVIEW: 2_592_000, // 30 days
  MAX_OPEN_DAYS: 180,
  MAX_OPEN: 15_552_000, // 180 days
  MIN_WINDOW: 3_600, // 1 hour (PanelVerifierV2 stepTimeout floor)
  INCLUSION_MARGIN: 43_200, // 12 hours (last backup must leave this before the review deadline)
  MAX_BACKUPS: 2,
  MAX_SPEC_BYTES: 16_384, // TAIL_MAX_BYTES in sdk/src/specCalldata.ts
});

/** Addresses used only by the shipped sample. Preview emits a warning when it sees them. */
export const PLACEHOLDER_ADDRESSES = Object.freeze([
  '0x1111111111111111111111111111111111111111',
  '0x2222222222222222222222222222222222222222',
  '0x3333333333333333333333333333333333333333',
]);

/** Latest unix second accepted for --now (9999-12-31T23:59:59Z), so date formatting is always valid. */
export const MAX_UNIX = 253_402_300_799;

export class QaError extends Error {
  constructor(code, message, details = []) {
    super(message);
    this.name = 'QaError';
    this.code = code;
    this.details = details;
  }
}

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

// ------------------------------------------------------------------------------------------- bytes

const textEncoder = new TextEncoder();

export function utf8(s) {
  return textEncoder.encode(s);
}

export function bytesToHex(bytes) {
  let out = '';
  for (const b of bytes) out += b.toString(16).padStart(2, '0');
  return '0x' + out;
}

export function hexToBytes(hex) {
  if (typeof hex !== 'string' || !/^0x([0-9a-fA-F]{2})*$/.test(hex)) throw new QaError('BAD_HEX', 'expected 0x-prefixed even-length hex');
  const out = new Uint8Array((hex.length - 2) / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(2 + i * 2, 4 + i * 2), 16);
  return out;
}

// ------------------------------------------------------------------------------------------ keccak

const MASK64 = (1n << 64n) - 1n;

// Keccak-f[1600] round constants.
const RC = [
  0x0000000000000001n, 0x0000000000008082n, 0x800000000000808an, 0x8000000080008000n,
  0x000000000000808bn, 0x0000000080000001n, 0x8000000080008081n, 0x8000000000008009n,
  0x000000000000008an, 0x0000000000000088n, 0x0000000080008009n, 0x000000008000000an,
  0x000000008000808bn, 0x800000000000008bn, 0x8000000000008089n, 0x8000000000008003n,
  0x8000000000008002n, 0x8000000000000080n, 0x000000000000800an, 0x800000008000000an,
  0x8000000080008081n, 0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n,
];

// Rotation offsets, lane index i = x + 5y.
const ROT = [0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39, 41, 45, 15, 21, 8, 18, 2, 61, 56, 14];

function rotl64(v, n) {
  if (n === 0) return v;
  const s = BigInt(n);
  return ((v << s) | (v >> (64n - s))) & MASK64;
}

function keccakF(a) {
  for (let round = 0; round < 24; round++) {
    const c = new Array(5);
    for (let x = 0; x < 5; x++) c[x] = a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20];
    for (let x = 0; x < 5; x++) {
      const d = c[(x + 4) % 5] ^ rotl64(c[(x + 1) % 5], 1);
      for (let y = 0; y < 5; y++) a[x + 5 * y] ^= d;
    }
    const b = new Array(25);
    for (let x = 0; x < 5; x++) {
      for (let y = 0; y < 5; y++) b[y + 5 * ((2 * x + 3 * y) % 5)] = rotl64(a[x + 5 * y], ROT[x + 5 * y]);
    }
    for (let x = 0; x < 5; x++) {
      for (let y = 0; y < 5; y++) {
        a[x + 5 * y] = b[x + 5 * y] ^ ((~b[((x + 1) % 5) + 5 * y] & MASK64) & b[((x + 2) % 5) + 5 * y]);
      }
    }
    a[0] ^= RC[round];
  }
}

/** keccak256 (Ethereum flavour, 0x01 padding) of a UTF-8 string or byte array. Returns 0x-hex. */
export function keccak256(input) {
  const bytes = typeof input === 'string' ? utf8(input) : input;
  const rate = 136;
  const state = new Array(25).fill(0n);
  const padded = new Uint8Array(Math.ceil((bytes.length + 1) / rate) * rate);
  padded.set(bytes);
  padded[bytes.length] ^= 0x01;
  padded[padded.length - 1] ^= 0x80;
  for (let off = 0; off < padded.length; off += rate) {
    for (let i = 0; i < rate / 8; i++) {
      let lane = 0n;
      for (let b = 7; b >= 0; b--) lane = (lane << 8n) | BigInt(padded[off + i * 8 + b]);
      state[i] ^= lane;
    }
    keccakF(state);
  }
  const out = new Uint8Array(32);
  for (let i = 0; i < 4; i++) {
    let lane = state[i];
    for (let b = 0; b < 8; b++) {
      out[i * 8 + b] = Number(lane & 0xffn);
      lane >>= 8n;
    }
  }
  return bytesToHex(out);
}

export function sha256Hex(input) {
  const bytes = typeof input === 'string' ? utf8(input) : input;
  return createHash('sha256').update(bytes).digest('hex');
}

// ---------------------------------------------------------------------------------- canonical JSON

/**
 * Deterministic JSON: object keys sorted (UTF-16 code unit order), no whitespace. Byte-identical in
 * behaviour to canonicalJson() in sdk/src/spec.ts: undefined object values are dropped, non-finite
 * numbers / undefined array items / bigint throw.
 */
export function canonicalJson(value) {
  return ser(value, '$');
}

function ser(v, path) {
  if (v === null) return 'null';
  switch (typeof v) {
    case 'string':
      return JSON.stringify(v);
    case 'boolean':
      return v ? 'true' : 'false';
    case 'number':
      if (!Number.isFinite(v)) throw new QaError('NOT_CANONICAL', `non-finite number at ${path}`);
      return JSON.stringify(v);
    case 'object': {
      if (Array.isArray(v)) return '[' + v.map((x, i) => ser(x, `${path}[${i}]`)).join(',') + ']';
      const obj = v;
      const keys = Object.keys(obj).filter((k) => obj[k] !== undefined).sort();
      return '{' + keys.map((k) => JSON.stringify(k) + ':' + ser(obj[k], `${path}.${k}`)).join(',') + '}';
    }
    default:
      throw new QaError('NOT_CANONICAL', `unsupported ${typeof v} at ${path}`);
  }
}

/** keccak256 of the exact UTF-8 bytes of the text to publish (== sdk hashSpecExact). */
export function hashSpecExact(specText) {
  return keccak256(specText);
}

// ---------------------------------------------------------------------------------------- addresses

export function isAddress(a) {
  return typeof a === 'string' && /^0x[0-9a-fA-F]{40}$/.test(a);
}

export function toChecksumAddress(a) {
  const hex = a.slice(2).toLowerCase();
  const hash = keccak256(hex).slice(2);
  let out = '0x';
  for (let i = 0; i < 40; i++) out += parseInt(hash[i], 16) >= 8 ? hex[i].toUpperCase() : hex[i];
  return out;
}

/** Accepts all-lowercase / all-uppercase bodies, or a mixed-case body that matches EIP-55. */
export function isValidAddress(a) {
  if (!isAddress(a)) return false;
  const body = a.slice(2);
  if (body === body.toLowerCase() || body === body.toUpperCase()) return true;
  return toChecksumAddress(a) === a;
}

const word = (v) => BigInt(v).toString(16).padStart(64, '0');
const addrWord = (a) => a.slice(2).toLowerCase().padStart(64, '0');

/**
 * verifierInit for PanelVerifierV2:
 *   abi.encode(address[] signers, uint8 m, address[] backups, uint32 stepTimeout)
 * (periphery/src/v2/PanelVerifierV2.sol; same encoding as app/src/model/postFormV2.ts).
 */
export function encodePanelInit({ signers, m, backups, stepTimeout }) {
  const head = 4 * 32;
  const offSigners = head;
  const offBackups = head + 32 * (1 + signers.length);
  let out = word(offSigners) + word(m) + word(offBackups) + word(stepTimeout);
  out += word(signers.length) + signers.map(addrWord).join('');
  out += word(backups.length) + backups.map(addrWord).join('');
  return '0x' + out;
}

/** Strict decoder for the PanelVerifierV2 verifierInit shape; throws QaError on anything else. */
export function decodePanelInit(hex) {
  if (typeof hex !== 'string' || !/^0x([0-9a-fA-F]{2})*$/.test(hex)) throw new QaError('BAD_VERIFIER_INIT', 'verifierInit is not 0x-hex');
  const body = hex.slice(2);
  if (body.length === 0 || body.length % 64 !== 0) throw new QaError('BAD_VERIFIER_INIT', 'verifierInit is not 32-byte word aligned');
  const words = body.match(/.{64}/g);
  const w = (i) => BigInt('0x' + words[i]);
  const offS = w(0);
  const m = w(1);
  const offB = w(2);
  const step = w(3);
  if (offS !== 128n) throw new QaError('BAD_VERIFIER_INIT', 'signers offset must be 0x80');
  if (m > 0xffn) throw new QaError('BAD_VERIFIER_INIT', 'm does not fit uint8');
  if (step > 0xffffffffn) throw new QaError('BAD_VERIFIER_INIT', 'stepTimeout does not fit uint32');
  if (offB % 32n !== 0n) throw new QaError('BAD_VERIFIER_INIT', 'backups offset is not word aligned');
  const iS = Number(offS / 32n);
  const n1 = Number(w(iS));
  const iB = Number(offB / 32n);
  if (iB !== iS + 1 + n1) throw new QaError('BAD_VERIFIER_INIT', 'backups offset does not follow the signers array');
  if (iB >= words.length) throw new QaError('BAD_VERIFIER_INIT', 'backups offset is out of range');
  const n2 = Number(w(iB));
  if (words.length !== iB + 1 + n2) throw new QaError('BAD_VERIFIER_INIT', 'unexpected trailing or missing words');
  const readAddr = (idx) => {
    const wd = words[idx];
    if (!/^0{24}[0-9a-fA-F]{40}$/.test(wd)) throw new QaError('BAD_VERIFIER_INIT', `word ${idx} is not an ABI address`);
    return '0x' + wd.slice(24).toLowerCase();
  };
  const signers = [];
  for (let i = 0; i < n1; i++) signers.push(readAddr(iS + 1 + i));
  const backups = [];
  for (let i = 0; i < n2; i++) backups.push(readAddr(iB + 1 + i));
  return { signers, m: Number(m), backups, stepTimeout: Number(step) };
}

// ------------------------------------------------------------------------------------------ amounts

/** Parse a USDC decimal string/number (<= 6 decimals) into base units; null if malformed. */
export function parseUnits6(input) {
  const s = typeof input === 'number' ? (Number.isFinite(input) ? String(input) : '') : typeof input === 'string' ? input.trim() : '';
  const m = /^(\d{1,9})(?:\.(\d{1,6}))?$/.exec(s);
  if (!m) return null;
  const frac = (m[2] ?? '').padEnd(6, '0');
  return BigInt(m[1]) * 1_000_000n + BigInt(frac);
}

export function formatUnits6(v) {
  const s = BigInt(v).toString().padStart(7, '0');
  const whole = s.slice(0, -6);
  const frac = s.slice(-6).replace(/0+$/, '');
  return frac ? `${whole}.${frac}` : whole;
}

/** Core v2 minDeposit(reward) = ceil(10% of reward). */
export function minDeposit(reward) {
  return (reward * 1000n + 9999n) / 10000n;
}

// --------------------------------------------------------------------------------------- validation

const SECRET_KEY = /(private[-_]?key|mnemonic|seed[-_]?phrase|passphrase|password|api[-_]?key|secret|auth[-_]?token|access[-_]?token)/i;
const ID_RE = /^[A-Za-z0-9_-]{1,24}$/;
const COMMIT_RE = /^[0-9a-f]{40}$/;
const SHA256_RE = /^[0-9a-f]{64}$/;

const DEFAULT_ENVIRONMENT = { os: 'linux', runtime: 'node>=20', network: 'none' };
const DEFAULT_EVIDENCE = {
  required: ['sanitized-log', 'patch'],
  maxLogBytes: 65_536,
  sanitize: ['secrets', 'private keys', 'third-party personal data'],
};
const CHECK_KINDS = ['exit-code', 'stdout-equals', 'stdout-contains', 'sha256-file'];

function scanSecrets(v, path, errors) {
  if (Array.isArray(v)) {
    v.forEach((x, i) => scanSecrets(x, `${path}[${i}]`, errors));
  } else if (isObj(v)) {
    for (const [k, x] of Object.entries(v)) {
      if (SECRET_KEY.test(k)) errors.push({ path: `${path}.${k}`, msg: 'secret-like field name is not allowed in a public QA case' });
      else scanSecrets(x, `${path}.${k}`, errors);
    }
  } else if (typeof v === 'string' && /-----BEGIN [A-Z ]*PRIVATE KEY-----/.test(v)) {
    errors.push({ path, msg: 'PEM private key material is not allowed' });
  }
}

function isInt(n) {
  return typeof n === 'number' && Number.isInteger(n);
}

/**
 * Validate + normalise a case. Returns { errors: [{path,msg}], value } — never throws for bad input.
 * The normalised value is the only thing the spec builder sees, so no extra fields can leak into
 * the hashed spec.
 */
export function validateCase(raw) {
  const errors = [];
  const E = (path, msg) => errors.push({ path, msg });
  if (!isObj(raw)) return { errors: [{ path: '$', msg: 'case must be a JSON object' }], value: null };
  scanSecrets(raw, '$', errors);

  if (raw.schema !== CASE_SCHEMA) E('schema', `must be "${CASE_SCHEMA}"`);

  let title = '';
  if (typeof raw.title !== 'string') E('title', 'title must be a string');
  else {
    title = raw.title.trim();
    if (title.length < 3 || title.length > 120) E('title', 'title must be 3..120 characters');
    if (/[\r\n]/.test(title)) E('title', 'title must be a single line');
  }

  // repo
  let url = '';
  let commit = '';
  if (!isObj(raw.repo)) E('repo', 'repo must be an object with url and commit');
  else {
    if (typeof raw.repo.url !== 'string' || !/^https:\/\/\S+$/.test(raw.repo.url)) E('repo.url', 'repo.url must be an https:// URL');
    else {
      try {
        const u = new URL(raw.repo.url);
        if (u.protocol !== 'https:') E('repo.url', 'repo.url must be https');
        url = raw.repo.url;
      } catch {
        E('repo.url', 'repo.url is not a valid URL');
      }
    }
    if (typeof raw.repo.commit !== 'string' || !COMMIT_RE.test(raw.repo.commit)) E('repo.commit', 'repo.commit must be a full 40-character lowercase hex commit');
    else commit = raw.repo.commit;
  }

  // environment (optional; string values only)
  let environment = { ...DEFAULT_ENVIRONMENT };
  if (raw.environment !== undefined) {
    if (!isObj(raw.environment)) E('environment', 'environment must be an object of string values');
    else {
      environment = {};
      for (const [k, v] of Object.entries(raw.environment)) {
        if (!/^[a-z][a-zA-Z0-9_]*$/.test(k)) E(`environment.${k}`, 'environment keys must be identifiers');
        else if (typeof v !== 'string' || v.length === 0 || v.length > 200) E(`environment.${k}`, 'environment values must be non-empty strings (<= 200 chars)');
        else environment[k] = v;
      }
      if (Object.keys(environment).length === 0) E('environment', 'environment must not be empty when provided');
    }
  }

  // steps
  const steps = [];
  const stepIds = new Set();
  if (!Array.isArray(raw.steps) || raw.steps.length === 0 || raw.steps.length > 20) E('steps', 'steps must be an array of 1..20 {id, run} objects');
  else {
    raw.steps.forEach((s, i) => {
      const p = `steps[${i}]`;
      if (!isObj(s)) return E(p, 'step must be an object');
      if (typeof s.id !== 'string' || !ID_RE.test(s.id)) return E(`${p}.id`, 'step id must match [A-Za-z0-9_-]{1,24}');
      if (stepIds.has(s.id)) return E(`${p}.id`, `duplicate step id ${s.id}`);
      if (typeof s.run !== 'string' || s.run.trim().length === 0 || s.run.length > 2000) return E(`${p}.run`, 'run must be a non-empty command string (<= 2000 chars)');
      stepIds.add(s.id);
      steps.push({ id: s.id, run: s.run });
    });
  }

  // criteria — exact, machine-checkable expectations only
  const criteria = [];
  const critIds = new Set();
  if (!Array.isArray(raw.criteria) || raw.criteria.length === 0 || raw.criteria.length > 50) E('criteria', 'criteria must be an array of 1..50 exact checks');
  else {
    raw.criteria.forEach((c, i) => {
      const p = `criteria[${i}]`;
      if (!isObj(c)) return E(p, 'criterion must be an object');
      if (typeof c.id !== 'string' || !ID_RE.test(c.id)) return E(`${p}.id`, 'criterion id must match [A-Za-z0-9_-]{1,24}');
      if (critIds.has(c.id)) return E(`${p}.id`, `duplicate criterion id ${c.id}`);
      critIds.add(c.id);
      if (c.after !== undefined && (typeof c.after !== 'string' || !stepIds.has(c.after))) return E(`${p}.after`, 'after must name a step id');
      if (!CHECK_KINDS.includes(c.check)) return E(`${p}.check`, `check must be one of: ${CHECK_KINDS.join(', ')}`);
      const out = { id: c.id };
      if (c.after !== undefined) out.after = c.after;
      out.check = c.check;
      if (c.check === 'sha256-file') {
        if (typeof c.path !== 'string' || c.path.length === 0 || c.path.length > 300) return E(`${p}.path`, 'path must be a non-empty relative path');
        if (c.path.startsWith('/') || c.path.split('/').includes('..')) return E(`${p}.path`, 'path must stay inside the checkout (relative, no "..")');
        if (typeof c.expect !== 'string' || !SHA256_RE.test(c.expect)) return E(`${p}.expect`, 'expect must be a lowercase 64-hex sha256');
        out.path = c.path;
        out.expect = c.expect;
      } else {
        if (typeof c.command !== 'string' || c.command.trim().length === 0 || c.command.length > 2000) return E(`${p}.command`, 'command must be a non-empty string (<= 2000 chars)');
        out.command = c.command;
        if (c.check === 'exit-code') {
          if (!isInt(c.expect) || c.expect < 0 || c.expect > 255) return E(`${p}.expect`, 'exit-code expect must be an integer 0..255');
          out.expect = c.expect;
        } else {
          if (typeof c.expect !== 'string' || c.expect.length === 0 || c.expect.length > 2000) return E(`${p}.expect`, 'expect must be a non-empty string');
          if (c.check === 'stdout-contains' && c.expect.length === 0) return E(`${p}.expect`, 'expect must be non-empty');
          out.expect = c.expect;
        }
      }
      criteria.push(out);
    });
  }

  // evidence
  let evidence = { ...DEFAULT_EVIDENCE };
  if (raw.evidence !== undefined) {
    if (!isObj(raw.evidence)) E('evidence', 'evidence must be an object');
    else {
      const ev = {};
      if (!Array.isArray(raw.evidence.required) || raw.evidence.required.some((x) => typeof x !== 'string')) E('evidence.required', 'required must be an array of strings');
      else if (!raw.evidence.required.includes('sanitized-log') || !raw.evidence.required.includes('patch')) E('evidence.required', 'required must include "sanitized-log" and "patch"');
      else ev.required = raw.evidence.required;
      if (raw.evidence.maxLogBytes !== undefined && (!isInt(raw.evidence.maxLogBytes) || raw.evidence.maxLogBytes < 1 || raw.evidence.maxLogBytes > 1_048_576)) E('evidence.maxLogBytes', 'maxLogBytes must be an integer 1..1048576');
      if (raw.evidence.sanitize !== undefined && (!Array.isArray(raw.evidence.sanitize) || raw.evidence.sanitize.some((x) => typeof x !== 'string'))) E('evidence.sanitize', 'sanitize must be an array of strings');
      if (errors.every((e) => !e.path.startsWith('evidence'))) {
        evidence = {
          required: ev.required ?? DEFAULT_EVIDENCE.required,
          maxLogBytes: raw.evidence.maxLogBytes ?? DEFAULT_EVIDENCE.maxLogBytes,
          sanitize: raw.evidence.sanitize ?? DEFAULT_EVIDENCE.sanitize,
        };
      }
    }
  }

  // reviewer
  let reviewer = null;
  if (!isObj(raw.reviewer)) E('reviewer', 'reviewer must be an object with primary, backup and backupActiveAfterSeconds');
  else {
    const { primary, backup, backupActiveAfterSeconds } = raw.reviewer;
    if (!isValidAddress(primary)) E('reviewer.primary', 'primary must be a valid address (EIP-55 if mixed case)');
    if (!isValidAddress(backup)) E('reviewer.backup', 'backup must be a valid address (EIP-55 if mixed case)');
    if (isValidAddress(primary) && isValidAddress(backup) && primary.toLowerCase() === backup.toLowerCase()) E('reviewer.backup', 'backup must differ from primary');
    if (!isInt(backupActiveAfterSeconds) || backupActiveAfterSeconds < BOUNDS.MIN_WINDOW) E('reviewer.backupActiveAfterSeconds', `backupActiveAfterSeconds must be an integer >= ${BOUNDS.MIN_WINDOW} (1 hour)`);
    if (isValidAddress(primary) && primary.toLowerCase() === ZERO_ADDRESS) E('reviewer.primary', 'primary must not be the zero address');
    if (isValidAddress(backup) && backup.toLowerCase() === ZERO_ADDRESS) E('reviewer.backup', 'backup must not be the zero address');
    reviewer = {
      primary: typeof primary === 'string' ? primary.toLowerCase() : '',
      backup: typeof backup === 'string' ? backup.toLowerCase() : '',
      backupActiveAfterSeconds,
    };
  }

  // optional poster: reviewers must be independent of the paying address
  let poster;
  if (raw.poster !== undefined) {
    if (!isValidAddress(raw.poster)) E('poster', 'poster must be a valid address');
    else {
      poster = raw.poster.toLowerCase();
      if (reviewer && (reviewer.primary === poster || reviewer.backup === poster)) E('poster', 'reviewers must be independent of the poster address');
    }
  }

  // bounty terms
  let bounty = null;
  if (!isObj(raw.bounty)) E('bounty', 'bounty must be an object');
  else {
    const b = raw.bounty;
    if (b.asset !== 'USDC') E('bounty.asset', 'this skill previews USDC bounties only (asset must be "USDC")');
    const reward = parseUnits6(b.reward);
    if (reward === null) E('bounty.reward', 'reward must be a USDC amount string with <= 6 decimals');
    else if (reward < BOUNDS.MIN_REWARD || reward > BOUNDS.MAX_REWARD) E('bounty.reward', 'reward must be 1..1000 USDC');
    const dep = b.deposit === undefined ? (reward === null ? null : minDeposit(reward)) : parseUnits6(b.deposit);
    if (dep === null) E('bounty.deposit', 'deposit must be a USDC amount string with <= 6 decimals');
    else if (reward !== null && reward >= BOUNDS.MIN_REWARD && reward <= BOUNDS.MAX_REWARD) {
      if (dep < minDeposit(reward)) E('bounty.deposit', `deposit must be at least ${formatUnits6(minDeposit(reward))} USDC (ceil 10% of reward)`);
      if (dep > reward) E('bounty.deposit', 'deposit must not exceed the reward');
    }
    if (!isInt(b.workWindowSeconds) || b.workWindowSeconds < BOUNDS.MIN_WORK || b.workWindowSeconds > BOUNDS.MAX_WORK) E('bounty.workWindowSeconds', 'workWindowSeconds must be an integer 3600..2592000 (1h..30d)');
    if (!isInt(b.reviewWindowSeconds) || b.reviewWindowSeconds < BOUNDS.MIN_REVIEW || b.reviewWindowSeconds > BOUNDS.MAX_REVIEW) E('bounty.reviewWindowSeconds', 'reviewWindowSeconds must be an integer 43200..2592000 (12h..30d)');
    if (b.openUntil !== undefined) E('bounty.openUntil', 'use openUntilDays (relative) so the hashed spec is reproducible; absolute openUntil is computed in preview');
    if (!isInt(b.openUntilDays) || b.openUntilDays < 1 || b.openUntilDays > BOUNDS.MAX_OPEN_DAYS) E('bounty.openUntilDays', `openUntilDays must be an integer 1..${BOUNDS.MAX_OPEN_DAYS}`);
    if (reviewer && isInt(reviewer.backupActiveAfterSeconds) && isInt(b.reviewWindowSeconds)) {
      if (reviewer.backupActiveAfterSeconds + BOUNDS.INCLUSION_MARGIN > b.reviewWindowSeconds) {
        E('reviewer.backupActiveAfterSeconds', `backup step + 12h inclusion margin must fit in reviewWindowSeconds (${b.reviewWindowSeconds}); raise reviewWindowSeconds or shorten the step`);
      }
    }
    if (reward !== null && dep !== null && isInt(b.workWindowSeconds) && isInt(b.reviewWindowSeconds) && isInt(b.openUntilDays)) {
      bounty = {
        asset: 'USDC',
        reward: formatUnits6(reward),
        deposit: formatUnits6(dep),
        workWindowSeconds: b.workWindowSeconds,
        reviewWindowSeconds: b.reviewWindowSeconds,
        openUntilDays: b.openUntilDays,
      };
    }
  }

  if (errors.length > 0) return { errors, value: null };
  return {
    errors: [],
    value: {
      schema: CASE_SCHEMA,
      title,
      repo: { url, commit },
      environment,
      steps,
      criteria,
      evidence,
      reviewer,
      bounty,
      ...(poster ? { poster } : {}),
    },
  };
}

// ---------------------------------------------------------------------------------------- spec build

/** The exact object that is hashed and published. Keys are sorted by canonicalJson. */
export function specFromCase(c) {
  return {
    schema: SPEC_SCHEMA,
    title: c.title,
    repo: { url: c.repo.url, commit: c.repo.commit },
    environment: c.environment,
    steps: c.steps,
    criteria: c.criteria,
    evidence: c.evidence,
    reviewer: {
      adapter: 'PanelVerifierV2',
      verifier: PANEL_V2,
      threshold: 1,
      primary: c.reviewer.primary,
      backup: c.reviewer.backup,
      backupActiveAfterSeconds: c.reviewer.backupActiveAfterSeconds,
      backupPermissions: { may: ['accept', 'reject'], mayNot: ['revise', 'reverse'] },
      deadlines: {
        primary: 'any time while Submitted and before the review deadline',
        backupActiveFrom: 'submittedAt + backupActiveAfterSeconds',
        reviewDeadline: 'submittedAt + reviewWindowSeconds (or the extended hardDeadline); silence pays the worker via payOnTimeout',
      },
      rule: 'the backup may decide alone from submittedAt + backupActiveAfterSeconds; the primary stays valid; the first verdict that lands wins; backups never revise or reverse',
    },
    bounty: c.bounty,
  };
}

/**
 * Validate a case and produce the hash-bound spec bundle. Throws QaError (code CASE_INVALID or
 * SPEC_TOO_LARGE) on bad input.
 */
export function buildSpec(rawCase) {
  const { errors, value } = validateCase(rawCase);
  if (errors.length > 0) throw new QaError('CASE_INVALID', `case has ${errors.length} validation error(s)`, errors);
  const spec = specFromCase(value);
  const specText = canonicalJson(spec);
  const specBytes = utf8(specText).length;
  if (specBytes === 0) throw new QaError('SPEC_EMPTY', 'spec is empty');
  if (specBytes > BOUNDS.MAX_SPEC_BYTES) {
    throw new QaError('SPEC_TOO_LARGE', `spec is ${specBytes} bytes; on-chain publication caps at ${BOUNDS.MAX_SPEC_BYTES} bytes`);
  }
  const specHash = hashSpecExact(specText);
  const specSha256 = sha256Hex(specText);
  return {
    schema: BUNDLE_SCHEMA,
    spec,
    specText,
    specHash,
    specSha256,
    specBytes,
    publish: {
      convention: 'calldata || ascii("MADBSPEC1") || specText',
      maxBytes: BOUNDS.MAX_SPEC_BYTES,
      hash: 'keccak256(exact UTF-8 bytes of specText) — @mad-bounty/sdk hashSpecExact(specText)',
    },
    reviewer: spec.reviewer,
    criteriaCount: spec.criteria.length,
    stepsCount: spec.steps.length,
  };
}

// ------------------------------------------------------------------------------------------ preview

function isoUtc(unix) {
  return new Date(unix * 1000).toISOString().replace('.000Z', 'Z');
}

function sameSet(a, b) {
  return a.length === b.length && a.every((x, i) => x === b[i]);
}

/**
 * Optional unsigned post preview. Builds the postSchema-shaped parameters for madb_v2_post, verifies
 * the hash binding and the reviewer ladder, and returns a summary — never calldata, never a signed
 * or signable transaction.
 */
export function buildPreview(rawCase, opts = {}) {
  const now = opts.now ?? Math.floor(Date.now() / 1000);
  if (!Number.isSafeInteger(now) || now < 0 || now > MAX_UNIX) throw new QaError('BAD_ARG', `now must be an integer unix timestamp in 0..${MAX_UNIX}`);
  const bundle = buildSpec(rawCase); // throws on invalid case
  const c = bundle.spec;
  const posterRaw = opts.poster ?? rawCase.poster;
  const poster = typeof posterRaw === 'string' ? posterRaw.toLowerCase() : undefined;

  const reward = parseUnits6(c.bounty.reward);
  const deposit = parseUnits6(c.bounty.deposit);
  const openUntil = now + c.bounty.openUntilDays * 86_400;
  const verifierInit = encodePanelInit({
    signers: [c.reviewer.primary],
    m: 1,
    backups: [c.reviewer.backup],
    stepTimeout: c.reviewer.backupActiveAfterSeconds,
  });

  // postSchema-shaped params (madb_v2_post). Amounts in base units, bigints as decimal strings.
  const params = {
    verifier: PANEL_V2,
    claimAuthorizer: ZERO_ADDRESS,
    reward: reward.toString(),
    deposit: deposit.toString(),
    asset: 'USDC',
    workWindowSeconds: c.bounty.workWindowSeconds,
    reviewWindowSeconds: c.bounty.reviewWindowSeconds,
    openUntil: String(openUntil),
    specHash: bundle.specHash,
    encKey: '0x',
    verifierInit,
    funder: ZERO_ADDRESS,
    referrer: ZERO_ADDRESS,
  };

  const checks = [];
  const check = (id, ok, detail) => checks.push({ id, ok: Boolean(ok), detail });

  check('QA-01-case-valid', true, 'case passed structural validation');
  check('QA-02-spec-size', bundle.specBytes <= BOUNDS.MAX_SPEC_BYTES, `${bundle.specBytes} / ${BOUNDS.MAX_SPEC_BYTES} bytes`);
  const recomputed = hashSpecExact(bundle.specText);
  check('QA-03-spec-hash-bound', recomputed === bundle.specHash && params.specHash === bundle.specHash, `keccak256(specText) = ${recomputed}`);
  check('QA-04-spec-canonical', canonicalJson(JSON.parse(bundle.specText)) === bundle.specText, 'specText is canonical JSON (sorted keys, no whitespace)');
  const distinct = c.reviewer.primary !== c.reviewer.backup && c.reviewer.primary !== ZERO_ADDRESS && c.reviewer.backup !== ZERO_ADDRESS
    && !(poster && (poster === c.reviewer.primary || poster === c.reviewer.backup));
  check('QA-05-reviewer-distinct', distinct, 'primary, backup and poster are distinct non-zero addresses');

  let decoded = null;
  let decodeError = '';
  try {
    decoded = decodePanelInit(verifierInit);
  } catch (e) {
    decodeError = e.message;
  }
  const roundTrip = decoded !== null
    && sameSet(decoded.signers, [c.reviewer.primary])
    && decoded.m === 1
    && sameSet(decoded.backups, [c.reviewer.backup])
    && decoded.stepTimeout === c.reviewer.backupActiveAfterSeconds;
  check('QA-06-verifier-init-roundtrip', roundTrip, roundTrip ? 'verifierInit decodes to [primary], m=1, [backup], stepTimeout' : `verifierInit decode mismatch${decodeError ? `: ${decodeError}` : ''}`);

  const panelOk = c.reviewer.backupActiveAfterSeconds >= BOUNDS.MIN_WINDOW
    && c.reviewer.backupActiveAfterSeconds + BOUNDS.INCLUSION_MARGIN <= c.bounty.reviewWindowSeconds;
  check('QA-07-panel-window', panelOk, `stepTimeout ${c.reviewer.backupActiveAfterSeconds}s + 12h margin <= reviewWindow ${c.bounty.reviewWindowSeconds}s`);

  check('QA-08-reward-range', reward >= BOUNDS.MIN_REWARD && reward <= BOUNDS.MAX_REWARD, `${c.bounty.reward} USDC (allowed 1..1000)`);
  check('QA-09-deposit-range', deposit >= minDeposit(reward) && deposit <= reward, `${c.bounty.deposit} USDC (min ${formatUnits6(minDeposit(reward))}, max ${c.bounty.reward})`);
  check('QA-10-work-window', c.bounty.workWindowSeconds >= BOUNDS.MIN_WORK && c.bounty.workWindowSeconds <= BOUNDS.MAX_WORK, `${c.bounty.workWindowSeconds}s (1h..30d)`);
  check('QA-11-review-window', c.bounty.reviewWindowSeconds >= BOUNDS.MIN_REVIEW && c.bounty.reviewWindowSeconds <= BOUNDS.MAX_REVIEW, `${c.bounty.reviewWindowSeconds}s (12h..30d)`);
  check('QA-12-open-until', openUntil > now && openUntil <= now + BOUNDS.MAX_OPEN, `openUntil ${openUntil} (${isoUtc(openUntil)}) vs now ${now} (${isoUtc(now)})`);
  check('QA-13-asset-usdc', c.bounty.asset === 'USDC', 'USDC only');
  check('QA-14-evidence-required', c.evidence.required.includes('sanitized-log') && c.evidence.required.includes('patch'), 'sanitized log and reproducible patch are required evidence');

  const warnings = [];
  if (PLACEHOLDER_ADDRESSES.includes(c.reviewer.primary) || PLACEHOLDER_ADDRESSES.includes(c.reviewer.backup)) {
    warnings.push('sample/placeholder reviewer address detected — replace with the real opted-in reviewer and backup before any post');
  }
  warnings.push('offline preview: reviewer consent, reviewer code (EOA/contract), allowance and on-chain state were not checked; re-check at post time');

  const ok = checks.every((x) => x.ok);
  const fingerprint = keccak256(canonicalJson(params));

  const humanSummary = [
    `Independent release QA bounty on Base mainnet (chain ${CHAIN_ID}, v2 core ${CORE_V2}) for ${c.repo.url} @ ${c.repo.commit}.`,
    `Reward ${c.bounty.reward} USDC, worker deposit ${c.bounty.deposit} USDC (10% floor ${formatUnits6(minDeposit(reward))}). A final reject burns both; verifier silence after the review deadline pays the worker.`,
    `Spec ${bundle.specHash} binds ${bundle.stepsCount} step(s) and ${bundle.criteriaCount} exact criterion/criteria in ${bundle.specBytes} bytes (sha256 ${bundle.specSha256}).`,
    `Verifier PanelVerifierV2 ${PANEL_V2}: primary ${c.reviewer.primary}; backup ${c.reviewer.backup} may decide alone from submittedAt + ${c.reviewer.backupActiveAfterSeconds}s, accept/reject only (never revise or reverse).`,
    `If posted at ${isoUtc(now)}: work window ${c.bounty.workWindowSeconds}s, review window ${c.bounty.reviewWindowSeconds}s, open until ${isoUtc(openUntil)} (${openUntil}).`,
    'UNSIGNED PREVIEW ONLY — no transaction, no signature, no broadcast. Posting is a separate human decision through madb_v2_post; this tool never posts or funds.',
  ];

  return {
    schema: PREVIEW_SCHEMA,
    ok,
    unsigned: true,
    signable: false,
    broadcast: false,
    asOf: { unix: now, iso: isoUtc(now) },
    chain: { id: CHAIN_ID, name: 'base-mainnet', coreV2: CORE_V2, usdc: USDC },
    verifier: { adapter: 'PanelVerifierV2', address: PANEL_V2 },
    spec: {
      schema: bundle.spec.schema,
      title: bundle.spec.title,
      specHash: bundle.specHash,
      specSha256: bundle.specSha256,
      specBytes: bundle.specBytes,
      criteriaCount: bundle.criteriaCount,
      stepsCount: bundle.stepsCount,
    },
    params,
    reviewer: {
      primary: c.reviewer.primary,
      backup: c.reviewer.backup,
      backupActiveAfterSeconds: c.reviewer.backupActiveAfterSeconds,
      backupPermissions: c.reviewer.backupPermissions,
      decodedVerifierInit: decoded,
    },
    fingerprint: {
      alg: 'keccak256',
      of: 'canonical JSON of params (local comparison aid; not the contract paramsHash)',
      hash: fingerprint,
    },
    checks,
    warnings,
    humanSummary,
  };
}

// ------------------------------------------------------------------------------------------- verify

export function verifyBundle(bundle) {
  const checks = [];
  const check = (id, ok, detail) => checks.push({ id, ok: Boolean(ok), detail });
  if (!isObj(bundle) || typeof bundle.specText !== 'string' || typeof bundle.specHash !== 'string') {
    throw new QaError('BAD_BUNDLE', 'bundle must contain specText and specHash');
  }
  const text = bundle.specText;
  const bytes = utf8(text).length;
  const keccak = hashSpecExact(text);
  const sha = sha256Hex(text);
  check('V-01-keccak-bound', keccak === bundle.specHash.toLowerCase(), `keccak256(specText) = ${keccak}`);
  check('V-02-sha256-bound', bundle.specSha256 === undefined || sha === bundle.specSha256, `sha256(specText) = ${sha}`);
  let canonical = false;
  try {
    canonical = canonicalJson(JSON.parse(text)) === text;
  } catch {
    canonical = false;
  }
  check('V-03-canonical', canonical, 'specText is canonical JSON');
  check('V-04-size', bytes > 0 && bytes <= BOUNDS.MAX_SPEC_BYTES, `${bytes} bytes (max ${BOUNDS.MAX_SPEC_BYTES})`);
  let parsed = null;
  try {
    parsed = JSON.parse(text);
  } catch {
    parsed = null;
  }
  const reviewerOk = parsed?.reviewer?.backupPermissions?.may?.join(',') === 'accept,reject'
    && parsed?.reviewer?.backupPermissions?.mayNot?.join(',') === 'revise,reverse'
    && typeof parsed?.reviewer?.backupActiveAfterSeconds === 'number';
  check('V-05-reviewer-backup-terms', reviewerOk, 'spec carries backup deadline and accept/reject-only permissions');
  return {
    schema: VERIFY_SCHEMA,
    ok: checks.every((c) => c.ok),
    specHash: keccak,
    specSha256: sha,
    specBytes: bytes,
    checks,
  };
}

export function verifySpecText(text, claimedHash) {
  if (typeof text !== 'string' || text.length === 0) throw new QaError('BAD_ARG', 'spec text is empty');
  if (typeof claimedHash !== 'string' || !/^0x[0-9a-fA-F]{64}$/.test(claimedHash)) throw new QaError('BAD_ARG', 'hash must be 0x + 64 hex');
  const keccak = hashSpecExact(text);
  const sha = sha256Hex(text);
  const bytes = utf8(text).length;
  return {
    schema: VERIFY_SCHEMA,
    ok: keccak.toLowerCase() === claimedHash.toLowerCase(),
    specHash: keccak,
    claimedHash: claimedHash.toLowerCase(),
    specSha256: sha,
    specBytes: bytes,
    canonical: (() => {
      try {
        return canonicalJson(JSON.parse(text)) === text;
      } catch {
        return false;
      }
    })(),
  };
}

// ---------------------------------------------------------------------------------------------- CLI

const USAGE = `mad-bounty-qa — buyer-side independent release QA spec (offline, unsigned, no funds)
UNSIGNED PREVIEW ONLY — this tool never signs, never broadcasts, never approves, never moves funds.

  node qa.mjs spec    --case <case.json> [--out bundle.json]
      Validate the case, emit the hash-bound spec bundle (specText, keccak256 specHash, sha256).

  node qa.mjs preview --case <case.json> [--now <unix>] [--poster <0xaddr>] [--out preview.json]
      Optional unsigned post preview: postSchema-shaped params + verification checks + human summary.
      Emits no calldata and nothing signable. Exit 1 if any check fails.

  node qa.mjs verify  --bundle <bundle.json>
  node qa.mjs verify  --spec-text <file> --hash <0x keccak256>
      Recompute the hash binding of a spec bundle or of raw published spec bytes.

Exit codes: 0 ok, 1 validation/verification failure, 2 unparseable arguments.`;

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) throw new QaError('BAD_ARG', `unexpected argument: ${a}`);
    let key = a.slice(2);
    let val;
    const eq = key.indexOf('=');
    if (eq >= 0) {
      val = key.slice(eq + 1);
      key = key.slice(0, eq);
    }
    if (['help', 'version'].includes(key)) {
      out[key] = true;
      continue;
    }
    if (val === undefined) {
      val = argv[++i];
      if (val === undefined) throw new QaError('BAD_ARG', `--${key} needs a value`);
    }
    out[key] = val;
  }
  return out;
}

function readJsonFile(path) {
  let text;
  try {
    text = readFileSync(path, 'utf8');
  } catch (e) {
    throw new QaError('BAD_FILE', `cannot read ${path}: ${e.message}`);
  }
  try {
    return JSON.parse(text);
  } catch (e) {
    throw new QaError('BAD_JSON', `${path} is not valid JSON: ${e.message}`);
  }
}

function emit(value) {
  process.stdout.write(JSON.stringify(value, null, 2) + '\n');
}

function parseIntArg(v, name) {
  if (typeof v !== 'string' || !/^\d+$/.test(v)) throw new QaError('BAD_ARG', `${name} must be a non-negative integer`);
  const n = Number(v);
  if (!Number.isSafeInteger(n) || n > MAX_UNIX) throw new QaError('BAD_ARG', `${name} is out of range (max ${MAX_UNIX})`);
  return n;
}

function main(argv) {
  const cmd = argv[0];
  if (!cmd || cmd === 'help' || cmd === '--help' || cmd === '-h') {
    process.stdout.write(USAGE + '\n');
    return 0;
  }
  let args;
  try {
    args = parseArgs(argv.slice(1));
  } catch (e) {
    process.stderr.write(`${e.message}\n${USAGE}\n`);
    return 2;
  }
  if (args.help) {
    process.stdout.write(USAGE + '\n');
    return 0;
  }
  try {
    if (cmd === 'spec') {
      if (!args.case) throw new QaError('BAD_ARG', 'spec needs --case <case.json>');
      const bundle = buildSpec(readJsonFile(args.case));
      if (args.out) writeFileSync(args.out, JSON.stringify(bundle, null, 2) + '\n');
      emit(bundle);
      return 0;
    }
    if (cmd === 'preview') {
      if (!args.case) throw new QaError('BAD_ARG', 'preview needs --case <case.json>');
      const opts = {};
      if (args.now !== undefined) opts.now = parseIntArg(args.now, '--now');
      if (args.poster !== undefined) opts.poster = args.poster;
      const preview = buildPreview(readJsonFile(args.case), opts);
      if (args.out) writeFileSync(args.out, JSON.stringify(preview, null, 2) + '\n');
      emit(preview);
      return preview.ok ? 0 : 1;
    }
    if (cmd === 'verify') {
      if (args.bundle) {
        const res = verifyBundle(readJsonFile(args.bundle));
        emit(res);
        return res.ok ? 0 : 1;
      }
      if (args['spec-text'] && args.hash) {
        let text;
        try {
          text = readFileSync(args['spec-text'], 'utf8');
        } catch (e) {
          throw new QaError('BAD_FILE', `cannot read ${args['spec-text']}: ${e.message}`);
        }
        const res = verifySpecText(text, args.hash);
        emit(res);
        return res.ok ? 0 : 1;
      }
      throw new QaError('BAD_ARG', 'verify needs --bundle <bundle.json> or --spec-text <file> --hash <0x…>');
    }
    throw new QaError('UNKNOWN_COMMAND', `unknown command: ${cmd}`);
  } catch (e) {
    const err = e instanceof QaError
      ? { ok: false, error: { code: e.code, message: e.message, details: e.details } }
      : { ok: false, error: { code: 'INTERNAL', message: String(e?.message ?? e) } };
    process.stderr.write(JSON.stringify(err, null, 2) + '\n');
    return 1;
  }
}

const invokedDirectly = process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url;
if (invokedDirectly) {
  process.exitCode = main(process.argv.slice(2));
}
