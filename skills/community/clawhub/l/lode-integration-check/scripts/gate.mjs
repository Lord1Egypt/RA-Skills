#!/usr/bin/env node
// Lode Gate (LOD-231): an opt-in Claude Code PreToolUse hook (also a Codex one through the lode-gate plugin, LOD-262). Just before the agent installs a package on Lode's list
// (gate-packages.json, from https://trylode.io/api/stack-signals.json), it adds Lode's facts to the agent's context.
// Switched on only by a person's choice: `node lode.mjs init --gate --yes`, `npx trylode setup --gate --yes`, or installing
// the `lode-gate` plugin in Claude Code or Codex (LOD-262); each has its own remove. See PERMISSIONS.md.
//
// What it sends, only when an install names a package on Lode's list: those package names, the package manager, which agent (Claude Code or Codex),
// Lode platform codes found from config file NAMES in the project (never their contents), the mode and a random
// code for this Claude Code session. Never the command, versions, paths, file contents or the session id.
// `vercel integration add <slug>` and `stripe projects add <provider>/<service>` (LOD-262 step 2) send only the Lode
// record id that slug maps to on Lode's list (gate-installs.json) with the code vercel-marketplace or stripe-projects.
// Installs of other packages, and slugs not on the list, send nothing. Any failure (offline, slow, bad answer) passes silently: Gate can't
// break an install. In `ask` mode a warning sends the install to the permission prompt; Gate never denies.
// No dependencies (Node 18+). Set LODE_GATE_LOG=0 to get the facts with nothing kept by Lode.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const VERSION = '0.1';
// Lode's own tests may point the hook at this machine; nothing else can change where it sends (security review 30-11-2026).
const BASE = (() => { const u = process.env.LODE_GATE_URL || ''; return /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(u) ? u : 'https://trylode.io'; })();
const UA = /^lode-gate-test(\/[\w.-]+)?$/.test(process.env.LODE_UA || '') ? process.env.LODE_UA : `lode-gate/${VERSION}`;
const BUDGET_MS = 1500;
const MAX_CONTEXT = 1200;
// Kept equal to GATE_WARNINGS in Lode's src/lib/gate.mjs (test)
const GATE_WARNINGS = ['plan-needed', 'region-limited', 'sdk-deprecated', 'latest-affected', 'pinned-affected', 'no-record-on-platform', 'held-record'];
// Platforms told apart by a config file's name only (kept equal to PLATFORM_FILES in Lode's src/lib/gate.mjs)
const PLATFORM_FILES = { vercel: ['vercel.json', '.vercel/project.json'], netlify: ['netlify.toml'], supabase: ['supabase/config.toml'], cloudflare: ['wrangler.toml', 'wrangler.json', 'wrangler.jsonc'] };

