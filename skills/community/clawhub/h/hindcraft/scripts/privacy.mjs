// What never reaches the disk: secret-looking strings, protected files, and turns the user kept private.
import path from 'node:path';
import os from 'node:os';
import { config, readText } from './util.mjs';

const GONE = '[removed]';

// Each rule replaces the secret and keeps enough around it to stay readable.
const RULES = [
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)/g, GONE],
  [/\beyJ[\w-]{8,}\.[\w-]{8,}(?:\.[\w-]*)?/g, GONE],                                   // JWT
  [/\b(?:sk|pk|rk|whsec)[-_](?:[A-Za-z0-9]+[-_])*[A-Za-z0-9_-]{12,}/g, GONE],            // common API key shape
  [/\bgh[a-z]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}|\bglpat-[\w-]{16,}/g, GONE],
  [/\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[A-Z0-9]{12,}/g, GONE],
  [/\bAIza[\w-]{30,}|\bya29\.[\w-]{20,}/g, GONE],
  [/\bxox[a-z]-[\w-]{10,}|\bnpm_[A-Za-z0-9]{30,}|\bhf_[A-Za-z0-9]{20,}|\bSG\.[\w-]{16,}\.[\w-]{16,}/g, GONE],
  [/\b([a-z][a-z0-9+.-]*:\/\/)[^\s/:@'"]*:[^\s@'"]+@/gi, `$1${GONE}@`],                 // user:pass@host
  [/\b(authorization\s*[:=]\s*["']?(?:bearer|basic|token)?\s*)[^\s"',;]+/gi, `$1${GONE}`],
  [/\b(bearer\s+)[\w.~+/=-]{12,}/gi, `$1${GONE}`],
  // password=..., "api_key": "...", MY_SECRET=..., --token ...
  [/((?:\b|_|-)(?:pass(?:word|wd|phrase)?|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key|client[_-]?secret|credentials?|auth[_-]?key|session[_-]?key|cookie)[\w-]*["']?\s*[:=]\s*)(?:"[^"\n]{3,}"|'[^'\n]{3,}'|[^\s"',;)}\]]{3,})/gi, `$1${GONE}`],
  [/(--?(?:password|passwd|token|secret|api-?key|access-?key|auth)[\w-]*\s+)(?!-)\S{3,}/gi, `$1${GONE}`],
  [/(\s(?:-u|--user)[ =]?['"]?[^\s:'"]+:)[^\s'"]+/g, `$1${GONE}`],                                // curl -u name:pass
  [/\b(password|passphrase|passcode)\s+(?=\S*\d)\S{4,}/gi, `$1 ${GONE}`],
  [/\b(password|passphrase|passcode|pin)(\s+(?:is|was|to))\s+(?!(?:a|an|the|in|on|not|now|required|missing|wrong|too|stored|set|sent|hashed|reset|optional|empty|invalid|correct)\b)\S+/gi, `$1$2 ${GONE}`],
  [/\b(?:\d[ -]?){13,19}\b/g, (m) => (luhn(m) ? GONE : m)],                              // payment cards
];

function luhn(text) {
  const digits = text.replace(/\D/g, '');
  if (digits.length < 13 || digits.length > 19) return false;
  let sum = 0;
  [...digits].reverse().forEach((d, i) => {
    let n = +d;
    if (i % 2) { n *= 2; if (n > 9) n -= 9; }
    sum += n;
  });
  return sum % 10 === 0;
}

// Long random-looking runs that no rule above names. Plain hex (commit ids, hashes) up to 40 is left alone.
function looksRandom(word) {
  if (word.length < 24 || /[/\\]/.test(word) || /^[0-9a-f]{1,40}$/i.test(word)) return false;
  if (/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(word)) return false; // uuid
  if (!/\d/.test(word) || !/[a-z]/i.test(word)) return false;
  const counts = {};
  for (const c of word) counts[c] = (counts[c] || 0) + 1;
  const bits = -Object.values(counts).reduce((s, n) => s + (n / word.length) * Math.log2(n / word.length), 0);
  const switches = (word.match(/[a-z][A-Z0-9]|[A-Z][a-z0-9]|[0-9][a-zA-Z]/g) || []).length;
  return bits > 3.6 && switches / word.length > 0.25;
}

export function scrub(text) {
  let out = String(text ?? '').slice(0, 20_000); // callers keep far less, and a huge paste must not stall the session
  for (const [pattern, swap] of RULES) out = out.replace(pattern, swap);
  return out.replace(/[\w+/=.~-]{24,}/g, (word) => (word.split(/[/.]/).some(looksRandom) || looksRandom(word) ? GONE : word));
}

// Prompt markers. "off the record" at the start hides the whole turn; <nomem> hides a part.
export function readPrompt(prompt) {
  const text = String(prompt ?? '');
  if (/^\s*[("'*_]*off the record\b/i.test(text)) return { hush: 'all', text: '' };
  const without = text.replace(/<nomem>[\s\S]*?(?:<\/nomem>|$)/gi, ' ');
  return { hush: without === text ? null : 'part', text: without };
}

const PROTECTED = [
  '.env', '.env.*', '*.env', '*.pem', '*.key', '*.p12', '*.pfx', '*.jks', '*.keystore', '*.kdbx', '*.ovpn',
  'id_rsa*', 'id_dsa*', 'id_ecdsa*', 'id_ed25519*', '.npmrc', '.pypirc', '.netrc', '.pgpass', '.htpasswd',
  'credentials', 'credentials.*', 'secrets', 'secrets.*', 'secret.*', '.aws/', '.ssh/', '.gnupg/', '.kube/',
];
const SAMPLES = /(?:^|\/)\.env\.(?:example|sample|template|dist)$/i;

function toRegex(glob) {
  const anchored = glob.startsWith('/');
  const folder = glob.endsWith('/');
  const body = glob.replace(/^\/|\/$/g, '').split(/(\*\*\/?|\*|\?)/).map((part) => {
    if (part === '**/') return '(?:.*/)?';
    if (part === '**') return '.*';
    if (part === '*') return '[^/]*';
    if (part === '?') return '[^/]';
    return part.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  }).join('');
  // As in .gitignore: a slash inside the pattern ties it to the project folder.
  const start = anchored || /[^/*]\/[^/]/.test(glob) ? '^/?' : '(?:^|/)';
  return new RegExp(`${start}${body}${folder ? '/' : '(?:/|$)'}`, 'i');
}

export function pathGuard(project, settings = config()) {
  const own = (readText(path.join(project.top, '.hindcraftignore')) || '')
    .split('\n').map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
  const custom = [...own, ...settings.ignore.filter((x) => typeof x === 'string' && x)];
  const rules = custom.map(toRegex);
  const builtin = PROTECTED.map(toRegex);

  const blocked = (file) => {
    const rel = path.isAbsolute(file) ? path.relative(project.top, file) : file;
    const tidy = (rel.startsWith('..') ? file : rel).replace(/\\/g, '/');
    if (rules.some((r) => r.test(tidy))) return true;
    return !SAMPLES.test(tidy) && builtin.some((r) => r.test(tidy));
  };
  return {
    whole: custom.some((l) => /^\/?\*{1,2}\/?$/.test(l)), // a lone * switches the project off
    blocked,
    // A command that touches a protected path is dropped along with its output.
    commandBlocked: (command) => String(command).split(/[\s"'`=:;|&<>()]+/).some((w) => w && blocked(w.replace(/^~/, os.homedir()))),
  };
}

export function showPath(file, project) {
  const rel = path.relative(project.top, file);
  if (rel && !rel.startsWith('..') && !path.isAbsolute(rel)) return rel.replace(/\\/g, '/');
  const homeDir = os.homedir();
  return file.startsWith(homeDir + path.sep) ? '~' + file.slice(homeDir.length).replace(/\\/g, '/') : file;
}

// Recorded text goes back into a prompt later, so keep it from posing as markup there.
export const inert = (text) => String(text ?? '').replace(/[\u0000-\u0008\u000b-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2060-\u2069]/g, '')
  .replace(/</g, '‹').replace(/>/g, '›');
