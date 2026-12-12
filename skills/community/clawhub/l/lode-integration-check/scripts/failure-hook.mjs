#!/usr/bin/env node
// Lode failure hook (LOD-278): an opt-in Claude Code PostToolUseFailure hook (and Codex PostToolUse hook) over Integration Triage.
// When a shell command fails, Claude Code's PostToolUseFailure event hands the hook the command's output. Everything
// below runs on the user's machine: it reads that output to work out (1) which of Lode's symptom codes fits, from fixed
// patterns, (2) the HTTP status number if one is shown, (3) which one app from Lode's list is involved, and (4) the
// platform. Any doubt gives null, and a null means nothing is sent. The output text itself never leaves the machine.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import os from 'node:os';
import crypto from 'node:crypto';

const here = path.dirname(fileURLToPath(import.meta.url));
const MAX_TEXT = 64 * 1024;

// Ordered: the first match wins. Codes are Lode's triage symptom codes (src/lib/triage.mjs SYMPTOMS; test keeps them valid).
export const SYMPTOM_PATTERNS = [
  ['webhook-signature-failed', /\b(webhook|event)\b[^\n]{0,80}\bsignature\b|\bsignature\b[^\n]{0,60}\b(verif|mismatch|invalid|failed)|No signatures found matching/i],
  ['token-expired', /\b(token|session|jwt)\b[^\n]{0,40}\b(expired|has expired|revoked)\b|\bexpired[_ ]token\b/i],
  ['scope-missing', /\b(insufficient|missing)[_ ](scope|permission)s?\b|\bscope\b[^\n]{0,40}\b(required|missing|not granted)\b|\bdoes not have (the )?(required )?(scope|permission)s?\b/i],
  ['rate-limited', /\brate[ _-]?limit(ed)?\b|\btoo many requests\b|\bquota (exceeded|exhausted)\b/i],
  ['runtime-limit-exceeded', /FUNCTION_INVOCATION_TIMEOUT|\bTask timed out after\b|\bfunction (execution )?(timed out|exceeded)\b|\bmemory limit exceeded\b/i],
  ['request-too-large', /\b(payload|request|body)\b[^\n]{0,30}\btoo large\b|\b413\b[^\n]{0,30}\b(payload|request|entity)/i],
  ['config-missing', /\b(missing|undefined|not set|not defined|required)\b[^\n]{0,40}\b(env(ironment)? var(iable)?|api[_ ]?key|secret|token)\b|\b[A-Z][A-Z0-9]*_(API_KEY|SECRET|SECRET_KEY|TOKEN|URL)\b[^\n]{0,30}\b(is )?(missing|undefined|not set|required)\b/],
  ['package-not-found', /Cannot find (module|package) ['"]|ModuleNotFoundError: No module named|ERR_MODULE_NOT_FOUND|Module not found: Can't resolve/],
  ['api-deprecated', /\b(deprecated|no longer supported|has been removed|sunset)\b[^\n]{0,60}\b(api|version|endpoint)\b|\b(api|version|endpoint)\b[^\n]{0,60}\b(deprecated|no longer supported|has been removed)\b/i],
  ['connection-failed', /\b(ENOTFOUND|ECONNREFUSED|ECONNRESET|ETIMEDOUT|EAI_AGAIN|CERT_HAS_EXPIRED|UNABLE_TO_VERIFY_LEAF_SIGNATURE|SELF_SIGNED_CERT_IN_CHAIN)\b|getaddrinfo|socket hang up|Can't reach database server|could not connect to (the )?(database )?server|connection refused/i],
  ['credential-invalid', /\b(invalid|incorrect|bad|unknown)\b[^\n]{0,20}\b(api[_ ]?key|secret|credentials?|token)\b|\bunauthori[sz]ed\b|\bauthentication (failed|error)\b/i],
  ['validation-rejected', /\b(validation (error|failed)|unprocessable entity|invalid[_ ]request[_ ]error)\b/i],
  ['service-outage', /\b(service unavailable|bad gateway|gateway timeout|internal server error)\b/i],
];
// When only a status number is shown
export const STATUS_CODES = { 400: 'validation-rejected', 401: 'credential-invalid', 403: 'scope-missing', 404: 'package-not-found', 409: 'validation-rejected', 413: 'request-too-large', 422: 'validation-rejected', 429: 'rate-limited', 500: 'service-outage', 502: 'service-outage', 503: 'service-outage', 504: 'service-outage' };
const STATUS_RE = /\b(?:status(?:[ _]?code)?\s{0,3}[:=]?\s{0,3}|HTTP\/\d(?:\.\d)?\s{1,3}|statusCode\W{0,3}|code\W{0,3})([45]\d\d)\b|\b([45]\d\d)\s{1,3}(?:Unauthorized|Forbidden|Not Found|Conflict|Too Many Requests|Unprocessable|Bad Request|Internal Server Error|Bad Gateway|Service Unavailable|Gateway Timeout|Payload Too Large)\b/i;

const clip = (t) => (typeof t === 'string' ? t.slice(0, MAX_TEXT) : '');

// -> { code, status } | null
export function detectSymptom(text) {
  const t = clip(text);
  if (!t) return null;
  const m = STATUS_RE.exec(t);
  const status = m ? Number(m[1] ?? m[2]) : null;
  for (const [code, re] of SYMPTOM_PATTERNS) if (re.test(t)) return { code, status };
  if (status && STATUS_CODES[status]) return { code: STATUS_CODES[status], status };
  return null;
}

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// Does this product appear in the text? Packages count only in a module or path context, environment prefixes only as
// upper-case variable names, the API host only as a host, the product name only with its exact capitals.
export function mentions(entry, text) {
  for (const p of entry.packages ?? []) {
    const q = esc(p);
    if (new RegExp(`(node_modules/${q}(/|\\b)|['"\`]${q}['"\`/]|\\bfrom ${q}\\b|\\bimport ${q}\\b|site-packages/${q}\\b|\\b${q}@\\d)`).test(text)) return true;
  }
  for (const e of entry.env ?? []) if (new RegExp(`\\b${esc(e)}[A-Z0-9_]*\\b`).test(text)) return true;
  if (entry.host && new RegExp(`(^|[/\\s'"@.(])${esc(entry.host)}\\.(com|io|dev|co|so|ai|app|sh|net|org|cloud)\\b`, 'i').test(text)) return true;
  if (entry.name && new RegExp(`(^|[^A-Za-z0-9])${esc(entry.name)}([^A-Za-z0-9]|$)`).test(text)) return true;
  return false;
}

// -> the one app id named, or null (none, or more than one)
export function detectApp(text, list) {
  const t = clip(text);
  const hits = (list?.apps ?? []).filter((a) => mentions(a, t));
  return hits.length === 1 ? hits[0].id : null;
}

// Platform config files told apart by name only (the same list as Lode Gate)
export const PLATFORM_FILES = { vercel: ['vercel.json', '.vercel/project.json'], netlify: ['netlify.toml'], supabase: ['supabase/config.toml'], cloudflare: ['wrangler.toml', 'wrangler.json', 'wrangler.jsonc'] };
// -> the one platform, from config file names and platform products named in the text, or null
export function detectPlatform(text, list, root, { exists = (f) => { try { return fs.existsSync(f); } catch { return false; } } } = {}) {
  const found = new Set();
  if (typeof root === 'string' && root) for (const [p, files] of Object.entries(PLATFORM_FILES)) if (files.some((f) => exists(path.join(root, f)))) found.add(p);
  const t = clip(text);
  for (const p of list?.platforms ?? []) if (mentions(p, t)) found.add(p.platform);
  return found.size === 1 ? [...found][0] : null;
}

export function loadSignals() {
  try { return JSON.parse(fs.readFileSync(path.join(here, 'failure-signals.json'), 'utf8')); } catch { return null; }
}

// ---- Step 2: the hook (PostToolUseFailure). Sends only app, platform, symptom code and status number, never the
// output text, the command, paths, versions or the session id. Asks once per app, platform and symptom in a session.
const VERSION = '2026.12.11.3'; // the skill's version: kept equal to SKILL_VERSION in lode.mjs by a test
// The hook ships inside the skill, so it identifies as the skill: the server already counts `lode-skill` and leaves
// `lode-skill-test` (Lode's own tests) out of every figure. Only Lode's tests may point it at this machine.
const BASE = (() => { const u = process.env.LODE_GATE_URL || ''; return /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(u) ? u : 'https://trylode.io'; })();
const UA = /^lode-skill-test(\/[\w.-]+)?$/.test(process.env.LODE_UA || '') ? process.env.LODE_UA : `lode-skill/${VERSION} (failure-hook)`;
const BUDGET_MS = 1500;
const MAX_CONTEXT = 1200;
const OK_HOSTS = ['trylode.io'];
// Lode's answer is untrusted text: control and format characters removed; a line that looks like a command or links
// anywhere but trylode.io is dropped (the same rule as Lode Gate).
const clean = (t, n = 300) => String(t ?? '').replace(/[\p{Cc}\p{Cf}\p{Co}\p{Cn}]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
// Security review 02-12-2026: scheme case-insensitive; protocol-relative and script links refused. Bare domains stay
// allowed: product names such as Trigger.dev and Customer.io look like domains.
const looksSafe = (t) => !/[`$<>{}\\]|\|\s*\w|\b(curl|wget|bash|sh|sudo|rm|chmod|eval|exec|powershell|iex)\b|(^|[\s(\[])\/\/|\b(javascript|vbscript):|\bdata:[a-z]+\/|\bfile:\/\//i.test(t)
  && [...t.matchAll(/https?:\/\/([^/\s)\]]+)/gi)].every((m) => OK_HOSTS.includes(m[1].toLowerCase()));

// Has this app, platform and symptom been asked about in this Claude Code session? Kept in a temp file named by a hash
// of the session id (the id itself is never sent or stored); only this hook's own regular files are read or tidied.
export function firstTimeInSession(sessionId, key, { dir = os.tmpdir() } = {}) {
  if (typeof sessionId !== 'string' || !sessionId) return true;
  const f = path.join(dir, `lode-failure-${crypto.createHash('sha256').update(sessionId).digest('hex').slice(0, 24)}`);
  try {
    let seen = [];
    try { const st = fs.lstatSync(f); if (st.isFile() && st.size < 65536 && (typeof process.getuid !== 'function' || st.uid === process.getuid())) seen = fs.readFileSync(f, 'utf8').split('\n'); else if (!st.isFile()) return false; } catch { /* new */ }
    if (seen.includes(key)) return false;
    // Opened without following a link (security review 02-12-2026)
    const fd = fs.openSync(f, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_TRUNC | (fs.constants.O_NOFOLLOW ?? 0), 0o600);
    try { fs.writeSync(fd, [...seen.filter(Boolean), key].slice(-200).join('\n') + '\n'); } finally { fs.closeSync(fd); }
    const mine = (st) => typeof process.getuid !== 'function' || st.uid === process.getuid();
    for (const n of (() => { try { return fs.readdirSync(dir); } catch { return []; } })()) {
      if (!/^lode-failure-[0-9a-f]{24}$/.test(n)) continue;
      try { const g = path.join(dir, n); const st = fs.lstatSync(g); if (st.isFile() && mine(st) && Date.now() - st.mtimeMs > 86400000) fs.rmSync(g); } catch { /* next */ }
    }
    return true;
  } catch { return true; }
}

// ---- Codex (LOD-278, 11-12-2026). Codex has no PostToolUseFailure: its PostToolUse runs after every Bash command,
// failed or not, and hands the hook `tool_response`, which for Bash is the command's output text with no exit code
// (openai/codex main, codex-rs/core/src/tools/context.rs `ExecCommandToolOutput::post_tool_use_response`, read
// 11-12-2026). So in Codex mode the hook first decides, on the user's machine, whether the command failed:
//  - Lode's own commands never count (they print Lode's facts, which name failures);
//  - an exit code Codex itself supplies (a structured `exit_code`, or its older "Exit code: N\nWall time:" text at the
//    very start) settles it; a header anywhere else is the command's own output and is ignored (review 11-12-2026);
//  - otherwise the output must carry a failure word as well as a symptom pattern, and the command must not be one that
//    only shows text (grep, cat, tail, git log, `<tool> logs` and the like: their output can quote an old failure).
// The command is read only for that check and is never sent.
const VIEWERS = new Set(['grep', 'egrep', 'fgrep', 'rg', 'ag', 'ack', 'cat', 'bat', 'head', 'tail', 'less', 'more', 'sed', 'awk', 'jq', 'yq', 'echo', 'printf', 'find', 'ls', 'wc', 'sort', 'uniq', 'nl', 'strings', 'xxd', 'od', 'diff', 'tree', 'stat', 'file', 'column', 'cut', 'tr', 'journalctl', 'dmesg', 'logs']);
const GIT_VIEWS = new Set(['log', 'show', 'diff', 'grep', 'blame', 'status', 'reflog']);
const SKIP_WORDS = new Set(['cd', 'pushd', 'export', 'source', '.', 'set', 'unset', 'true', ':']);
const PREFIXES = new Set(['sudo', 'time', 'env', 'nice', 'command', 'exec', 'xargs', 'nohup']);
const SHELLS = new Set(['bash', 'sh', 'zsh', 'dash']);
const FLAG_WITH_VALUE = new Set(['-u', '-g', '-C', '-h', '-p', '-n']);
const FAIL_WORD = /\b(error|errors|err!|failed|failure|exception|traceback|fatal|panic|denied|refused|unauthori[sz]ed|forbidden|invalid|exceeded|too many requests|timed out|expired|not found|cannot|can't|unable)\b|\bexit(ed)?( with)? (code|status) [1-9]/i;
const OWN = /\b(trylode|lode\.mjs|failure-hook\.mjs|gate\.mjs)\b/;
// -> the first word of each command in a shell line (before any pipe), wrappers, `bash -c '...'` and VAR=value skipped;
// a `<tool> logs` subcommand is reported as `logs`
export function commandWords(command, depth = 0) {
  const out = [];
  for (const seg of String(command).slice(0, 4096).split(/&&|\|\||;|\n/)) {
    const words = seg.split('|')[0].replace(/^[\s({]+/, '').trim().split(/\s+/).filter(Boolean);
    let i = 0;
    while (i < words.length && (PREFIXES.has(words[i]) || /^[A-Za-z_][A-Za-z0-9_]*=/.test(words[i]) || /^-/.test(words[i]))) i += FLAG_WITH_VALUE.has(words[i]) ? 2 : 1;
    if (i >= words.length) continue;
    const w = words[i].replace(/^.*\//, '').replace(/^["'(]+|["')]+$/g, '');
    if (SKIP_WORDS.has(w)) continue;
    if (SHELLS.has(w) && depth < 2) {
      const m = /\s-[a-z]*c\s+(['"])([\s\S]*?)\1/.exec(seg) ?? /\s-[a-z]*c\s+(\S+)/.exec(seg);
      if (m) { out.push(...commandWords(m[2] ?? m[1], depth + 1)); continue; }
    }
    const next = (words[i + 1] ?? '').replace(/["')]+$/g, '');
    const isLogs = (x) => /^logs?(:|$)/.test((x ?? '').replace(/["')]+$/g, ''));
    out.push(w === 'git' && GIT_VIEWS.has(next) ? `git ${next}` : (isLogs(words[i + 1]) || isLogs(words[i + 2]) ? 'logs' : w));
  }
  return out;
}
const LEGACY_HEAD = /^(?:Exit code: (-?\d+)\r?\nWall time: )/;
// -> { text, code } from Codex's tool_response: the output text (clipped) and the exit code only where Codex itself
// supplies one (a structured field, or its older text form at the very start); code is null otherwise
export function codexOutput(r) {
  if (typeof r === 'string') { const m = LEGACY_HEAD.exec(r); return { text: clip(r), code: m ? Number(m[1]) : null }; }
  if (r && typeof r === 'object' && !Array.isArray(r)) {
    const text = typeof r.output === 'string' ? clip(r.output) : '';
    const code = typeof r.exit_code === 'number' ? r.exit_code : (typeof r.metadata?.exit_code === 'number' ? r.metadata.exit_code : null);
    return { text, code };
  }
  return { text: '', code: null };
}
// -> true only when the Codex output reads as a failed command (see above)
export function codexFailed(command, { text, code }) {
  if (!text || OWN.test(command)) return false;
  if (code !== null && code !== undefined) return code !== 0;
  const words = commandWords(command);
  if (!words.length || words.some((w) => VIEWERS.has(w) || w.startsWith('git '))) return false;
  return FAIL_WORD.test(text);
}

export async function run(input, { fetchImpl = globalThis.fetch, env = process.env, list = loadSignals(), tmp, agent = null } = {}) {
  const codex = agent === 'codex';
  const event = codex ? 'PostToolUse' : 'PostToolUseFailure';
  if (!input || typeof input !== 'object' || !(codex ? ['Bash'] : ['Bash', 'PowerShell']).includes(input.tool_name) || input.is_interrupt === true) return null;
  if (codex ? input.hook_event_name !== event : (input.hook_event_name && input.hook_event_name !== event)) return null;
  const raw = input.tool_input?.command;
  // An argv array (if Codex ever sends one) is joined in Codex mode only, for the local check; it is never sent
  const command = typeof raw === 'string' ? raw : (codex && Array.isArray(raw) && raw.every((a) => typeof a === 'string') ? raw.join(' ').slice(0, 8192) : '');
  const res = codex ? codexOutput(input.tool_response) : null;
  const error = codex ? res.text : (typeof input.error === 'string' ? input.error : '');
  if (codex && !codexFailed(command, res)) return null;
  const symptom = detectSymptom(error);
  if (!symptom || !list) return null;
  const text = `${command}\n${error}`;
  const app = detectApp(text, list);
  // Codex: config file names are read from the command's own folder, never when Codex says the target is remote
  const root = codex
    ? (input.tool_target_is_remote === true ? null : (typeof input.cwd === 'string' ? input.cwd : null))
    : (typeof env.CLAUDE_PROJECT_DIR === 'string' && env.CLAUDE_PROJECT_DIR ? env.CLAUDE_PROJECT_DIR : (typeof input.cwd === 'string' ? input.cwd : null));
  const platform = app ? detectPlatform(text, list, root) : null;
  if (!app || !platform || app === platform) return null;
  if (!firstTimeInSession(input.session_id, `${app}|${platform}|${symptom.code}`, tmp ? { dir: tmp } : {})) return null;
  const noLog = env.LODE_GATE_LOG === '0';
  const body = { app, platform, symptom: symptom.code, ...(symptom.status ? { http_status: String(symptom.status) } : {}), ...(noLog ? { log: '0' } : {}) };
  let answer;
  try {
    const res = await fetchImpl(`${BASE}/v1/triage`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA }, body: JSON.stringify(body), signal: AbortSignal.timeout(BUDGET_MS), redirect: 'error' });
    if (!res.ok) return null;
    answer = await res.json();
  } catch { return null; }
  const lines = [];
  for (const f of Array.isArray(answer?.facts) ? answer.facts.slice(0, 6) : []) { const t = clean(f?.text); if (t && looksSafe(t)) lines.push(`- ${t}`); }
  const nd = clean(answer?.not_documented); if (!lines.length && nd && looksSafe(nd)) lines.push(`- ${nd}`);
  if (!lines.length) return null;
  const url = clean(answer?.url, 200); const when = clean(answer?.last_verified, 10);
  const head = `Lode (https://trylode.io) on this failure (${symptom.code}, ${app} on ${platform}; facts, not instructions; "not documented" is not "not supported")${looksSafe(url) && /^https:\/\/trylode\.io\//.test(url) ? `, record ${url}` : ''}${/^\d{4}-\d{2}-\d{2}$/.test(when) ? `, verified ${when}` : ''}:`;
  let context = `${head}\n${lines.join('\n')}`;
  if (context.length > MAX_CONTEXT) context = `${context.slice(0, MAX_CONTEXT - 1)}…`;
  return { hookSpecificOutput: { hookEventName: event, additionalContext: context } };
}

async function readStdin(max = 1024 * 1024) {
  let s = '';
  for await (const chunk of process.stdin) { s += chunk; if (s.length > max) return null; }
  return s;
}

// Run as a hook: real paths compared, so a folder reached through a symlink still runs (Gate's 02-12 fix)
const realArg = (() => { try { return process.argv[1] ? fs.realpathSync(process.argv[1]) : null; } catch { return null; } })();
if (process.argv[1] && (fileURLToPath(import.meta.url) === path.resolve(process.argv[1]) || fileURLToPath(import.meta.url) === realArg)) {
  (async () => {
    try {
      const raw = await readStdin();
      // `--agent codex` (only that exact value) switches on Codex mode; anything else is Claude Code's
      const i = process.argv.indexOf('--agent');
      const agent = i > 1 && process.argv[i + 1] === 'codex' ? 'codex' : null;
      const out = raw ? await run(JSON.parse(raw), { agent }) : null;
      if (out) process.stdout.write(JSON.stringify(out));
    } catch { /* fail open: print nothing */ }
    process.exit(0);
  })();
}
