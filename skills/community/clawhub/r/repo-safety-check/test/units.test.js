'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const util = require('../scripts/lib/util');
const content = require('../scripts/lib/content');
const sites = require('../scripts/lib/sites');
const git = require('../scripts/lib/git');
const github = require('../scripts/lib/github');
const http = require('node:http');

const at = (local, domain) => `${local}@${domain}`;
// DNS stand-ins, so the unit tests never touch the network.
const publicDns = async () => [{ address: '185.199.108.153', family: 4 }];
const dnsTo = (...ips) => async () => ips.map((address) => ({ address, family: address.includes(':') ? 6 : 4 }));

test('email masking', () => {
  assert.equal(util.maskEmail(at('joanna', 'example.org')), 'jo***@example.org');
  assert.equal(util.maskEmail(at('jo', 'example.org')), 'j***@example.org');
  assert.equal(util.maskEmailsIn(`write to ${at('joanna.b', 'mail.example.org')} today`), 'write to jo***@mail.example.org today');
  const noreply = at('123+someone', 'users.noreply.github.com');
  assert.equal(util.maskEmailsIn(`use ${noreply}`), `use ${noreply}`);
});

test('secret hints never show more than 4 characters, or more than a quarter of the value', () => {
  assert.equal(util.secretHint('ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'starts "ABCD…"');
  assert.equal(util.secretHint('hunter22'), 'starts "hu…"');
  assert.equal(util.secretHint('abc'), 'value hidden');
});

test('placeholders are recognised', () => {
  for (const s of ['REDACTED', 'xxxxxxxxxxxxxxxx', 'your-key-here', 'sk-example-1234', '<API_KEY>', '${TOKEN}', 'changeme', '0000000000000000']) {
    assert.equal(util.looksLikePlaceholder(s), true, s);
  }
  assert.equal(util.looksLikePlaceholder(['wJ9rT2kLm', 'N8pQx4VbY7cZ'].join('')), false);
});

test('untrusted text is made safe to print', () => {
  assert.equal(util.safeText('a\nb\u001b[31mc\u202e'), 'a\\nb\\u001b[31mc\\u202e');
  assert.equal(util.safeText('x'.repeat(500)).length, 160);
});

test('risky file names', () => {
  const c = content.classifyPath;
  assert.equal(c('.env'), 'env');
  assert.equal(c('app/.env.production'), 'env');
  assert.equal(c('.env.example'), null);
  assert.equal(c('keys/id_rsa'), 'keystore');
  assert.equal(c('keys/id_ed25519.pub'), null);
  assert.equal(c('cert.p12'), 'keystore');
  assert.equal(c('tls/server.pem'), 'pem');
  assert.equal(c('db/app.sqlite'), 'database');
  assert.equal(c('x/data.db'), 'database');
  assert.equal(c('credentials-prod.json'), 'credentials');
  assert.equal(c('GeoLite2-City.mmdb'), 'mmdb');
  assert.equal(c('wrangler.jsonc'), 'wrangler');
  assert.equal(c('a/.DS_Store'), 'junk');
  assert.equal(c('web/node_modules/x/index.js'), 'node_modules');
  assert.equal(c('src/index.js'), null);
});

test('internal-looking documents', () => {
  for (const p of ['plan.md', 'docs/brainstorm.md', 'BUILD-PROMPT.md', 'SESSION-STATE.md', 'QA-REPORT-3.md', 'notes/a.txt', 'drafts/post.md', 'launch-plan.md']) {
    assert.equal(content.isInternalDoc(p), true, p);
  }
  for (const p of ['README.md', 'src/planner.js', 'docs/usage.md', 'node_modules/x/notes/a.md']) {
    assert.equal(content.isInternalDoc(p), false, p);
  }
});

test('content scanner ignores placeholders and generic names', () => {
  const s = content.createContentScanner({});
  const text = [
    'path /Users/yourname/x and /home/runner/work and /Users/Shared/a',
    `mail ${at('someone', 'example.com')} and ${at('git', 'github.com')}:owner/repo.git and icon@2x.png`,
    'ip 192.168.1.1 and 10.0.0.1 and version 10.12.14.16-beta',
    'mac 00:00:00:00:00:00 time 12:30:45:10:20:30',
    'phone 555-123-4567 and 123-456-7890',
    'https://example.vercel.app.evil.test/ is not a vercel address',
  ].join('\n');
  s.scan(Buffer.from(text), { path: 'src/a.txt', inHead: true, date: '' });
  assert.equal(s.acc.homes.size, 0);
  assert.equal(s.acc.emails.size, 0);
  assert.equal(s.acc.ips.size, 0);
  assert.equal(s.acc.macs.size, 0);
  assert.equal(s.acc.phones.size, 0);
  assert.equal(s.acc.hosted.size, 0);
});

test('live-site probe uses HEAD then GET, never anything else, and survives failures', async () => {
  const calls = [];
  const fake = (status) => async ({ method }) => { calls.push(method); return typeof status === 'function' ? status(method) : status; };
  const lookupImpl = publicDns;
  assert.equal(await sites.probe('https://x.fly.dev/', { sendImpl: fake(200), lookupImpl }), 200);
  assert.equal(await sites.probe('https://x.fly.dev/', { sendImpl: fake((m) => (m === 'HEAD' ? 405 : 204)), lookupImpl }), 204);
  assert.equal(await sites.probe('https://x.fly.dev/', { sendImpl: async () => { throw new Error('down'); }, lookupImpl }), 0);
  assert.deepEqual([...new Set(calls)].sort(), ['GET', 'HEAD']);
  assert.match(sites.statusWords(0), /no answer/);
});

test('hosted services: answering ones are worth a look, dead ones are a tidy-up', async () => {
  const s = content.createContentScanner({});
  s.scan(Buffer.from('a https://alive-app.fly.dev/x b https://gone-app.herokuapp.com/y'), { path: 'src/a.js', inHead: true, date: '' });
  const asked = [];
  const sendImpl = async ({ url, method, address }) => { asked.push([method, url, address]); return url.includes('alive') ? 200 : 404; };
  const findings = await sites.serviceFindings({ acc: s.acc, network: true, sendImpl, lookupImpl: publicDns });
  assert.equal(findings.length, 2);
  assert.equal(findings[0].severity, 'look');
  assert.match(findings[0].where[0], /https:\/\/alive-app\.fly\.dev : live \(HTTP 200\)/);
  assert.equal(findings[1].severity, 'tidy');
  for (const [method, url, address] of asked) {
    assert.ok(method === 'HEAD' || method === 'GET');
    assert.match(url, /^https:\/\/(alive-app\.fly\.dev|gone-app\.herokuapp\.com)\/$/, 'only the front page of the host is requested');
    assert.equal(address, '185.199.108.153', 'connects to the checked address');
  }
});

test('private, loopback, link-local, CGNAT and metadata addresses are recognised', () => {
  for (const ip of ['127.0.0.1', '10.1.2.3', '172.16.0.1', '172.31.255.255', '192.168.1.1', '169.254.169.254', '100.64.0.1',
    '100.127.255.255', '0.0.0.0', '224.0.0.1', '::1', '::', 'fc00::1', 'fd12:3456::1', 'fe80::1', '::ffff:127.0.0.1',
    '::ffff:a9fe:a9fe', '64:ff9b::10.0.0.1', 'not-an-ip']) {
    assert.equal(sites.isBlockedAddress(ip), true, ip);
  }
  for (const ip of ['8.8.8.8', '172.32.0.1', '100.128.0.1', '185.199.108.153', '2606:4700::1111', '2001:4860:4860::8888']) {
    assert.equal(sites.isBlockedAddress(ip), false, ip);
  }
});

test('addresses that are, or resolve to, a non-public network are never contacted', async () => {
  const asked = [];
  const sendImpl = async ({ url }) => { asked.push(url); return 200; };
  const refused = [
    ['http://127.0.0.1/', publicDns],
    ['http://169.254.169.254/latest/meta-data/', publicDns],
    ['http://[::1]/', publicDns],
    ['http://localhost/', publicDns],
    ['https://metadata.google.internal/', publicDns],
    ['https://x.fly.dev:8443/', publicDns],
    ['https://user:pw@x.fly.dev/', publicDns],
    ['file:///etc/hosts', publicDns],
    ['https://rebind.fly.dev/', dnsTo('10.0.0.5')],
    ['https://mixed.fly.dev/', dnsTo('185.199.108.153', '192.168.0.2')],
    ['https://cgnat.fly.dev/', dnsTo('100.100.100.100')],
    ['https://ula.fly.dev/', dnsTo('fd00::1')],
  ];
  for (const [url, lookupImpl] of refused) {
    assert.equal(await sites.probe(url, { sendImpl, lookupImpl }), sites.REFUSED, url);
  }
  // a name that does not resolve is "no answer", and nothing is sent
  assert.equal(await sites.probe('https://nxdomain.fly.dev/', { sendImpl, lookupImpl: async () => { throw new Error('ENOTFOUND'); } }), 0);
  assert.deepEqual(asked, []);
  assert.match(sites.statusWords(sites.REFUSED), /not contacted/);
});

test('redirects are never followed, so a public page cannot bounce the probe to a private address', async () => {
  const asked = [];
  const sendImpl = async ({ url, method }) => { asked.push([method, url]); return 302; };
  const status = await sites.probe('https://bouncer.fly.dev/', { sendImpl, lookupImpl: publicDns });
  assert.equal(status, 302);
  assert.deepEqual(asked, [['HEAD', 'https://bouncer.fly.dev/']]);
  assert.match(sites.statusWords(status), /redirect/);
});

test('Pages: the live site and internal pages are probed without following redirects', async () => {
  const asked = [];
  const sendImpl = async ({ url, method, address }) => { asked.push([method, url, address]); return url.endsWith('/staging/index.html') ? 200 : 404; };
  const files = new Map([['index.html', 'a'], ['staging/index.html', 'b']]);
  const findings = await sites.pagesFindings({
    repo: 'o/r', pages: { enabled: true, url: 'https://o.github.io/r/', buildType: 'legacy', path: '/' },
    files, readBlob: () => Buffer.from('<title>home</title>'), network: true, sendImpl, lookupImpl: publicDns,
  });
  assert.match(findings[0].where[0], /https:\/\/o\.github\.io\/r\/ : answers "not found"/);
  assert.match(findings[1].where[0], /staging\/index\.html \(path contains "staging"\): live \(HTTP 200\)/);
  for (const [method, , address] of asked) { assert.ok(method === 'HEAD' || method === 'GET'); assert.equal(address, '185.199.108.153'); }
});

test('home paths: a path that starts with /home or /Users counts, the tail of a route or URL does not', () => {
  const count = (text) => {
    const s = content.createContentScanner({});
    s.scan(Buffer.from(text), { path: 'src/a.txt', inHead: true, date: '' });
    return s.acc.homes.size;
  };
  for (const yes of ['open /Users/quillon/x', '"/home/brannoc/.ssh"', 'file:///home/corvane/a', 'PATH=/Users/delmora/bin', '(/home/fenwyck)']) {
    assert.equal(count(yes), 1, yes);
  }
  for (const no of ['@app.route("/api/traffic/home/latest")', 'https://example.com/home/page', '/var/home/x', 'docs/Users/guide.md', '../home/index']) {
    assert.equal(count(no), 0, no);
  }
});

test('DNS is resolved once and the request goes to that checked address, even if a later answer differs', async () => {
  let lookups = 0;
  const rebinding = async () => { lookups++; return lookups === 1 ? [{ address: '185.199.108.153', family: 4 }] : [{ address: '127.0.0.1', family: 4 }]; };
  const sent = [];
  const sendImpl = async ({ method, address }) => { sent.push([method, address]); return method === 'HEAD' ? 405 : 200; };
  assert.equal(await sites.probe('https://rebind.fly.dev/', { sendImpl, lookupImpl: rebinding }), 200);
  assert.equal(lookups, 1, 'one lookup per probe, shared by HEAD and the GET fallback');
  assert.deepEqual(sent, [['HEAD', '185.199.108.153'], ['GET', '185.199.108.153']]);
});

test('request options pin the connection to the checked address and keep the name for Host and TLS', async () => {
  const o = sites.requestOptions('https://x.fly.dev/a?b=1', 'HEAD', { address: '185.199.108.153', family: 4 });
  assert.equal(o.servername, 'x.fly.dev');
  assert.equal(o.headers.host, 'x.fly.dev');
  assert.equal(o.path, '/a?b=1');
  assert.equal(o.port, 443);
  assert.equal(o.agent, false);
  for (const name of ['x.fly.dev', 'anything.else', 'localhost']) {
    await new Promise((resolve) => o.lookup(name, {}, (err, address, family) => { assert.equal(err, null); assert.equal(address, '185.199.108.153'); assert.equal(family, 4); resolve(); }));
    await new Promise((resolve) => o.lookup(name, { all: true }, (err, list) => { assert.deepEqual(list, [{ address: '185.199.108.153', family: 4 }]); resolve(); }));
  }
});

test('the real sender connects to the pinned address, never to a fresh DNS answer for the name', async () => {
  const seen = [];
  const server = http.createServer((req, res) => { seen.push([req.method, req.headers.host, req.url]); res.writeHead(204); res.end(); });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  try {
    // The name is not resolvable here; the request can only reach the server through the pinned address.
    const url = 'http://pinned-check.invalid/x';
    const opts = sites.requestOptions(url, 'GET', { address: '127.0.0.1', family: 4 });
    const status = await new Promise((resolve, reject) => {
      const req = http.request({ ...opts, port: server.address().port }, (res) => { res.resume(); resolve(res.statusCode); });
      req.on('error', reject);
      req.end();
    });
    assert.equal(status, 204);
    assert.deepEqual(seen, [['GET', 'pinned-check.invalid', '/x']]);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('child programs get a minimal environment: unrelated secrets are not passed on', () => {
  const saved = { ...process.env };
  process.env.AWS_SECRET_ACCESS_KEY = 'x';
  process.env.OPENAI_API_KEY = 'x';
  process.env.HTTPS_PROXY = 'http://proxy.invalid:1';
  process.env.NODE_OPTIONS = '--require /nonexistent';
  process.env.GIT_DIR = '/nonexistent';
  process.env.GH_TOKEN = 'gh-token-for-gh-only';
  try {
    const dump = ['-e', 'process.stdout.write(JSON.stringify(Object.keys(process.env).sort()))'];
    const leaked = ['AWS_SECRET_ACCESS_KEY', 'OPENAI_API_KEY', 'HTTPS_PROXY', 'NODE_OPTIONS'];
    for (const [label, env] of [['git', git.gitEnv()], ['gh', github.ghEnv()], ['default', undefined]]) {
      const r = util.run(process.execPath, dump, env ? { env } : {});
      assert.ok(r.ok, r.stderr);
      const keys = JSON.parse(r.stdout);
      for (const k of leaked) assert.ok(!keys.includes(k), `${label} must not see ${k}`);
      assert.ok(keys.includes('PATH'), `${label} keeps PATH`);
      assert.ok(!keys.includes('GIT_DIR'), `${label} drops inherited GIT_* settings`);
      assert.equal(keys.includes('GH_TOKEN'), label === 'gh', `only gh sees GH_TOKEN (${label})`);
    }
    const g = git.gitEnv();
    assert.equal(g.GIT_TERMINAL_PROMPT, '0');
    assert.equal(g.GIT_CONFIG_NOSYSTEM, '1');
  } finally {
    for (const k of Object.keys(process.env)) if (!(k in saved)) delete process.env[k];
    Object.assign(process.env, saved);
  }
});