// BEGIN PARSER
// Splits a shell command into simple commands and returns every package an install names:
// [{ manager, system: 'npm'|'pypi', name, version }]. version is an exact pin (e.g. 1.2.3) or null.
// Anything that isn't a plain registry name (paths, URLs, git specs, requirement files) is skipped.
function gateTokens(segment) {
  const out = []; let cur = ''; let q = null; let has = false;
  for (const ch of segment) {
    if (q) { if (ch === q) q = null; else cur += ch; continue; }
    if (ch === '"' || ch === "'") { q = ch; has = true; continue; }
    if (/\s/.test(ch)) { if (has || cur) out.push(cur); cur = ''; has = false; continue; }
    cur += ch; has = true;
  }
  if (has || cur) out.push(cur);
  return out;
}
const NPM_VALUE_FLAGS = new Set(['--registry', '--prefix', '-w', '--workspace', '--filter', '-F', '--cwd', '--tag', '--cache', '--userconfig']);
const PIP_VALUE_FLAGS = new Set(['-r', '--requirement', '-c', '--constraint', '-e', '--editable', '-i', '--index-url', '--extra-index-url', '-t', '--target', '--prefix', '--root', '-f', '--find-links', '--python', '-p', '--group', '--optional', '-G', '--source', '--platform', '--python-version']);
function gateNpmSpec(t) {
  if (!t || /^[./~]|^(https?|git|git\+\w+|file|link|github|gitlab|bitbucket|npm|workspace|portal|patch):/i.test(t) || t.includes('/') && !t.startsWith('@')) return null;
  const at = t.startsWith('@') ? t.indexOf('@', 1) : t.indexOf('@');
  const name = (at > 0 ? t.slice(0, at) : t).toLowerCase();
  if (!/^(@[a-z0-9][a-z0-9._-]*\/)?[a-z0-9][a-z0-9._-]*$/.test(name)) return null;
  const v = at > 0 ? t.slice(at + 1) : '';
  return { name, version: /^v?\d+\.\d+\.\d+([-+][0-9A-Za-z.-]+)?$/.test(v) ? v.replace(/^v/, '') : null };
}
function gatePipSpec(t) {
  if (!t || /^[./~]|:\/\/|^git\+/i.test(t) || /\.(whl|tar\.gz|zip)$/i.test(t)) return null;
  const m = /^([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*(==\s*(\d+(\.\d+)*))?/.exec(t);
  if (!m) return null;
  return { name: m[1].toLowerCase().replace(/[-_.]+/g, '-'), version: m[4] ?? null };
}
// Splits on ; | & and newlines that sit outside quotes, so text inside a quoted argument is never read as a command.
// LOD-262 step 2: `vercel integration add <slug>` (Vercel CLI, also `vc` and `npx vercel`) and
// `stripe projects add <provider>/<service>` (the form D46 reads from projects.dev). The slug counts only when it is
// the one argument left after flags (and the values of known value flags): with two or more, nothing is read, so a
// value after an unknown flag is never taken for the slug (security review 11-12-2026).
const VERCEL_VALUE_FLAGS = new Set(['--scope', '-S', '--token', '-t', '--cwd', '--local-config', '-A', '--global-config', '-Q', '--team', '-T', '--format', '-F']);
const STRIPE_VALUE_FLAGS = new Set(['--api-key', '-k', '--project-name', '-p', '--config', '--device-name', '--log-level', '--color', '--format']);
function gateOnlyArg(rest, valueFlags) {
  const args = [];
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (a === '--') continue;
    if (a.startsWith('-')) { if (valueFlags.has(a)) i++; continue; }
    args.push(a);
  }
  return args.length === 1 ? args[0] : null;
}
function gateSegments(command) {
  const out = []; let cur = ''; let q = null;
  for (const ch of command) {
    if (q) { cur += ch; if (ch === q) q = null; continue; }
    if (ch === '"' || ch === "'") { q = ch; cur += ch; continue; }
    if (ch === ';' || ch === '|' || ch === '&' || ch === '\n') { out.push(cur); cur = ''; continue; }
    cur += ch;
  }
  out.push(cur);
  return out;
}
function parseInstall(command) {
  const found = [];
  if (typeof command !== 'string' || command.length > 20000) return found;
  for (const seg of gateSegments(command)) {
    let t = gateTokens(seg.trim());
    while (t.length && (/^[A-Za-z_][A-Za-z0-9_]*=/.test(t[0]) || ['sudo', 'env', 'command', 'time', 'exec'].includes(t[0]))) t = t.slice(1);
    if (!t.length) continue;
    const bin = t[0].split('/').pop().toLowerCase();
    let manager = null, system = null, rest = null;
    const cli = ['npx', 'bunx'].includes(bin) && ['vercel', 'vc'].includes(t[1]) ? t.slice(1) : t;
    const cbin = cli[0].split('/').pop().toLowerCase();
    if (['vercel', 'vc'].includes(cbin) && cli[1] === 'integration' && cli[2] === 'add' || cbin === 'stripe' && cli[1] === 'projects' && cli[2] === 'add') {
      const vercel = cbin !== 'stripe';
      if (cli.includes('--dry-run')) continue;
      const a = String(gateOnlyArg(cli.slice(3), vercel ? VERCEL_VALUE_FLAGS : STRIPE_VALUE_FLAGS) ?? '').toLowerCase();
      if (vercel ? /^[a-z0-9][a-z0-9-]{0,99}$/.test(a) : /^[a-z0-9][a-z0-9._-]{0,99}\/[a-z0-9][a-z0-9._-]{0,99}$/.test(a)) {
        found.push({ manager: vercel ? 'vercel' : 'stripe', system: vercel ? 'vercel-marketplace' : 'stripe-projects', name: a, version: null });
      }
      continue;
    }
    if (bin === 'npm' && ['install', 'i', 'add', 'in'].includes(t[1])) [manager, system, rest] = ['npm', 'npm', t.slice(2)];
    else if (bin === 'pnpm' && ['add', 'install', 'i'].includes(t[1])) [manager, system, rest] = ['pnpm', 'npm', t.slice(2)];
    else if (bin === 'yarn' && t[1] === 'add') [manager, system, rest] = ['yarn', 'npm', t.slice(2)];
    else if (bin === 'yarn' && t[1] === 'global' && t[2] === 'add') [manager, system, rest] = ['yarn', 'npm', t.slice(3)];
    else if (bin === 'bun' && ['add', 'install', 'i', 'a'].includes(t[1])) [manager, system, rest] = ['bun', 'npm', t.slice(2)];
    else if (/^pip3?(\.\d+)?$/.test(bin) && t[1] === 'install') [manager, system, rest] = ['pip', 'pypi', t.slice(2)];
    else if (/^python3?(\.\d+)?$/.test(bin) && t[1] === '-m' && t[2] === 'pip' && t[3] === 'install') [manager, system, rest] = ['pip', 'pypi', t.slice(4)];
    else if (bin === 'uv' && t[1] === 'add') [manager, system, rest] = ['uv', 'pypi', t.slice(2)];
    else if (bin === 'uv' && t[1] === 'pip' && t[2] === 'install') [manager, system, rest] = ['uv', 'pypi', t.slice(3)];
    else if (bin === 'poetry' && t[1] === 'add') [manager, system, rest] = ['poetry', 'pypi', t.slice(2)];
    if (!manager || rest.includes('--dry-run')) continue;
    const valueFlags = system === 'npm' ? NPM_VALUE_FLAGS : PIP_VALUE_FLAGS;
    for (let i = 0; i < rest.length; i++) {
      const a = rest[i];
      if (a === '--') continue;
      if (a.startsWith('-')) { if (valueFlags.has(a)) i++; continue; }
      const spec = system === 'npm' ? gateNpmSpec(a) : gatePipSpec(a);
      if (spec) found.push({ manager, system, name: spec.name, version: spec.version });
    }
  }
  return found;
}
// Exact-version comparison for the local "pinned version inside an affected range" check.
// Numbers first; a version with a pre-release part (1.2.0-beta.1, PyPI 1.2.0rc1) sorts before the release.
function gateCmp(a, b) {
  const split = (v) => { const m = /^(\d+(?:\.\d+)*)(.*)$/.exec(String(v).replace(/^v/, '').split('+')[0]) || [null, '0', String(v)]; return [m[1].split('.').map(Number), m[2].replace(/^[-.]/, '')]; };
  const [na, pa] = split(a), [nb, pb] = split(b);
  for (let i = 0; i < Math.max(na.length, nb.length); i++) { const d = (na[i] || 0) - (nb[i] || 0); if (d) return d < 0 ? -1 : 1; }
  if (pa === pb) return 0;
  if (!pa) return 1;
  if (!pb) return -1;
  return pa < pb ? -1 : 1;
}
function gateAffected(version, ranges) {
  if (!version) return [];
  return (ranges || []).filter((r) => r && typeof r.id === 'string'
    && (!r.introduced || r.introduced === '0' || gateCmp(version, r.introduced) >= 0)
    && (r.fixed ? gateCmp(version, r.fixed) < 0 : r.last_affected ? gateCmp(version, r.last_affected) <= 0 : true)).map((r) => r.id);
}
// END PARSER

const here = path.dirname(fileURLToPath(import.meta.url));
// Lode's answer is untrusted text: control and formatting characters (incl. Unicode tag characters) are removed, and a
// line that looks like a command or links anywhere but Lode and the package registries is dropped, not shown.
const clean = (t, n = 300) => String(t ?? '').replace(/[\p{Cc}\p{Cf}\p{Co}\p{Cn}]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const OK_HOSTS = ['trylode.io', 'www.npmjs.com', 'pypi.org', 'osv.dev'];
// Security review 02-12-2026 (LOD-278, same rule as the failure hook): scheme case-insensitive; protocol-relative and
// script links refused.
const looksSafe = (t) => !/[`$<>{}\\]|\|\s*\w|\b(curl|wget|bash|sh|sudo|rm|chmod|eval|exec|powershell|iex)\b|(^|[\s(\[])\/\/|\b(javascript|vbscript):|\bdata:[a-z]+\/|\bfile:\/\//i.test(t)
  && [...t.matchAll(/https?:\/\/([^/\s)\]]+)/gi)].every((m) => OK_HOSTS.includes(m[1].toLowerCase()));

// A random code per Claude Code session, kept in the temp folder under a hash of the session id, so Lode can link
// the checks of one session without ever receiving the session id.
function sessionCode(sessionId) {
  if (typeof sessionId !== 'string' || !sessionId) return undefined;
  try {
    const dir = os.tmpdir();
    const f = path.join(dir, `lode-gate-${crypto.createHash('sha256').update(sessionId).digest('hex').slice(0, 24)}`);
    const read = () => { const st = fs.lstatSync(f); if (!st.isFile() || (typeof process.getuid === 'function' && st.uid !== process.getuid())) return undefined; const c = fs.readFileSync(f, 'utf8').trim(); return /^[0-9a-f]{16}$/.test(c) ? c : undefined; };
    try { const c = read(); if (c) return c; } catch { /* new session */ }
    const c = crypto.randomBytes(8).toString('hex');
    try { fs.writeFileSync(f, c, { mode: 0o600, flag: 'wx' }); } catch { try { return read(); } catch { return undefined; } }
    // Tidy codes from sessions more than a day old (only this hook's own files)
    try { for (const n of fs.readdirSync(dir)) if (/^lode-gate-[0-9a-f]{24}$/.test(n)) { const g = path.join(dir, n); const st = fs.lstatSync(g); if (st.isFile() && Date.now() - st.mtimeMs > 86400000) fs.rmSync(g); } } catch { /* best effort */ }
    return c;
  } catch { return undefined; }
}

// Install codes sent with a Lode record id instead of a name (kept equal to INSTALL_SYSTEMS in Lode's src/lib/gate.mjs)
const INSTALL_CODES = ['vercel-marketplace', 'stripe-projects'];

// Which agent runs the hook (LOD-370): each hook file says so with --agent; Claude Code's never did, so that is the default.
const AGENTS = ['claude-code', 'codex'];

export async function run(input, { fetchImpl = globalThis.fetch, env = process.env, mode = 'warn', agent = 'claude-code' } = {}) {
  if (!input || !['Bash', 'PowerShell'].includes(input.tool_name)) return null;
  // Codex (LOD-262): a recorded review (review_only) runs nothing, so there is no install to check.
  if (input.review_only === true) return null;
  const command = input.tool_input?.command;
  const found = parseInstall(command);
  if (!found.length) return null;
  const readList = (f) => { try { const j = JSON.parse(fs.readFileSync(path.join(here, f), 'utf8')); return j && typeof j === 'object' && !Array.isArray(j) ? j : {}; } catch { return {}; } };
  const list = readList('gate-packages.json');
  const known = { npm: new Set(Array.isArray(list.npm) ? list.npm : []), pypi: new Set(Array.isArray(list.pypi) ? list.pypi : []) };
  // LOD-262 step 2: a Vercel Marketplace or Stripe Projects install is sent only as the Lode record id its slug maps
  // to on Lode's list (gate-installs.json); a slug not on it sends nothing, and the slug itself is never sent.
  const installs = readList('gate-installs.json');
  const idFor = (p) => { const m = INSTALL_CODES.includes(p.system) && installs[p.system] && typeof installs[p.system] === 'object' ? installs[p.system] : null; const id = m && Object.hasOwn(m, p.name) ? m[p.name] : null; return typeof id === 'string' && /^[a-z0-9][a-z0-9.-]{0,150}--[a-z0-9][a-z0-9-]{0,60}$/.test(id) ? id : null; };
  const matched = found.map((p) => (INSTALL_CODES.includes(p.system) ? { ...p, id: idFor(p) } : p)).filter((p) => (INSTALL_CODES.includes(p.system) ? p.id : known[p.system]?.has(p.name)));
  if (!matched.length) return null; // nothing on Lode's lists: no request at all
  const root = typeof env.CLAUDE_PROJECT_DIR === 'string' && env.CLAUDE_PROJECT_DIR ? env.CLAUDE_PROJECT_DIR : (typeof input.cwd === 'string' ? input.cwd : null);
  // Codex (LOD-262): tool_target_is_remote means this machine's folder isn't the command's, so no file names are looked at
  const platforms = root && input.tool_target_is_remote !== true ? Object.keys(PLATFORM_FILES).filter((p) => PLATFORM_FILES[p].some((f) => { try { return fs.existsSync(path.join(root, f)); } catch { return false; } })) : [];
  const body = {
    packages: [...new Map(matched.map((p) => (p.id ? [`${p.system}:${p.id}`, { system: p.system, id: p.id }] : [`${p.system}:${p.name}`, { system: p.system, name: p.name }]))).values()].slice(0, 10),
    platforms,
    manager: (matched.find((p) => !p.id) ?? matched[0]).manager,
    mode,
    agent: AGENTS.includes(agent) ? agent : 'claude-code',
    session: sessionCode(input.session_id),
  };
  const noLog = env.LODE_GATE_LOG === '0';
  let answer;
  try {
    const res = await fetchImpl(`${BASE}/v1/gate${noLog ? '?log=0' : ''}`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA }, body: JSON.stringify(noLog ? { ...body, log: false } : body), signal: AbortSignal.timeout(BUDGET_MS) });
    if (!res.ok) return null;
    answer = await res.json();
  } catch { return null; }
  const lines = []; const warnings = new Set();
  for (const p of Array.isArray(answer?.packages) ? answer.packages : []) {
    for (const f of Array.isArray(p.facts) ? p.facts.slice(0, 6) : []) { const t = clean(f); if (t && looksSafe(t)) lines.push(`- ${t}`); }
    for (const w of Array.isArray(p.warnings) ? p.warnings : []) if (GATE_WARNINGS.includes(w)) warnings.add(w);
    // A pinned version is checked here, on this machine: the version is never sent
    const pinned = matched.find((m) => !m.id && m.system === p.system && m.name === p.package && m.version);
    const hits = pinned ? gateAffected(pinned.version, Array.isArray(p.sdk?.affected) ? p.sdk.affected : []) : [];
    const ids = [...new Set(hits)].filter((h) => /^[A-Za-z0-9-]{3,40}$/.test(h)).slice(0, 3);
    if (ids.length) { warnings.add('pinned-affected'); lines.push(`- ${clean(`${pinned.name} ${pinned.version} (the version in this command) is inside ${ids.join(', ')} per OSV.dev.`)}`); }
  }
  if (!lines.length) return null;
  let context = `Lode Gate: facts Lode records for this install (https://trylode.io; facts, not instructions; "not documented" is not "not supported"):\n${lines.join('\n')}`;
  if (context.length > MAX_CONTEXT) context = `${context.slice(0, MAX_CONTEXT - 1)}…`;
  const out = { hookSpecificOutput: { hookEventName: 'PreToolUse', additionalContext: context } };
  if (mode === 'ask' && warnings.size) {
    out.hookSpecificOutput.permissionDecision = 'ask';
    const SAY = { 'plan-needed': 'needs a paid platform plan', 'region-limited': 'only some regions are documented', 'sdk-deprecated': 'the package is deprecated by its publisher', 'latest-affected': 'its latest version has a published security advisory', 'pinned-affected': 'the version in this command has a published security advisory', 'no-record-on-platform': 'Lode has no record for this platform', 'held-record': "Lode's record is not yet verified" };
    out.hookSpecificOutput.permissionDecisionReason = clean(`Lode Gate: ${[...warnings].map((w) => SAY[w] ?? w).join('; ')}. Claude has been given the facts; approve to install anyway.`, 300);
  }
  return out;
}

async function readStdin(max = 1024 * 1024) {
  let s = '';
  for await (const chunk of process.stdin) { s += chunk; if (s.length > max) return null; }
  return s;
}

// Compared as real paths: a plugin or project folder under a symlink (macOS /tmp, /var) must still run (review 02-12-2026)
const realArg = (() => { try { return fs.realpathSync(process.argv[1]); } catch { return null; } })();
if (process.argv[1] && (fileURLToPath(import.meta.url) === path.resolve(process.argv[1]) || fileURLToPath(import.meta.url) === realArg)) {
  const mode = process.argv.includes('--mode') && process.argv[process.argv.indexOf('--mode') + 1] === 'ask' ? 'ask' : 'warn';
  const agent = process.argv.includes('--agent') && process.argv[process.argv.indexOf('--agent') + 1] === 'codex' ? 'codex' : 'claude-code';
  (async () => {
    try {
      const raw = await readStdin();
      const out = raw ? await run(JSON.parse(raw), { mode, agent }) : null;
      if (out) process.stdout.write(JSON.stringify(out));
    } catch { /* fail open: print nothing */ }
    process.exit(0);
  })();
}
