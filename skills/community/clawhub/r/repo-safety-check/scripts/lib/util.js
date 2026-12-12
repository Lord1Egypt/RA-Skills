'use strict';
// Small helpers: running programs without a shell, and masking anything sensitive before it is shown.

const { spawnSync } = require('node:child_process');
const crypto = require('node:crypto');

/**
 * The only variables a child program (git, gh, gitleaks) ever sees from this process's environment. Everything
 * else (cloud keys, tokens for other services, proxy and loader settings) is left out. Callers add their own
 * fixed overrides, and gh alone also gets its sign-in variables (see github.js).
 */
const BASE_ENV_KEYS = ['PATH', 'HOME', 'LANG', 'TMPDIR'];

function baseEnv(extraKeys = [], overrides = {}) {
  const env = {};
  for (const k of [...BASE_ENV_KEYS, ...extraKeys]) {
    if (typeof process.env[k] === 'string') env[k] = process.env[k];
  }
  return Object.assign(env, overrides);
}

/** Run a program with an argument array (never through a shell) and a minimal environment. */
function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, {
    cwd: opts.cwd,
    env: opts.env || baseEnv(),
    input: typeof opts.input === 'string' ? Buffer.from(opts.input, 'utf8') : opts.input,
    encoding: opts.binary ? 'buffer' : 'utf8',
    maxBuffer: opts.maxBuffer || 512 * 1024 * 1024,
    timeout: opts.timeout || 120000,
    killSignal: 'SIGKILL',
    stdio: ['pipe', 'pipe', 'pipe'],
    shell: false,
    windowsHide: true,
  });
  return {
    ok: r.status === 0 && !r.error,
    code: r.status,
    stdout: r.stdout == null ? (opts.binary ? Buffer.alloc(0) : '') : r.stdout,
    stderr: r.stderr == null ? '' : r.stderr.toString(),
    error: r.error || null,
    missing: Boolean(r.error && r.error.code === 'ENOENT'),
    timedOut: Boolean(r.error && r.error.code === 'ETIMEDOUT'),
  };
}

/** Make untrusted text (file names and so on) safe to print: no control or direction characters, bounded. */
function safeText(value, max = 160) {
  let s = String(value == null ? '' : value);
  s = s.replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029\u200e\u200f\u202a-\u202e\u2066-\u2069\ufffd]/g, (c) => {
    if (c === '\n') return '\\n';
    if (c === '\r') return '\\r';
    if (c === '\t') return '\\t';
    return '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0');
  });
  if (s.length > max) s = s.slice(0, max - 1) + '…';
  return s;
}

const EMAIL_RE = /[A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}/g;

function isNoReply(email) {
  return /@(users\.)?noreply\.github\.com$/i.test(email) || /^noreply@github\.com$/i.test(email);
}

/** jo***@example.com */
function maskEmail(email) {
  const at = email.lastIndexOf('@');
  if (at < 1) return '***';
  const local = email.slice(0, at);
  const keep = local.length <= 2 ? 1 : 2;
  return local.slice(0, keep) + '***' + email.slice(at);
}

/** Last line of defence: mask any full email address left in a string that is about to be shown. */
function maskEmailsIn(text) {
  return String(text).replace(EMAIL_RE, (m) => (isNoReply(m) || /^(you|id\+login)@/i.test(m) ? m : maskEmail(m)));
}

/** First few characters of a secret, never more than 4 and never more than a quarter of it. */
function secretHint(secret) {
  const s = String(secret || '');
  const keep = Math.min(4, Math.floor(s.length / 4));
  const head = safeText(s.slice(0, keep)).replace(/[^\x21-\x7e]/g, '');
  return head ? `starts "${head}…"` : 'value hidden';
}

function looksLikePlaceholder(secret) {
  const s = String(secret || '');
  if (/redacted|placeholder|example|sample|dummy|changeme|change[-_]me|replace[-_ ]?(me|this)|your[-_ ]?[a-z-_ ]*(key|token|secret|password)|[-_ ]here\b|insert|todo|fake|not[-_]?a[-_]?real|test[-_]?key/i.test(s)) return true;
  if (/x{4,}|\*{3,}|\.{4,}|<[^>]+>|\$\{[^}]*\}|\{\{[^}]*\}\}|%[A-Z_]+%/i.test(s)) return true;
  if (/^(.)\1+$/.test(s)) return true;
  if (/0{8,}|1234567|abcdefg/i.test(s)) return true;
  return false;
}

function fingerprint(value) {
  return crypto.createHash('sha256').update(String(value)).digest('hex').slice(0, 16);
}

function plural(n, one, many) {
  return `${n} ${n === 1 ? one : many || one + 's'}`;
}

/** Keep the first few entries of a list and say how many were left out. */
function capList(items, max = 6) {
  if (items.length <= max) return items;
  return items.slice(0, max).concat(`…and ${items.length - max} more`);
}

module.exports = {
  BASE_ENV_KEYS, baseEnv, run, safeText, EMAIL_RE, isNoReply, maskEmail, maskEmailsIn, secretHint,
  looksLikePlaceholder, fingerprint, plural, capList,
};
