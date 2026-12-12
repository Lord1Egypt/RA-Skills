'use strict';
// Looks at file names and file contents (as plain data) for things people rarely mean to publish.

const { safeText, EMAIL_RE, isNoReply, maskEmail, secretHint, looksLikePlaceholder, fingerprint, plural, capList } = require('./util');

const MAX_TEXT_BLOB = 1.5 * 1024 * 1024;
const LARGE_FILE = 10 * 1024 * 1024;

// ---------- which files to look at ----------

function baseName(p) {
  const i = p.lastIndexOf('/');
  return i < 0 ? p : p.slice(i + 1);
}

const VENDORED_RE = /(^|\/)(node_modules|vendor|third_party|third-party|bower_components|\.yarn|site-packages)\//i;
const LOCKFILE_RE = /(^|\/)(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|poetry\.lock|uv\.lock|Pipfile\.lock|composer\.lock|Gemfile\.lock|go\.sum)$/i;
const GENERATED_RE = /\.(min\.(js|css)|map|svg|lock)$|(^|\/)(dist|build|out|coverage)\//i;
const TEST_RE = /(^|\/)(tests?|__tests__|specs?|fixtures?|__fixtures__|mocks?|__mocks__|testdata|test-data|examples?|samples?|demo)(\/|$)|[._-](test|spec)\.[a-z0-9]+$|(^|\/)test_[^/]*$/i;
const DOC_RE = /\.(md|mdx|markdown|rst|txt|adoc)$/i;

function isVendored(p) { return VENDORED_RE.test(p) || LOCKFILE_RE.test(p); }
function isGenerated(p) { return GENERATED_RE.test(p); }
function isTestPath(p) { return TEST_RE.test(p); }

function isBinary(buf) {
  const n = Math.min(buf.length, 8000);
  for (let i = 0; i < n; i++) if (buf[i] === 0) return true;
  return false;
}

// ---------- risky file names ----------

