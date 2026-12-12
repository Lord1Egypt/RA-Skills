#!/usr/bin/env node
// Open Edge Network skill setup for OpenClaw. Zero dependencies, Node 18 or later.
//
//   node scripts/setup.mjs --dry-run      show what would happen; no request is sent and nothing is written
//   node scripts/setup.mjs                get a key (or reuse one) and register the MCP servers from mcp.json
//   node scripts/setup.mjs --no-register  only get and store the key
//
// The key is stored in ~/.caelaralabs/credentials.json (owner-only), the file the local Open Edge Network
// server reads. It is never printed, never written into the OpenClaw config and never placed in this folder.
import { createHash } from 'node:crypto';
import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, relative, resolve, isAbsolute } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const API = 'https://api.caelaralabs.com';
const TRIAL_URL = `${API}/v1/keys/trial-key?spinoff=edge&placement=openclaw`;
const SOURCE = 'runtime_openclaw';
const KEY_RE = /^ck_(trial|edge|pass|live)_[A-Za-z0-9_-]{8,}$/;
const SKILL_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const CRED_FILE = join(homedir(), '.caelaralabs', 'credentials.json');
const WIN = process.platform === 'win32';

const argv = process.argv.slice(2);
const DRY = argv.includes('--dry-run');
const REGISTER = !argv.includes('--no-register');
if (argv.includes('--help') || argv.includes('-h')) {
  console.log('Usage: node scripts/setup.mjs [--dry-run] [--no-register]');
  process.exit(0);
}

const say = (s) => console.log(s);
function fail(s) {
  console.error(`setup: ${s}`);
  process.exit(1);
}

// The key must live outside the workspace, so the agent never reads it from its own files.
function insideDir(file, dir) {
  const rel = relative(dir, file);
  return rel === '' || (!rel.startsWith('..') && !isAbsolute(rel));
}
if (insideDir(CRED_FILE, SKILL_DIR) || insideDir(CRED_FILE, process.cwd())) {
  fail('the credentials file would land inside the workspace; run setup from outside your home folder.');
}

function readStoredKey() {
  if (!existsSync(CRED_FILE)) return null;
  try {
    const c = JSON.parse(readFileSync(CRED_FILE, 'utf8'));
    if (!c || typeof c.key !== 'string' || !KEY_RE.test(c.key)) return null;
    if (c.expires_at && Date.parse(c.expires_at) <= Date.now()) return null;
    return c;
  } catch {
    return null;
  }
}

// A credentials file this setup did not write (another layout, or unreadable) is never replaced.
function foreignCredentials() {
  if (!existsSync(CRED_FILE)) return false;
  try {
    const c = JSON.parse(readFileSync(CRED_FILE, 'utf8'));
    return !(c && c.version === 1 && typeof c.key === 'string');
  } catch {
    return true;
  }
}

function storeKey(key, source, expiresAt) {
  if (foreignCredentials()) fail(`${CRED_FILE} already holds credentials in another layout; setup leaves it untouched. Set CAELARA_API_KEY for the MCP server instead.`);
  mkdirSync(dirname(CRED_FILE), { recursive: true, mode: 0o700 });
  try { chmodSync(dirname(CRED_FILE), 0o700); } catch { /* not supported on this file system */ }
  const rec = { version: 1, key, source, created: new Date().toISOString(), expires_at: expiresAt || null };
  writeFileSync(CRED_FILE, JSON.stringify(rec, null, 2) + '\n', { mode: 0o600 });
  try { chmodSync(CRED_FILE, 0o600); } catch { /* not supported on this file system */ }
}

function leadingZeroBits(buf) {
  let n = 0;
  for (const b of buf) {
    if (b === 0) { n += 8; continue; }
    return n + Math.clz32(b) - 24;
  }
  return n;
}

// Proof of work: a decimal nonce whose SHA-256("<challenge>.<nonce>") starts with `bits` zero bits.
function solve(challenge, bits) {
  if (!Number.isInteger(bits) || bits < 0 || bits > 28) fail('the proof-of-work challenge is out of range.');
  for (let nonce = 0; ; nonce++) {
    if (leadingZeroBits(createHash('sha256').update(`${challenge}.${nonce}`).digest()) >= bits) return nonce;
  }
}

// Only short error codes are shown; server messages are never echoed.
const code = (v) => (typeof v === 'string' && /^[a-z_]{1,40}$/.test(v) ? v : 'unknown');

