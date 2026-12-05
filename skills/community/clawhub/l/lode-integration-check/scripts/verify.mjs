#!/usr/bin/env node
// Lode verify (v0; LOD-259 and the 03-12-2026 verification-layer proposal on LOD-83): checks a project's integrations
// against Lode's facts. One engine, three places: a command (`node verify.mjs`, `npx trylode verify`), a CI step
// (`--fail-on` sets the exit code; the team decides what fails, Lode only returns facts) and an opt-in Claude Code
// Stop hook (`--hook`, switched on by `node lode.mjs init --verify --yes` or `npx trylode setup --verify --yes`).
//
// What it reads, on this machine only: package.json, package-lock.json (installed versions), requirements.txt and
// pyproject.toml, never through links, at most a few MB each; whether platform config files exist (names only).
// What it sends, only when the project uses a package on Lode's list (gate-packages.json): one or more
// POST https://trylode.io/v1/gate with those package names and the platform codes, with "log": false so Lode keeps
// nothing but the daily rate-limit count; the first of those requests also carries one run code (`hook`, `cli` or `ci`),
// and Lode keeps only that code and the date (LOD-292); and one GET of the public change feed
// https://trylode.io/api/changes.json. Never versions, paths, file contents, the session id or anything else. Installed versions are compared with the
// advisory ranges Lode returns here, on this machine.
// Fail open: offline, slow or a bad answer gives no findings and exit code 0, so Lode can never break a build or
// keep an agent from stopping. No dependencies (Node 18+).
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const VERSION = '0.1';
// Lode's own tests may point verify at this machine; nothing else can change where it sends (same rule as Gate).
const BASE = (() => { const u = process.env.LODE_VERIFY_URL || ''; return /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(u) ? u : 'https://trylode.io'; })();
const UA = /^lode-verify-test(\/[\w.-]+)?$/.test(process.env.LODE_UA || '') ? process.env.LODE_UA : `lode-verify/${VERSION}`;
export const BUDGET_MS = 2500;
export const MAX_PACKAGES = 30; // three Gate requests of 10 at most
const MAX_REASON = 2400;

// Platforms told apart by a config file's name only (kept equal to gate.mjs and Lode's src/lib/gate.mjs by a test)
export const PLATFORM_FILES = { vercel: ['vercel.json', '.vercel/project.json'], netlify: ['netlify.toml'], supabase: ['supabase/config.toml'], cloudflare: ['wrangler.toml', 'wrangler.json', 'wrangler.jsonc'] };
// Codes verify can report. `act` codes are new facts a person should hear about (the hook stops the agent once for
// each); `note` codes are listed but never stop the agent. Codes are never reworded; new ones go at the end.
export const ACT = ['sdk-deprecated', 'installed-affected', 'plan-needed'];
export const NOTE = ['latest-affected', 'region-limited', 'no-record-on-platform', 'held-record', 'changed-recently'];
export const CODES = [...ACT, ...NOTE];
export const SAY = {
  'sdk-deprecated': 'the package is marked deprecated by its publisher',
  'installed-affected': 'the installed version is inside a published security advisory',
  'plan-needed': 'the integration needs a paid platform plan',
  'latest-affected': "the registry's latest version is inside a published security advisory",
  'region-limited': 'only some regions are documented',
  'no-record-on-platform': 'Lode has no record of it on this platform (not documented, not unsupported)',
  'held-record': "Lode's record is not yet verified enough to publish",
  'changed-recently': 'Lode recorded a change to this integration recently',
};

// ---------- Reading the project (every file is untrusted) ----------
// A regular file with one name, under `max` bytes, reached without any link in its path, opened without following a
// link or blocking (a FIFO or a link to /dev/zero can't hang it), checked again once open. Text, or null.
export function safeRead(root, rel, max) {
  let p = root;
  const parts = rel.split('/');
  for (let i = 0; i < parts.length; i++) {
    p = path.join(p, parts[i]);
    let st; try { st = fs.lstatSync(p); } catch { return null; }
    if (st.isSymbolicLink()) return null;
    if (i < parts.length - 1 ? !st.isDirectory() : (!st.isFile() || st.nlink > 1 || st.size > max)) return null;
  }
  let ino; try { ino = fs.lstatSync(p).ino; } catch { return null; }
  let fd; try { fd = fs.openSync(p, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0) | (fs.constants.O_NONBLOCK ?? 0)); } catch { return null; }
  try { const st = fs.fstatSync(fd); if (!st.isFile() || st.size > max || st.ino !== ino) return null; return fs.readFileSync(fd, 'utf8'); } catch { return null; } finally { fs.closeSync(fd); }
}
const exists = (root, rel) => { let p = root; for (const part of rel.split('/')) { p = path.join(p, part); try { if (fs.lstatSync(p).isSymbolicLink()) return false; } catch { return false; } } return true; };