function classifyPath(p) {
  if (/(^|\/)node_modules\//.test(p)) return 'node_modules';
  const b = baseName(p);
  if (/^\.env(\..+)?$/i.test(b) || /^[\w-]+\.env$/i.test(b)) {
    return /[.-](example|sample|template|tmpl|tpl|dist|defaults?|schema|test)$/i.test(b) ? null : 'env';
  }
  if (/^id_(rsa|dsa|ecdsa|ed25519)/i.test(b)) return /\.pub$/i.test(b) ? null : 'keystore';
  if (/\.(p12|pfx|jks|keystore|ppk)$/i.test(b)) return 'keystore';
  if (/\.(pem|key)$/i.test(b)) return 'pem';
  if (/^(credentials.*|client_secret.*|service[-_]?account.*)\.json$/i.test(b)) return 'credentials';
  if (/^(\.DS_Store|Thumbs\.db|desktop\.ini)$/i.test(b)) return 'junk';
  if (/\.(sqlite3?|db|sqlite-wal|sqlite-shm)$/i.test(b)) return 'database';
  if (/\.mmdb$/i.test(b)) return 'mmdb';
  if (/^wrangler\.(toml|jsonc?)$/i.test(b)) return 'wrangler';
  return null;
}

const INTERNAL_DOC_RE = [
  /(^|\/)(plans?|brainstorm[\w-]*|scratch[\w-]*|notes|todo-private|handoff[\w-]*)\.(md|txt)$/i,
  /(^|\/)[\w.-]*[-_]plan\.(md|txt)$/i,
  /(^|\/)[^/]*prompt[^/]*\.md$/i,
  /(^|\/)session[-_]state[^/]*$/i,
  /(^|\/)qa[-_]report[^/]*$/i,
  /(^|\/)(notes|drafts)\/[^/]+/i,
];

function isInternalDoc(p) {
  if (isVendored(p)) return false;
  return INTERNAL_DOC_RE.some((re) => re.test(p));
}

// ---------- patterns in file contents ----------

const GENERIC_USERS = new Set(('shared public default user users username user_name yourname your_name yourusername your-username ' +
  'your_username you me name runner runneradmin ubuntu debian node app vscode root admin administrator ec2-user git www www-data ' +
  'example foo bar baz john jane johndoe janedoe jdoe alice bob test tester dev developer home circleci travis vagrant pi deploy ' +
  'docker codespace gitpod linuxbrew builder build jenkins nobody guest someone somebody myuser myname xxx xxxx').split(' '));

// Must start a path: not the tail of a longer path or URL such as /api/traffic/home/latest or example.com/home/page.
const HOME_RE = /(?<![A-Za-z0-9_.\-])(?<!(?<!file:\/)\/)(?:\/Users\/|\/home\/|\b[A-Za-z]:\\{1,2}Users\\{1,2})([A-Za-z0-9][A-Za-z0-9._-]{0,39})(?![A-Za-z0-9._-])/g;
const PHONE_RE = /(?<![\w./:+#=-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\w-]|\.\d)/g;
const STREET_RE = /\b\d{1,5} (?:[NSEW]\.? )?(?:[A-Z][a-z]{2,} ){1,3}(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Place|Pl|Terrace|Way|Circle|Cir|Highway|Hwy)\b/g;
const PRIVATE_IP_RE = /(?<![\w.-])(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\w-]|\.\d)/g;
const MAC_RE = /(?<![0-9A-Fa-f:-])[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])/g;
const HOSTED_RE = /https?:\/\/([a-z0-9][a-z0-9.-]{0,200}\.(?:onrender\.com|herokuapp\.com|vercel\.app|netlify\.app|workers\.dev|ngrok\.io|ngrok\.app|ngrok\.dev|ngrok-free\.app|ngrok-free\.dev|railway\.app|fly\.dev))(?![a-z0-9.-])/gi;
const LOCALHOST_RE = /https?:\/\/(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d{2,5})?/gi;
const WRANGLER_ACCOUNT_RE = /account_id["']?\s*[=:]\s*["']([0-9a-f]{32})["']/i;

const PLACEHOLDER_DOMAINS = /(^|\.)(example\.(com|org|net|edu)|example|test|invalid|localhost|local|domain\.(com|tld)|yourdomain\.com|your-domain\.com|email\.com|company\.com|acme\.com|foo\.com|bar\.com|site\.com|mail\.com|x\.com|sentry\.io|noreply\.github\.com)$/i;
const PLACEHOLDER_LOCALS = /^(git|hg|svn|noreply|no-reply|donotreply|do-not-reply|you|me|user|username|name|e?mail|address|someone|somebody|anyone|nobody|person|partner|friend|example|sample|demo|placeholder|test|testing|tester|foo|bar|baz|alice|bob|carol|john|jane|john\.?doe|jane\.?doe|first\.last|firstname\.lastname|your[._-]?(name|email|address)|my[._-]?(name|email))$/;
const NOT_A_TLD = /\.(png|jpe?g|gif|svg|webp|ico|js|mjs|cjs|ts|tsx|jsx|css|scss|json|md|html?|py|rb|go|rs|sh|ya?ml|toml|lock|txt|map|git|zip|gz|wasm|woff2?)$/i;

// A deliberately small set of well-known key formats, used only when gitleaks is not installed.
const BUILTIN_SECRET_RULES = [
  { id: 'aws-access-key', name: 'AWS access key', re: /\b((?:AKIA|ASIA)[0-9A-Z]{16})\b/g },
  { id: 'github-token', name: 'GitHub token', re: /\b(gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{60,255})\b/g },
  { id: 'slack-token', name: 'Slack token', re: /\b(xox[abeprs]-[A-Za-z0-9-]{10,250})\b/g },
  { id: 'stripe-live-key', name: 'Stripe live key', re: /\b((?:sk|rk)_live_[0-9a-zA-Z]{20,250})\b/g },
  { id: 'google-api-key', name: 'Google API key', re: /\b(AIza[0-9A-Za-z_-]{35})\b/g },
  { id: 'ai-provider-key', name: 'AI provider API key', re: /\b(sk-(?:ant-|proj-|or-v1-)?[A-Za-z0-9_-]{32,250})\b/g },
  { id: 'private-key', name: 'private key', re: /(-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----)/g },
  { id: 'generic-secret', name: 'password or key written in a setting', generic: true,
    re: /(?:api[_-]?key|secret|token|passwd|password|auth)[\w-]{0,20}["']?\s*[:=]\s*["']([A-Za-z0-9+/_=.-]{16,200})["']/gi },
];

function createLineIndex(text) {
  let starts = null;
  return (index) => {
    if (!starts) {
      starts = [0];
      for (let i = text.indexOf('\n'); i !== -1; i = text.indexOf('\n', i + 1)) starts.push(i + 1);
    }
    let lo = 0;
    let hi = starts.length - 1;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (starts[mid] <= index) lo = mid;
      else hi = mid - 1;
    }
    return lo + 1;
  };
}