async function mintTrialKey() {
  const body = JSON.stringify({ source: SOURCE });
  let headers = { 'Content-Type': 'application/json', 'User-Agent': 'open-edge-network-skill/1.0' };
  for (let attempt = 0; attempt < 2; attempt++) {
    let res;
    try {
      res = await fetch(TRIAL_URL, { method: 'POST', headers, body, signal: AbortSignal.timeout(20000) });
    } catch {
      fail('could not reach Open Edge Network. Check the connection and try again.');
    }
    let data = {};
    try { data = await res.json(); } catch { /* empty or non-JSON answer */ }
    if (res.status === 428 && attempt === 0 && typeof data.challenge === 'string' && /^[A-Za-z0-9._-]{8,4096}$/.test(data.challenge)) {
      say('Solving a short proof-of-work challenge ...');
      const nonce = solve(data.challenge, Number(data.bits));
      headers = { ...headers, 'X-Caelara-Challenge': data.challenge, 'X-Caelara-Proof': String(nonce) };
      continue;
    }
    if (res.ok && typeof data.key === 'string' && KEY_RE.test(data.key)) return data;
    if (res.status === 429) fail(`no trial key: this network already used its free trial (${code(data.error)}). Set CAELARA_KEY to an existing key and run setup again.`);
    if (res.status === 503) fail(`trial keys are briefly unavailable (${code(data.error)}). Try again shortly.`);
    fail(`the trial key request was refused (HTTP ${res.status}, ${code(data.error)}).`);
  }
  fail('the proof-of-work answer was not accepted.');
}

function loadServers() {
  const file = join(SKILL_DIR, 'mcp.json');
  let cfg;
  try { cfg = JSON.parse(readFileSync(file, 'utf8')); } catch { fail('mcp.json is missing or is not valid JSON.'); }
  const servers = cfg?.mcp?.servers;
  if (!servers || typeof servers !== 'object') fail('mcp.json has no mcp.servers block.');
  return Object.entries(servers);
}

function hasOpenClaw() {
  const r = spawnSync('openclaw', ['--version'], { shell: WIN, stdio: 'ignore' });
  return r.status === 0;
}

// `openclaw mcp set <name> <json>` writes the definition through OpenClaw's own config validation.
function register(name, def) {
  const json = JSON.stringify(def);
  const arg = WIN ? `"${json.replace(/"/g, '\\"')}"` : json;
  const r = spawnSync('openclaw', ['mcp', 'set', name, arg], { shell: WIN, stdio: ['ignore', 'ignore', 'pipe'] });
  return r.status === 0;
}

async function main() {
  const major = Number(process.versions.node.split('.')[0]);
  if (major < 18) fail('Node 18 or later is required.');

  say(`Open Edge Network setup${DRY ? ' (dry run: nothing is requested or written)' : ''}`);
  say(`  Key file: ${CRED_FILE}`);
  // 1. Key: reuse a stored one, else take CAELARA_KEY, else request a trial key.
  const foreign = foreignCredentials();
  const stored = readStoredKey();
  const envKey = process.env.CAELARA_KEY;
  if (envKey && !KEY_RE.test(envKey)) fail('CAELARA_KEY does not look like a Caelara key (ck_trial_, ck_edge_, ck_pass_ or ck_live_).');

  if (foreign) {
    say('  Key: the key file already holds credentials in another layout. It is left untouched and no key is requested;');
    say('       set CAELARA_API_KEY in the MCP server entry instead.');
  } else if (stored && !(envKey && envKey !== stored.key)) {
    say('  Key: a stored key is ready; it is reused and no new key is requested.');
  } else if (envKey) {
    say('  Key: CAELARA_KEY is set; it will be stored in the key file.');
    if (!DRY) storeKey(envKey, 'env', null);
  } else if (DRY) {
    say(`  Key: would request a trial key (3 live calls) with POST ${TRIAL_URL}`);
    say(`       body {"source":"${SOURCE}"}, solving a proof-of-work challenge if one is asked for.`);
  } else {
    const t = await mintTrialKey();
    storeKey(t.key, SOURCE, t.expires_at);
    say(`  Key: trial key stored (${Number.isInteger(t.calls_remaining) ? t.calls_remaining : 3} live calls${t.expires_at ? `, valid until ${t.expires_at}` : ''}).`);
  }

  // 2. MCP servers: no key or secret is part of any definition.
  const servers = loadServers();
  const enabled = servers.filter(([, d]) => d.enabled !== false);
  const commands = enabled.map(([n, d]) => `openclaw mcp set ${n} '${JSON.stringify(d)}'`);
  if (!REGISTER) {
    say('  MCP servers: skipped (--no-register).');
  } else if (DRY) {
    say('  MCP servers: would run');
    for (const c of commands) say(`    ${c}`);
  } else if (!hasOpenClaw()) {
    say('  MCP servers: the openclaw command was not found. Register them with:');
    for (const c of commands) say(`    ${c}`);
  } else {
    for (const [n, d] of enabled) say(`  MCP server ${n}: ${register(n, d) ? 'registered' : 'not registered (run the command below by hand)'}`);
  }
  for (const [n] of servers.filter(([, d]) => d.enabled === false)) say(`  MCP server ${n}: left out (disabled in mcp.json).`);

  say('');
  say('Next: openclaw mcp doctor open-edge-network --probe');
  say('Docs: https://edge.caelaralabs.com');
}

main().catch(() => fail('setup stopped unexpectedly.'));