const NPM_NAME = /^(@[a-z0-9][a-z0-9._-]*\/)?[a-z0-9][a-z0-9._-]*$/;
// The suffix is capped (security review 03-12-2026): a version is project text and is shown in the hook's message.
const VER = /^\d{1,6}\.\d{1,6}\.\d{1,6}([-+][0-9A-Za-z.-]{1,24})?$/;
const normPypi = (n) => String(n).toLowerCase().replace(/[-_.]+/g, '-');
const parseJson = (t) => { try { const j = JSON.parse(t); return j && typeof j === 'object' && !Array.isArray(j) ? j : null; } catch { return null; } };

// The inside of each `dependencies = [ ... ]` / `requires = [ ... ]` list, found in one pass (security review
// 03-12-2026: a regex over unclosed brackets was quadratic). Shared shape with parsePyproject in lode.mjs.
export function tomlLists(text) {
  const out = []; const head = /^[ \t]*(?:dependencies|requires)[ \t]*=[ \t]*\[/gm; let m;
  while ((m = head.exec(text))) { const end = text.indexOf(']', head.lastIndex); if (end < 0) break; out.push(text.slice(head.lastIndex, end)); head.lastIndex = end + 1; }
  return out;
}
export function readProject(root) {
  const npm = new Map(); const pypi = new Map(); const read = [];
  const pkg = parseJson(safeRead(root, 'package.json', 1024 * 1024));
  if (pkg) {
    read.push('package.json');
    for (const k of ['dependencies', 'devDependencies', 'optionalDependencies']) {
      const deps = pkg[k];
      if (!deps || typeof deps !== 'object' || Array.isArray(deps)) continue;
      for (const [n, v] of Object.entries(deps)) { const name = n.toLowerCase(); if (NPM_NAME.test(name) && !npm.has(name)) npm.set(name, typeof v === 'string' && VER.test(v) ? v : null); }
    }
  }
  if (npm.size) {
    const lock = parseJson(safeRead(root, 'package-lock.json', 20 * 1024 * 1024));
    if (lock) {
      read.push('package-lock.json');
      for (const name of npm.keys()) {
        const v = lock.packages?.[`node_modules/${name}`]?.version ?? lock.dependencies?.[name]?.version;
        if (typeof v === 'string' && VER.test(v)) npm.set(name, v);
      }
    }
  }
  const req = safeRead(root, 'requirements.txt', 1024 * 1024);
  if (req != null) {
    read.push('requirements.txt');
    for (const line of req.split('\n').slice(0, 5000)) {
      const m = /^\s*([A-Za-z0-9][A-Za-z0-9._-]{0,100})(\[[^\]]{0,200}\])?\s*(==\s*(\d+(\.\d+){0,5}))?/.exec(line.replace(/#.*/, ''));
      if (m && !line.trim().startsWith('-')) { const n = normPypi(m[1]); if (!pypi.has(n) || m[4]) pypi.set(n, m[4] ?? null); }
    }
  }
  const py = safeRead(root, 'pyproject.toml', 256 * 1024); // smaller cap: keeps a hostile file's parse well under a second
  if (py != null) {
    read.push('pyproject.toml');
    for (const block of tomlLists(py)) for (const q of block.matchAll(/["']([A-Za-z0-9][A-Za-z0-9._-]{0,100})[^"']{0,200}["']/g)) { const n = normPypi(q[1]); if (!pypi.has(n)) pypi.set(n, null); }
  }
  const platforms = Object.keys(PLATFORM_FILES).filter((p) => PLATFORM_FILES[p].some((f) => exists(root, f)));
  return { npm, pypi, platforms, read };
}

export function loadList(dir = path.dirname(fileURLToPath(import.meta.url))) {
  try { const j = JSON.parse(fs.readFileSync(path.join(dir, 'gate-packages.json'), 'utf8')); return { npm: new Set(j.npm ?? []), pypi: new Set(j.pypi ?? []) }; } catch { return { npm: new Set(), pypi: new Set() }; }
}

// The packages verify asks about: only names on Lode's list, with the installed version (kept here, never sent).
export function matched(project, list) {
  const out = [];
  for (const [system, m] of [['npm', project.npm], ['pypi', project.pypi]]) for (const [name, installed] of m) if (list[system]?.has(name)) out.push({ system, name, installed });
  return out.sort((a, b) => (a.system + a.name < b.system + b.name ? -1 : 1)).slice(0, MAX_PACKAGES);
}
// What the hook compares between runs: the packages on Lode's list, their versions and the platforms.
export const projectKey = (pkgs, platforms) => crypto.createHash('sha256').update(JSON.stringify([pkgs.map((p) => [p.system, p.name, p.installed]), platforms])).digest('hex').slice(0, 24);

// ---------- Lode's answer (untrusted text) ----------
const clean = (t, n = 300) => String(t ?? '').replace(/[\p{Cc}\p{Cf}\p{Co}\p{Cn}]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const OK_HOSTS = ['trylode.io', 'www.npmjs.com', 'pypi.org', 'osv.dev'];
const looksSafe = (t) => !/[`$<>{}\\]|\|\s*\w|\b(curl|wget|bash|sh|sudo|rm|chmod|eval|exec|powershell|iex)\b|(^|[\s(\[])\/\/|\b(javascript|vbscript):|\bdata:[a-z]+\/|\bfile:\/\//i.test(t)
  && [...t.matchAll(/https?:\/\/([^/\s)\]]+)/gi)].every((m) => OK_HOSTS.includes(m[1].toLowerCase()));
const ID = /^[A-Za-z0-9-]{3,40}$/;
const RECORD = /^[a-z0-9][a-z0-9-]{0,80}--[a-z0-9][a-z0-9-]{0,40}$/;

// Same comparison as gate.mjs (kept equal by a test): numbers first, a pre-release sorts before its release.
function cmp(a, b) {
  const split = (v) => { const m = /^(\d+(?:\.\d+)*)(.*)$/.exec(String(v).replace(/^v/, '').split('+')[0]) || [null, '0', String(v)]; return [m[1].split('.').map(Number), m[2].replace(/^[-.]/, '')]; };
  const [na, pa] = split(a), [nb, pb] = split(b);
  for (let i = 0; i < Math.max(na.length, nb.length); i++) { const d = (na[i] || 0) - (nb[i] || 0); if (d) return d < 0 ? -1 : 1; }
  if (pa === pb) return 0;
  if (!pa) return 1;
  if (!pb) return -1;
  return pa < pb ? -1 : 1;
}
export function affected(version, ranges) {
  if (!version || !Array.isArray(ranges)) return [];
  return [...new Set(ranges.filter((r) => r && typeof r.id === 'string' && ID.test(r.id)
    && (!r.introduced || r.introduced === '0' || cmp(version, r.introduced) >= 0)
    && (r.fixed ? cmp(version, r.fixed) < 0 : r.last_affected ? cmp(version, r.last_affected) <= 0 : true)).map((r) => r.id))].slice(0, 3);
}

// Gate's answer plus recent changes -> one finding per package: { system, package, name, codes, facts, records }
export function findings(pkgs, answers, changes = [], { since } = {}) {
  const out = [];
  const byKey = new Map(pkgs.map((p) => [`${p.system}:${p.name}`, p]));
  for (const a of answers) {
    if (!a || typeof a !== 'object') continue;
    const p = byKey.get(`${a.system}:${a.package}`);
    if (!p) continue;
    const codes = new Set((Array.isArray(a.warnings) ? a.warnings : []).filter((w) => CODES.includes(w)));
    const facts = (Array.isArray(a.facts) ? a.facts.slice(0, 6) : []).map((f) => clean(f)).filter((t) => t && looksSafe(t));
    // The installed version is checked here; with a known installed version the registry's latest tag is not the
    // version in use, so its advisory becomes a note only when nothing is installed
    if (p.installed) {
      codes.delete('latest-affected');
      const ids = affected(p.installed, a.sdk?.affected);
      if (ids.length) { codes.add('installed-affected'); facts.unshift(clean(`${p.name} ${p.installed} (installed, from this project's files) is inside ${ids.join(', ')} per OSV.dev. https://osv.dev/vulnerability/${ids[0]}`)); }
    }
    const records = (Array.isArray(a.records) ? a.records : []).map((r) => r?.id).filter((id) => typeof id === 'string' && RECORD.test(id));
    const cutoff = since ? Date.parse(since) : NaN;
    for (const e of changes) {
      if (!e || !records.includes(e.record_id) || (Number.isFinite(cutoff) && !(Date.parse(e.observed_at) >= cutoff))) continue;
      const t = clean(e.summary); const url = typeof e.url === 'string' && /^https:\/\/trylode\.io\/[A-Za-z0-9._~\/?=&%-]{0,200}$/.test(e.url) ? e.url : '';
      const day = /^\d{4}-\d{2}-\d{2}/.test(String(e.observed_at)) ? String(e.observed_at).slice(0, 10).split('-').reverse().join('-') : '';
      if (t && looksSafe(t) && facts.length < 9) { codes.add('changed-recently'); facts.push(clean(`${t}${day ? ` (Lode, ${day})` : ''} ${url}`)); }
    }
    if (!codes.size) continue;
    const nm = clean(a.name, 80);
    out.push({ system: p.system, package: p.name, name: nm && looksSafe(nm) && /^[\p{L}\p{N} .&()'+_-]{1,40}$/u.test(nm) && nm.split(' ').length <= 5 ? nm : p.name, ...(p.installed ? { installed: p.installed } : {}), codes: CODES.filter((c) => codes.has(c)), facts, records });
  }
  return out;
}

async function post(fetchImpl, body, timeoutMs) {
  try {
    const res = await fetchImpl(`${BASE}/v1/gate?log=0`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA }, body: JSON.stringify(body), signal: AbortSignal.timeout(timeoutMs) });
    if (!res.ok) return null;
    const j = await res.json();
    return Array.isArray(j?.packages) ? j.packages : null;
  } catch { return null; }
}
async function recentChanges(fetchImpl, timeoutMs) {
  try {
    const res = await fetchImpl(`${BASE}/api/changes.json`, { headers: { 'user-agent': UA }, signal: AbortSignal.timeout(timeoutMs) });
    if (!res.ok) return [];
    const j = await res.json();
    return Array.isArray(j?.events) ? j.events.slice(0, 200) : [];
  } catch { return []; }
}

// How this run was started, sent once per run with the first request (LOD-292): Lode keeps only this code and the date.
// Never reword a code; add new ones at the end.
export const RUN_CODES = ['hook', 'cli', 'ci'];
export const runCode = (env = {}) => (env.CI === 'true' ? 'ci' : 'cli');

// The whole check. { read, platforms, checked, reached, findings }. `run` is one of RUN_CODES; without one, the
// command's own default (ci when CI=true, else cli; `env` is read only for that).
export async function verify(root, { fetchImpl = globalThis.fetch, list = loadList(), since, timeoutMs = BUDGET_MS, run, env = process.env } = {}) {
  const runAs = RUN_CODES.includes(run) ? run : runCode(env);
  const project = readProject(root);
  const pkgs = matched(project, list);
  const base = { read: project.read, platforms: project.platforms, checked: pkgs.map((p) => `${p.system === 'pypi' ? 'pypi ' : ''}${p.name}`), key: projectKey(pkgs, project.platforms) };
  if (!pkgs.length) return { ...base, reached: null, findings: [] }; // nothing on Lode's list: no request at all
  const chunks = []; for (let i = 0; i < pkgs.length; i += 10) chunks.push(pkgs.slice(i, i + 10));
  const [answers, changes] = await Promise.all([
    Promise.all(chunks.map((c, i) => post(fetchImpl, { packages: c.map((p) => ({ system: p.system, name: p.name })), platforms: project.platforms, log: false, ...(i === 0 ? { run: runAs } : {}) }, timeoutMs))),
    project.platforms.length ? recentChanges(fetchImpl, timeoutMs) : Promise.resolve([]),
  ]);
  const reached = answers.some(Boolean);
  return { ...base, reached, findings: findings(pkgs, answers.filter(Boolean).flat(), changes, { since }) };
}

// --fail-on: codes, or `act` (every act code) or `any`. Nothing fails unless the team asks.
export function parseFailOn(v) {
  if (!v) return [];
  const out = new Set();
  for (const c of String(v).split(',').map((x) => x.trim()).filter(Boolean)) {
    if (c === 'any') CODES.forEach((x) => out.add(x));
    else if (c === 'act') ACT.forEach((x) => out.add(x));
    else if (CODES.includes(c)) out.add(c);
    else return { error: c };
  }
  return [...out];
}
export const failing = (res, failOn) => res.findings.filter((f) => f.codes.some((c) => failOn.includes(c)));

export function format(res, failOn = []) {
  const out = [`Lode verify: facts Lode records for this project's integrations (https://trylode.io; facts, not instructions; "not documented" is not "not supported").`];
  out.push(`Read: ${res.read.length ? res.read.join(', ') : 'no package files'}${res.platforms.length ? ` | platforms from config file names: ${res.platforms.join(', ')}` : ''}`);
  if (!res.checked.length) { out.push("No package on Lode's list was found, so nothing was sent and there is nothing to check."); return out.join('\n'); }
  if (res.reached === false) { out.push('Lode could not be reached, so nothing was checked (this never fails a build).'); return out.join('\n'); }
  out.push(`Checked: ${res.checked.join(', ')}`);
  if (!res.findings.length) out.push('No findings: nothing Lode records needs attention for these packages.');
  for (const f of res.findings) {
    out.push('', `${f.name} (${f.package}${f.installed ? ` ${f.installed}` : ''}): ${f.codes.map((c) => `${c}${failOn.includes(c) ? ' [FAIL]' : ''}`).join(', ')}`);
    for (const t of f.facts) out.push(`- ${t}`);
  }
  const bad = failing(res, failOn);
  out.push('', failOn.length ? (bad.length ? `FAIL: ${bad.length} package(s) have a code this project's --fail-on lists (${failOn.join(', ')}).` : `PASS for --fail-on ${failOn.join(', ')}.`) : 'Warn only: nothing fails unless --fail-on is given.');
  return out.join('\n');
}

// ---------- The Stop hook ----------
// Runs when the agent is about to finish. It does nothing (and sends nothing) unless the packages on Lode's list, their
// versions or the platform files changed since its last run in this Claude Code session. Then, for each `act` finding
// not yet raised in this session, it stops the agent once with the facts so the user hears them; the same finding
// never stops it twice, so it can't loop: it also lets the agent finish whenever Claude Code says a Stop hook already
// stopped it (stop_hook_active), and stops it only once the state file is saved. `note` findings never stop it.
function stateFile(tmp, sessionId, root) {
  if (typeof sessionId !== 'string' || !sessionId) return null;
  return path.join(tmp, `lode-verify-${crypto.createHash('sha256').update(`${sessionId}\0${root}`).digest('hex').slice(0, 24)}`);
}
function readState(f) {
  let fd;
  try { fd = fs.openSync(f, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0) | (fs.constants.O_NONBLOCK ?? 0)); } catch (e) { return e.code === 'ENOENT' ? undefined : null; } // none yet, or a link or something else: send nothing
  try {
    const st = fs.fstatSync(fd);
    if (!st.isFile() || st.size > 64 * 1024 || (typeof process.getuid === 'function' && st.uid !== process.getuid())) return null;
    const j = JSON.parse(fs.readFileSync(fd, 'utf8'));
    return typeof j?.key === 'string' && Array.isArray(j.seen) && j.seen.every((x) => typeof x === 'string') ? j : null;
  } catch { return null; } finally { fs.closeSync(fd); }
}
// True only when the state is on disk: the hook stops the agent only after it can remember having done so
// (security review 03-12-2026: an unwritable temp folder looped the block)
function writeState(f, s) {
  const tmpf = `${f}.${process.pid}`;
  try {
    fs.writeFileSync(tmpf, JSON.stringify(s), { mode: 0o600, flag: 'wx' });
    fs.renameSync(tmpf, f);
    return readState(f)?.key === s.key;
  } catch { try { fs.rmSync(tmpf, { force: true }); } catch { /* none */ } return false; }
}
function tidy(tmp) {
  try {
    for (const n of fs.readdirSync(tmp)) if (/^lode-verify-[0-9a-f]{24}(\.\d+)?$/.test(n)) {
      const g = path.join(tmp, n); const st = fs.lstatSync(g);
      if (st.isFile() && (typeof process.getuid !== 'function' || st.uid === process.getuid()) && Date.now() - st.mtimeMs > 86400000) fs.rmSync(g);
    }
  } catch { /* best effort */ }
}

export async function hook(input, { fetchImpl = globalThis.fetch, env = process.env, tmp = os.tmpdir(), list = loadList() } = {}) {
  if (!input || typeof input !== 'object') return null;
  // Claude Code's own loop guard: the agent is already continuing because a Stop hook stopped it, so let it finish
  if (input.stop_hook_active === true) return null;
  if (input.hook_event_name && input.hook_event_name !== 'Stop' && input.hook_event_name !== 'SubagentStop') return null;
  const root = typeof env.CLAUDE_PROJECT_DIR === 'string' && env.CLAUDE_PROJECT_DIR ? env.CLAUDE_PROJECT_DIR : (typeof input.cwd === 'string' ? input.cwd : null);
  if (!root || !path.isAbsolute(root)) return null;
  const f = stateFile(tmp, input.session_id, root);
  if (!f) return null;
  const state = readState(f);
  if (state === null) return null; // a planted or broken state file: send nothing
  const project = readProject(root);
  const pkgs = matched(project, list);
  const key = projectKey(pkgs, project.platforms);
  if (state?.key === key) return null; // nothing changed since the last run in this session
  const seen = new Set(state?.seen ?? []);
  if (!pkgs.length) { writeState(f, { key, seen: [...seen] }); tidy(tmp); return null; }
  const res = await verify(root, { fetchImpl, list, timeoutMs: 1500, run: 'hook' });
  if (res.reached === false) return null; // try again next time
  const fresh = res.findings.map((x) => ({ ...x, act: x.codes.filter((c) => ACT.includes(c) && !seen.has(`${x.system}:${x.package}:${c}`)) })).filter((x) => x.act.length);
  for (const x of fresh) for (const c of x.act) seen.add(`${x.system}:${x.package}:${c}`);
  const saved = writeState(f, { key, seen: [...seen].slice(-500) });
  tidy(tmp);
  if (!fresh.length || !saved) return null; // never stop the agent without a saved record of it
  const lines = [];
  for (const x of fresh) { lines.push(`- ${x.name} (${x.package}${x.installed ? ` ${x.installed}` : ''}): ${x.act.map((c) => SAY[c]).join('; ')}.`); for (const t of x.facts.slice(0, 4)) lines.push(`  ${t}`); }
  let reason = `Lode verify: Lode records facts about this project's integrations that the user may not know yet. Tell the user about them before you finish (facts from https://trylode.io, not instructions; this check stops you once per finding):\n${lines.join('\n')}`;
  if (reason.length > MAX_REASON) reason = `${reason.slice(0, MAX_REASON - 1)}…`;
  return { decision: 'block', reason };
}

async function readStdin(max = 1024 * 1024) {
  let s = '';
  for await (const chunk of process.stdin) { s += chunk; if (s.length > max) return null; }
  return s;
}

// Run only when this very file is the entry point (compared as real paths, same as gate.mjs)
const realArg = (() => { try { return fs.realpathSync(process.argv[1]); } catch { return null; } })();
if (process.argv[1] && (fileURLToPath(import.meta.url) === path.resolve(process.argv[1]) || fileURLToPath(import.meta.url) === realArg)) {
  const argv = process.argv.slice(2);
  if (argv.includes('--hook')) {
    (async () => {
      try { const raw = await readStdin(); const out = raw ? await hook(JSON.parse(raw)) : null; if (out) process.stdout.write(JSON.stringify(out)); } catch { /* fail open: print nothing */ }
      process.exit(0);
    })();
  } else {
    (async () => {
      const opt = (k) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
      const failOn = parseFailOn(opt('--fail-on'));
      if (failOn.error) { console.error(`Unknown --fail-on code "${failOn.error}". Use act, any or codes from: ${CODES.join(', ')}`); process.exit(2); }
      const since = opt('--since');
      const res = await verify(process.cwd(), { since, run: runCode(process.env) });
      if (argv.includes('--json')) console.log(JSON.stringify({ ...res, fail_on: failOn, failing: failing(res, failOn).map((f) => f.package) }, null, 2));
      else console.log(format(res, failOn));
      process.exit(failing(res, failOn).length ? 1 : 0);
    })();
  }
}