/** key -> (path -> {line, inHead, date}); a hit in the current files replaces one from history. */
class Hits {
  constructor() { this.map = new Map(); }
  add(key, info, line) {
    let paths = this.map.get(key);
    if (!paths) this.map.set(key, (paths = new Map()));
    const old = paths.get(info.path);
    if (!old || (info.inHead && !old.inHead)) paths.set(info.path, { line, inHead: info.inHead, date: info.date });
  }
  get size() { return this.map.size; }
  where(key, max = 4) { return describePlaces(this.map.get(key), max); }
  allPlaces(max = 6) {
    const merged = new Map();
    for (const paths of this.map.values()) for (const [p, v] of paths) if (!merged.has(p) || v.inHead) merged.set(p, v);
    return describePlaces(merged, max);
  }
}

function place(pathName, v) {
  if (v.inHead) return `${safeText(pathName, 120)}:${v.line}`;
  const since = v.date ? `, committed ${v.date.slice(0, 10)}` : '';
  return `${safeText(pathName, 120)}:${v.line} (no longer in the current files, still in history${since})`;
}

function describePlaces(paths, max) {
  if (!paths) return [];
  const list = [...paths.entries()].sort((a, b) => Number(b[1].inHead) - Number(a[1].inHead) || (a[0] < b[0] ? -1 : 1));
  return capList(list.map(([p, v]) => place(p, v)), max);
}

function octetsOk(ip) { return ip.split('.').every((o) => Number(o) <= 255); }

function createContentScanner({ words = [], builtinSecrets = false, knownSecrets = [] } = {}) {
  const acc = {
    homes: new Hits(), emails: new Map(), testEmails: new Map(), phones: new Hits(), streets: new Hits(), ips: new Hits(), macs: new Hits(),
    words: new Hits(), hosted: new Hits(), localhost: new Hits(), builtin: new Map(),
    privateKeyPaths: new Set(), wranglerAccounts: new Hits(), knownSecretInHead: new Set(),
    scanned: 0, skippedLarge: 0, skippedBinary: 0,
  };
  const wordRes = words.map((w) => {
    const parts = w.trim().split(/\s+/).filter(Boolean).map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    if (!parts.length) return null;
    const body = parts.join('[\\s._-]{0,2}');
    return { word: w.trim(), re: new RegExp(`(?<![A-Za-z0-9])${body}(?![A-Za-z0-9])`, 'gi') };
  }).filter(Boolean);

  function scan(buf, info) {
    if (buf.length > MAX_TEXT_BLOB) { acc.skippedLarge++; return; }
    if (isBinary(buf)) { acc.skippedBinary++; return; }
    const text = buf.toString('utf8');
    const lineOf = createLineIndex(text);
    const p = info.path;
    const category = classifyPath(p);
    acc.scanned++;

    if (category === 'pem' && text.includes('PRIVATE KEY-----')) acc.privateKeyPaths.add(p);
    if (category === 'wrangler') {
      const m = WRANGLER_ACCOUNT_RE.exec(text);
      if (m) acc.wranglerAccounts.add(m[1].slice(0, 4) + '…', info, lineOf(m.index));
    }
    if (info.inHead) {
      for (const known of knownSecrets) {
        if (known.secret.length >= 8 && text.includes(known.secret)) acc.knownSecretInHead.add(known.fp);
      }
    }
    if (builtinSecrets && !VENDORED_RE.test(p)) {
      for (const rule of BUILTIN_SECRET_RULES) {
        rule.re.lastIndex = 0;
        for (const m of text.matchAll(rule.re)) {
          const secret = m[1];
          if (rule.generic && (!/[0-9]/.test(secret) || !/[A-Za-z]/.test(secret))) continue;
          const key = `${rule.id}:${fingerprint(secret)}`;
          let entry = acc.builtin.get(key);
          if (!entry) acc.builtin.set(key, (entry = { rule, hint: rule.id === 'private-key' ? 'a private key block' : secretHint(secret), placeholder: rule.id !== 'private-key' && looksLikePlaceholder(secret), hits: new Hits(), first: info.date, inHead: false }));
          entry.hits.add('x', info, lineOf(m.index));
          if (info.inHead) entry.inHead = true;
          if (info.date && (!entry.first || info.date < entry.first)) entry.first = info.date;
        }
      }
    }
    if (isVendored(p)) return;

    for (const m of text.matchAll(HOME_RE)) {
      const name = m[1];
      if (GENERIC_USERS.has(name.toLowerCase()) || /^(your|my|the)[-_]?/i.test(name) || /^\.+$/.test(name)) continue;
      const kind = m[0].startsWith('/Users/') ? '/Users/' : m[0].startsWith('/home/') ? '/home/' : 'C:\\Users\\';
      acc.homes.add(`${kind}${name.slice(0, 2)}***`, info, lineOf(m.index));
    }
    for (const w of wordRes) {
      w.re.lastIndex = 0;
      for (const m of text.matchAll(w.re)) acc.words.add(w.word, info, lineOf(m.index));
    }
    if (info.inHead) {
      for (const m of text.matchAll(HOSTED_RE)) acc.hosted.add(m[1].toLowerCase(), info, lineOf(m.index));
      if (!isTestPath(p) && !DOC_RE.test(p)) {
        for (const m of text.matchAll(LOCALHOST_RE)) acc.localhost.add(m[0].toLowerCase(), info, lineOf(m.index));
      }
    }
    if (isGenerated(p)) return;

    for (const m of text.matchAll(EMAIL_RE)) {
      const email = m[0];
      const domain = email.slice(email.lastIndexOf('@') + 1).toLowerCase();
      const local = email.slice(0, email.lastIndexOf('@')).toLowerCase();
      if (isNoReply(email) || PLACEHOLDER_DOMAINS.test(domain) || NOT_A_TLD.test(domain)) continue;
      if (PLACEHOLDER_LOCALS.test(local)) continue;
      const before = text[m.index - 1];
      if (before === '/' || before === '@') continue; // part of a URL or a package@version
      const bucket = isTestPath(p) ? acc.testEmails : acc.emails;
      let byDomain = bucket.get(domain);
      if (!byDomain) bucket.set(domain, (byDomain = new Hits()));
      byDomain.add(maskEmail(email.toLowerCase()), info, lineOf(m.index));
    }
    if (isTestPath(p)) return;

    for (const m of text.matchAll(PHONE_RE)) {
      const digits = m[0].replace(/\D/g, '');
      const national = digits.slice(-10);
      if (/^(\d)\1+$/.test(national) || national === '1234567890' || /^\d{3}555/.test(national) || /^(000|123|555)/.test(national)) continue;
      acc.phones.add(`***-***-**${digits.slice(-2)}`, info, lineOf(m.index));
    }
    for (const m of text.matchAll(STREET_RE)) {
      if (/^123 Main /.test(m[0])) continue;
      acc.streets.add(fingerprint(m[0].toLowerCase()), info, lineOf(m.index));
    }
    for (const m of text.matchAll(PRIVATE_IP_RE)) {
      const ip = m[1];
      if (!octetsOk(ip) || /\.(0|255)$/.test(ip) || /^(192\.168\.[01]\.1|10\.0\.0\.[012]|172\.1[78]\.0\.1)$/.test(ip)) continue;
      acc.ips.add(ip.replace(/\.\d+$/, '.x'), info, lineOf(m.index));
    }
    for (const m of text.matchAll(MAC_RE)) {
      const mac = m[0].toLowerCase().replace(/-/g, ':');
      if (/^(00:){5}00$|^(ff:){5}ff$|^00:11:22:33:44:55$|^aa:bb:cc:dd:ee:ff$|^01:23:45:67:89:ab$|^(de:ad:be:ef)/.test(mac)) continue;
      if (new Set(mac.split(':')).size <= 2) continue;
      if (!/[a-f]/.test(mac) && /^\d\d:\d\d:\d\d/.test(mac)) continue; // looks like a time or a version, not hardware
      acc.macs.add(mac.slice(0, 8) + ':xx:xx:xx', info, lineOf(m.index));
    }
  }

  return { acc, scan };
}

// ---------- turning what was seen into findings ----------

function historyFix() {
  return 'Old commits keep a copy: see "Removing something for good".';
}

function historyAdvice(repo) {
  return 'Removing something for good: deleting a file or a line only changes the current files. Every old commit still has it, ' +
    'and anyone may already have copied it. To erase it from history, use git filter-repo (https://github.com/newren/git-filter-repo) ' +
    'and force-push. The quick way to stop new copies while you decide is to take the repository out of public view: ' +
    `gh repo edit ${repo} --visibility private --accept-visibility-change-consequences`;
}

function riskyFileFindings({ history, head, sizes, acc, repo }) {
  const groups = new Map();
  for (const [p, entry] of history.paths) {
    const category = classifyPath(p);
    if (!category) continue;
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push({ path: p, inHead: head.has(p), first: entry.first });
  }
  for (const p of head.keys()) {
    const category = classifyPath(p);
    if (category && !history.paths.has(p)) {
      if (!groups.has(category)) groups.set(category, []);
      groups.get(category).push({ path: p, inHead: true, first: '' });
    }
  }
  const describe = (f) => {
    const when = f.first ? ` (first committed ${f.first.slice(0, 10)})` : '';
    return f.inHead ? `${safeText(f.path, 120)}${when}` : `${safeText(f.path, 120)}: deleted, but still in history${when}`;
  };
  const list = (files, max = 6) => capList(files.sort((a, b) => Number(b.inHead) - Number(a.inHead)).map(describe), max);
  const findings = [];
  const rm = (hint) => `git rm --cached -- <file> && echo '${hint}' >> .gitignore && git commit -m "Stop tracking ${hint}"`;

  const env = groups.get('env');
  if (env) findings.push({
    check: 'risky-files', severity: 'high',
    title: `${plural(env.length, 'environment file')} (.env) ${env.length === 1 ? 'was' : 'were'} committed; these usually hold passwords and API keys.`,
    where: list(env),
    fix: `Treat every key in it as leaked and rotate each one at its provider first. Then stop tracking the file: ${rm('.env')}. ${historyFix(repo)}`,
  });

  const keystores = (groups.get('keystore') || []).concat((groups.get('pem') || []).filter((f) => acc.privateKeyPaths.has(f.path)));
  if (keystores.length) findings.push({
    check: 'risky-files', severity: 'high',
    title: `${plural(keystores.length, 'private key or key-store file')} ${keystores.length === 1 ? 'was' : 'were'} committed; anyone can copy ${keystores.length === 1 ? 'it' : 'them'}.`,
    where: list(keystores),
    fix: `Replace the key everywhere it is used (new SSH key, new certificate, new signing key) and retire the old one. This stays in history: replacing the key is the fix, deleting the file is not. ${historyFix(repo)}`,
  });
  const certs = (groups.get('pem') || []).filter((f) => !acc.privateKeyPaths.has(f.path));
  if (certs.length) findings.push({
    check: 'risky-files', severity: 'look',
    title: `${plural(certs.length, 'certificate or key file')} (.pem / .key) ${certs.length === 1 ? 'is' : 'are'} in the repository; no private key was seen inside, but check.`,
    where: list(certs),
    fix: `Open each file. A public certificate is fine to publish. If it holds a private key, replace that key and remove the file: ${rm('*.pem')}`,
  });

  const creds = groups.get('credentials');
  if (creds) findings.push({
    check: 'risky-files', severity: 'high',
    title: `${plural(creds.length, 'credentials file')} ${creds.length === 1 ? 'was' : 'were'} committed; files with these names normally contain a login for a cloud service.`,
    where: list(creds),
    fix: `Revoke the credential at the provider (for Google: delete the service-account key or reset the client secret) and create a new one. Then: ${rm('credentials*.json')}. ${historyFix(repo)}`,
  });

  const dbs = groups.get('database');
  if (dbs) findings.push({
    check: 'risky-files', severity: 'look',
    title: `${plural(dbs.length, 'database file')} ${dbs.length === 1 ? 'was' : 'were'} committed; a database can contain real users, messages or sessions.`,
    where: list(dbs),
    fix: `Check what is in it. If it is real data: ${rm('*.sqlite')}. ${historyFix(repo)}`,
  });

  const mmdb = groups.get('mmdb');
  if (mmdb) findings.push({
    check: 'risky-files', severity: 'look',
    title: `${plural(mmdb.length, 'GeoIP database')} (.mmdb) ${mmdb.length === 1 ? 'was' : 'were'} committed; these are usually licensed and may not be redistributed.`,
    where: list(mmdb),
    fix: `Download it at install time instead of committing it: ${rm('*.mmdb')}`,
  });

  if (acc.wranglerAccounts.size) findings.push({
    check: 'risky-files', severity: 'tidy',
    title: 'A Cloudflare Wrangler config includes your account id; it is not a password, but it ties the repository to your Cloudflare account.',
    where: acc.wranglerAccounts.allPlaces(),
    fix: 'Remove the account_id line and set CLOUDFLARE_ACCOUNT_ID in your shell or CI instead.',
  });

  const big = [];
  for (const [oid, info] of sizes) {
    if (info.type !== 'blob' || info.size <= LARGE_FILE) continue;
    const known = history.blobs.get(oid);
    const p = known ? known.path : '(a file added in a merge)';
    big.push({ path: p, inHead: known ? head.get(p) === oid : false, first: known ? known.date : '', size: info.size });
  }
  if (big.length) findings.push({
    check: 'risky-files', severity: 'look',
    title: `${plural(big.length, 'file')} larger than 10 MB ${big.length === 1 ? 'is' : 'are'} in the history; large files are often backups, exports or recordings that were not meant to be shared.`,
    where: capList(big.sort((a, b) => b.size - a.size).map((f) => `${describe(f)}, ${(f.size / 1048576).toFixed(1)} MB`), 6),
    fix: `Check what each file is. To drop one from the current files: git rm -- <file>. ${historyFix(repo)}`,
  });

  const nm = groups.get('node_modules');
  if (nm) {
    const inHead = nm.filter((f) => f.inHead).length;
    findings.push({
      check: 'risky-files', severity: 'tidy',
      title: `A node_modules folder was committed (${plural(nm.length, 'file')}); it bloats the repository and can carry other people's code and paths from your machine.`,
      where: [inHead ? `${inHead} of them are in the current files` : 'deleted from the current files, still in history'],
      fix: `git rm -r --cached -- node_modules && echo 'node_modules/' >> .gitignore && git commit -m "Stop tracking node_modules"`,
    });
  }
  const junk = groups.get('junk');
  if (junk) findings.push({
    check: 'risky-files', severity: 'tidy',
    title: `${plural(junk.length, 'system file')} (.DS_Store and similar) ${junk.length === 1 ? 'was' : 'were'} committed; they list the names of files in your folders, including ones you did not publish.`,
    where: list(junk, 4),
    fix: `git rm --cached -- <file> && echo '.DS_Store' >> .gitignore && git commit -m "Remove system files"`,
  });
  return findings;
}

function internalDocFindings({ history, head, repo }) {
  const current = [];
  const old = [];
  const seen = new Set();
  for (const p of [...head.keys(), ...history.paths.keys()]) {
    if (seen.has(p) || !isInternalDoc(p)) continue;
    seen.add(p);
    (head.has(p) ? current : old).push(p);
  }
  const findings = [];
  if (current.length) findings.push({
    check: 'internal-docs', severity: 'look',
    title: `Planning or internal notes are public (${plural(current.length, 'file')}); plans, prompts and session notes often mention things you would not put in a README.`,
    where: capList(current.sort().map((p) => safeText(p, 120)), 8),
    fix: `Read them as a stranger would. To unpublish one: git rm -- <file> && git commit -m "Remove internal notes". ${historyFix(repo)}`,
  });
  if (old.length) findings.push({
    check: 'internal-docs', severity: 'tidy',
    title: `Planning or internal notes were deleted but are still readable in the history (${plural(old.length, 'file')}).`,
    where: capList(old.sort().map((p) => safeText(p, 120)), 6),
    fix: historyFix(repo),
  });
  return findings;
}

function personalFindings({ acc, repo }) {
  const findings = [];
  const editFix = `Edit the files to remove or generalise it, then commit. ${historyFix(repo)}`;
  if (acc.homes.size) {
    const where = [];
    for (const key of acc.homes.map.keys()) where.push(`${key} in ${acc.homes.where(key, 3).join('; ')}`);
    findings.push({
      check: 'personal', severity: 'look',
      title: `Paths from a personal computer appear in the files (${plural(acc.homes.size, 'user name')}); they reveal a login name and how your machine is laid out.`,
      where: capList(where, 5),
      fix: `Replace them with relative paths, ~ or an environment variable. ${editFix}`,
    });
  }
  if (acc.words.size) {
    const where = [];
    for (const key of acc.words.map.keys()) where.push(`"${safeText(key.replace(/(\S)\S*/g, '$1***'), 40)}" in ${acc.words.where(key, 4).join('; ')}`);
    findings.push({
      check: 'personal', severity: 'look',
      title: `A name or word you asked to look for appears in the files (${plural(acc.words.size, 'term')}).`,
      where: capList(where, 6),
      fix: editFix,
    });
  }
  const emailLines = (map) => {
    const where = [];
    let total = 0;
    for (const [domain, hits] of [...map.entries()].sort()) {
      total += hits.size;
      where.push(`${domain}: ${capList([...hits.map.keys()], 4).join(', ')} in ${hits.allPlaces(3).join('; ')}`);
    }
    return { where: capList(where, 8), total };
  };
  if (acc.emails.size) {
    const { where, total } = emailLines(acc.emails);
    findings.push({
      check: 'personal', severity: 'look',
      title: `${plural(total, 'email address', 'email addresses')} ${total === 1 ? 'is' : 'are'} written in the files; published addresses get harvested for spam and phishing.`,
      where,
      fix: `Keep only addresses you want strangers to use (a contact address in the README is fine). ${editFix}`,
    });
  }
  if (acc.testEmails.size) {
    const { where, total } = emailLines(acc.testEmails);
    findings.push({
      check: 'personal', severity: 'tidy',
      title: `${plural(total, 'email address', 'email addresses')} in test or example files; these are usually made up, but check that none is a real person\'s.`,
      where,
      fix: `If one is real, replace it with a made-up address at example.com. ${editFix}`,
    });
  }
  if (acc.phones.size) findings.push({
    check: 'personal', severity: 'look', confidence: 'low',
    title: `${plural(acc.phones.size, 'string')} that ${acc.phones.size === 1 ? 'looks' : 'look'} like a phone number (low confidence: could be an id or sample data).`,
    where: capList([...acc.phones.map.keys()].map((k) => `${k} in ${acc.phones.where(k, 2).join('; ')}`), 5),
    fix: editFix,
  });
  if (acc.streets.size) findings.push({
    check: 'personal', severity: 'look', confidence: 'low',
    title: `${plural(acc.streets.size, 'string')} that ${acc.streets.size === 1 ? 'looks' : 'look'} like a street address (low confidence: could be sample data).`,
    where: acc.streets.allPlaces(5),
    fix: editFix,
  });
  if (acc.ips.size) findings.push({
    check: 'personal', severity: 'tidy',
    title: `${plural(acc.ips.size, 'private network address', 'private network addresses')} (home or office LAN) ${acc.ips.size === 1 ? 'appears' : 'appear'} in non-test files; they describe your network to strangers.`,
    where: capList([...acc.ips.map.keys()].map((k) => `${k} in ${acc.ips.where(k, 2).join('; ')}`), 5),
    fix: `Use a setting or a placeholder such as 192.0.2.10 instead. ${editFix}`,
  });
  if (acc.macs.size) findings.push({
    check: 'personal', severity: 'tidy',
    title: `${plural(acc.macs.size, 'hardware (MAC) address', 'hardware (MAC) addresses')} ${acc.macs.size === 1 ? 'appears' : 'appear'} in non-test files; a MAC address identifies one specific device.`,
    where: capList([...acc.macs.map.keys()].map((k) => `${k} in ${acc.macs.where(k, 2).join('; ')}`), 5),
    fix: editFix,
  });
  return findings;
}

function builtinSecretFindings({ acc, repo }) {
  const findings = [];
  for (const entry of acc.builtin.values()) {
    findings.push(secretFinding({
      ruleName: entry.rule.name, generic: Boolean(entry.rule.generic), placeholder: entry.placeholder, hint: entry.hint,
      where: entry.hits.where('x', 4), first: entry.first, inHead: entry.inHead, repo, engine: 'built-in patterns',
    }));
  }
  return findings;
}

function rotateAdvice(ruleName) {
  const n = ruleName.toLowerCase();
  if (n.includes('aws')) return 'In the AWS console: IAM > Users > Security credentials, make the key inactive, create a new one, then delete the old one.';
  if (n.includes('github')) return 'On GitHub: Settings > Developer settings > Personal access tokens, delete the token and create a new one.';
  if (n.includes('slack')) return 'In your Slack app settings, revoke the token and reinstall the app to get a new one.';
  if (n.includes('stripe')) return 'In the Stripe dashboard: Developers > API keys, roll the key.';
  if (n.includes('google') || n.includes('gcp')) return 'In Google Cloud console: APIs & Services > Credentials, delete the key and create a new one.';
  if (n.includes('private key')) return 'Generate a new key pair, install the new public key wherever the old one was trusted, and remove the old one there.';
  return 'Sign in to the service this key belongs to, revoke (delete) the key and create a new one.';
}

function secretFinding({ ruleName, generic, placeholder, hint, where, first, inHead, repo, engine, count }) {
  const since = first ? ` First committed ${first.slice(0, 10)}.` : '';
  const state = inHead === true ? ' It is in the current files.' : inHead === false ? ' It is no longer in the current files, but every old commit still has it.' : '';
  if (placeholder) {
    return {
      check: 'secrets', severity: 'tidy',
      title: `Something shaped like a secret (${ruleName}) was found, but it is probably a placeholder, not a real key.${since}`,
      where: where.concat(`${hint}; found by ${engine}`),
      fix: 'Look at it once. If it is a made-up example, nothing to do. If it is real, rotate it at the provider.',
    };
  }
  return {
    check: 'secrets', severity: generic ? 'look' : 'high',
    title: generic
      ? `A possible secret (${ruleName}) is in the history; this is a pattern match and may be harmless, but check.${since}${state}`
      : `A secret (${ruleName}) is published in this repository; anyone can copy and use it.${since}${state}`,
    where: where.concat(`${hint}${count > 1 ? `; seen in ${count} commits` : ''}; found by ${engine}`),
    fix: `Rotate it at the provider first: ${rotateAdvice(ruleName)} This stays in history: rotating the key is the fix, deleting the file is not. ${historyFix(repo)}`,
  };
}

module.exports = {
  MAX_TEXT_BLOB, classifyPath, isInternalDoc, isVendored, isTestPath, isBinary, createContentScanner,
  riskyFileFindings, internalDocFindings, personalFindings, builtinSecretFindings, secretFinding, historyFix, historyAdvice, Hits,
  BUILTIN_SECRET_RULES,
};
