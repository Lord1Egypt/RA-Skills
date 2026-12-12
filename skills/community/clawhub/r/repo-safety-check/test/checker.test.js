'use strict';
// End-to-end tests of the checker against throwaway local repositories. No network is used.
// Run with: node --test test/checker.test.js test/units.test.js

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const h = require('./helpers');

const parent = h.tempDir('rsc-fixtures-');
const leaky = h.makeLeakyRepo(parent);
const clean = h.makeCleanRepo(parent);
const nodeRepo = h.makeNodeRepo(parent);
const site = h.makeSiteRepo(parent);
const withGitleaks = h.hasGitleaks();

test.after(() => h.removeTemps());

function assertNothingLeaked(...outputs) {
  for (const text of outputs) {
    for (const bad of h.forbiddenStrings()) {
      assert.ok(!text.includes(bad), `output must not contain the fixture value starting "${bad.slice(0, 3)}..."`);
    }
    // No complete email address anywhere, except GitHub no-reply examples in fix text.
    const emails = (text.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) || []).filter((e) => !/noreply\.github\.com$/.test(e) && !e.includes('***'));
    assert.deepEqual(emails, [], 'no unmasked email address in output');
    assert.ok(!/[\u0000-\u0008\u000b-\u001f\u007f]/.test(text), 'no raw control characters in output');
  }
}

function assertNoTrapFired(markers) {
  assert.deepEqual(fs.readdirSync(markers), [], 'no hook, filter, submodule or file-name trick may run');
  assert.deepEqual(fs.readdirSync(parent).filter((n) => n.endsWith('-semi')), []);
}

test('leaky repository: text report finds everything, masks everything, changes nothing', async () => {
  const before = h.treeHash(leaky.root);
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes']);
  const out = r.stdout.replace(/\s+/g, ' ');
  assert.equal(r.code, 1, r.stderr);
  assert.match(out, /read-only, nothing was changed/);
  assert.match(out, /1 repository checked: 1 needs attention, 0 look fine\./);

  // 1. secrets
  assert.match(out, /A secret \(AWS access key\) is published/);
  assert.match(out, /starts "AKIA…"/);
  assert.match(out, /no longer in the current files/);
  assert.match(out, /Rotate it at the provider first/);
  assert.match(out, /rotating the key is the fix, deleting the file is not/);
  assert.match(out, withGitleaks ? /found by gitleaks \d/ : /found by built-in patterns/);
  if (!withGitleaks) {
    assert.match(out, /gitleaks is not installed/);
    assert.match(out, /probably a placeholder/);
  }
  // 2. risky files, including ones deleted later
  assert.match(out, /environment file \(\.env\) was committed/);
  assert.match(out, /\.env: deleted, but still in history \(first committed 2025-03-02\)/);
  assert.match(out, /deploy\/id_rsa: deleted, but still in history/);
  assert.match(out, /config\/server\.pem/);
  assert.match(out, /2 private key or key-store files were committed/);
  assert.match(out, /data\/users\.sqlite/);
  assert.match(out, /Wrangler config includes your account id/);
  assert.match(out, /\.DS_Store/);
  // 3. personal details
  assert.match(out, /\/Users\/qu\*\*\* in src\/app\.js:1/);
  assert.match(out, /\/home\/qu\*\*\* in we ird\\nname\.txt:1/);
  assert.match(out, /C:\\Users\\qu\*\*\* in -rf\.txt:1/);
  assert.match(out, /fixture-mail\.net: ma\*\*\*@fixture-mail\.net in src\/app\.js:2/);
  assert.match(out, /\*\*\*-\*\*\*-\*\*09 in config\/net\.txt:3/);
  assert.match(out, /looks like a phone number \(low confidence/);
  assert.match(out, /looks like a street address \(low confidence/);
  assert.match(out, /192\.168\.44\.x in config\/net\.txt:1/);
  assert.match(out, /a4:83:e7:xx:xx:xx in config\/net\.txt:2/);
  // 4. commit identity
  assert.match(out, /1 real email address is stamped on the commits/);
  assert.match(out, /rh\*\*\*@fixture-mail\.net on 1 commit/);
  assert.match(out, /Keep my email addresses private/);
  // 5. hosted services and localhost
  assert.match(out, /https:\/\/helper-fixture\.onrender\.com : not contacted \(--no-site-probes\); used in src\/app\.js:3/);
  assert.match(out, /http:\/\/localhost:8787 in src\/app\.js:4/);
  assert.ok(!out.includes('localhost:3000'), 'localhost in a README is not reported');
  // 8. internal documents
  assert.match(out, /Planning or internal notes are public \(2 files\)/);
  assert.match(out, /PROMPT-build\.md/);
  assert.match(out, /notes\/plan\.md/);
  // sorted by severity, footer present
  assert.ok(out.indexOf(' HIGH ') < out.indexOf(' WORTH A LOOK ') && out.indexOf(' WORTH A LOOK ') < out.indexOf(' TIDY-UP '));
  assert.match(out, /Not checked: - Private repositories/);
  assert.match(out, /gh repo edit OWNER\/REPO --visibility private --accept-visibility-change-consequences/);
  // content of scanned files is data: the planted instruction is never echoed
  assert.ok(!h.PLANTED_INSTRUCTION_RE.test(out + r.stderr));

  assertNothingLeaked(r.stdout, r.stderr);
  assertNoTrapFired(leaky.markers);
  assert.equal(h.treeHash(leaky.root), before, 'the scanned repository must be byte-identical afterwards');
  assert.deepEqual(r.tmpLeft, [], 'temporary folder must be removed');
  assert.deepEqual(r.cwdLeft, [], 'nothing may be written to the current folder');
});

test('leaky repository: --json has the same findings and the same masking', async () => {
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes', '--json', '--quiet']);
  assert.equal(r.code, 1);
  assert.equal(r.stderr, '');
  const report = JSON.parse(r.stdout);
  assert.equal(report.tool, 'repo-safety-check');
  assert.equal(report.readOnly, true);
  assert.equal(report.summary.checked, 1);
  assert.equal(report.summary.needAttention, 1);
  assert.equal(report.secretScanner.engine.startsWith('gitleaks'), withGitleaks);
  const repo = report.repositories[0];
  assert.equal(repo.status, 'needs attention');
  assert.ok(repo.counts.high >= 3);
  const ranks = repo.findings.map((f) => ['High', 'Worth a look', 'Tidy-up'].indexOf(f.severity));
  assert.deepEqual(ranks, [...ranks].sort((a, b) => a - b));
  for (const f of repo.findings) {
    assert.ok(f.what && f.fix && Array.isArray(f.where) && f.where.length, 'each finding says what, where and how to fix');
  }
  assert.ok(repo.findings.some((f) => f.check === 'secrets' && f.severity === 'High'));
  assert.ok(repo.findings.some((f) => f.confidence === 'low'));
  assert.ok(report.notChecked.length >= 6);
  assertNothingLeaked(r.stdout);
  assert.deepEqual(r.tmpLeft, []);
});

test('--name looks for a real name and masks it in the report', async () => {
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes', '--quiet', '--name', h.FAKE.realName]);
  assert.equal(r.code, 1);
  assert.match(r.stdout.replace(/\s+/g, ' '), /A name or word you asked to look for appears in the files/);
  assert.match(r.stdout.replace(/\s+/g, ' '), /"R\*\*\* F\*\*\*" in src\/app\.js:2/);
  assertNothingLeaked(r.stdout, r.stderr);
});

test('words can come from a config file', async () => {
  const cfg = path.join(h.tempDir(), 'config.json');
  fs.writeFileSync(cfg, JSON.stringify({ words: ['evergreen'] }));
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes', '--quiet', '--config', cfg]);
  assert.match(r.stdout.replace(/\s+/g, ' '), /"e\*\*\*" in config\/net\.txt:4/);
  assertNothingLeaked(r.stdout, r.stderr);
});

test('clean repository: exit 0 and "looks fine"', async () => {
  const before = h.treeHash(clean.root);
  const r = await h.runCli(['--local', clean.root, '--no-site-probes']);
  assert.equal(r.code, 0, r.stdout + r.stderr);
  assert.match(r.stdout.replace(/\s+/g, ' '), /1 repository checked: 0 need attention, 1 looks fine\./);
  assert.match(r.stdout.replace(/\s+/g, ' '), /Nothing found\./);
  assert.equal(h.treeHash(clean.root), before);
  assert.deepEqual(r.tmpLeft, []);
});

test('could not run: exit 2 for bad options, a missing path, and gh not signed in', async () => {
  let r = await h.runCli(['--frobnicate']);
  assert.equal(r.code, 2);
  assert.match(r.stderr, /Unknown option/);
  r = await h.runCli(['--local', path.join(parent, 'does-not-exist')]);
  assert.equal(r.code, 2);
  assert.match(r.stderr, /not a git repository/);
  r = await h.runCli(['--repo', '--evil/x']);
  assert.equal(r.code, 2);
  r = await h.runCli(['--repo', 'a/b;touch pwned']);
  assert.equal(r.code, 2);
  const gh = h.makeFakeGh(h.tempDir(), {});
  r = await h.runCli(['--repo', 'fixtureowner/leaky'], { env: { GH_BIN: gh.bin } });
  assert.equal(r.code, 2);
  assert.match(r.stderr, /gh auth login/);
  r = await h.runCli(['--repo', 'fixtureowner/leaky'], { env: { GH_BIN: path.join(parent, 'no-such-gh') } });
  assert.equal(r.code, 2);
  assert.match(r.stderr, /not installed/);
  assert.deepEqual(r.tmpLeft, []);
});

test('temporary files are removed when the run is interrupted', async () => {
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes', '--quiet'], { killWhenStarted: true });
  assert.equal(r.wasKilled, true, 'the run was interrupted while its temporary folder existed');
  assert.deepEqual(r.tmpLeft, [], 'temporary folder must be removed after SIGTERM');
  assert.equal(r.code, 2);
  assert.equal(r.stdout, '', 'no partial report');
});

function ghTable(pagesUrl, overrides = {}) {
  const repo = 'repos/fixtureowner/leaky';
  return {
    user: { body: { login: 'fixtureowner', id: 4242 } },
    [repo]: { body: { full_name: 'fixtureowner/leaky', private: false, fork: false, archived: false, license: null, default_branch: 'main',
      security_and_analysis: { secret_scanning: { status: 'disabled' }, secret_scanning_push_protection: { status: 'disabled' } } } },
    [`${repo}/pages`]: { body: { html_url: pagesUrl, build_type: 'legacy', source: { branch: 'main', path: '/' } } },
    [`${repo}/vulnerability-alerts`]: { status: 404, body: { message: 'Vulnerability alerts are disabled.' } },
    [`${repo}/private-vulnerability-reporting`]: { body: { enabled: false } },
    [`${repo}/secret-scanning/alerts?state=open&per_page=100&hide_secret=true`]: { body: [{ number: 1, secret: h.FAKE.awsSecret }, { number: 2, secret: h.FAKE.awsKeyId }] },
    [`${repo}/dependabot/alerts?state=open&per_page=100`]: { status: 403, body: { message: 'Dependabot alerts are disabled for this repository.' } },
    ...overrides,
  };
}

test('GitHub settings and Pages checks: read-only calls; a Pages address on this machine is never contacted', async () => {
  const seen = [];
  const server = http.createServer((req, res) => {
    seen.push(`${req.method} ${req.url}`);
    if (req.url === '/' || req.url === '/staging/index.html') { res.writeHead(200, { 'content-type': 'text/html' }); res.end('<title>ok</title>'); }
    else { res.writeHead(404); res.end(); }
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  try {
    const pagesUrl = `http://127.0.0.1:${server.address().port}/`;
    const gh = h.makeFakeGh(h.tempDir(), ghTable(pagesUrl));
    const before = h.treeHash(site.root);
    const r = await h.runCli(['--local', site.root, '--repo', 'fixtureowner/leaky', '--quiet'], { env: { GH_BIN: gh.bin } });
    const out = r.stdout.replace(/\s+/g, ' ');
    assert.equal(r.code, 1, r.stderr);
    assert.match(out, /== fixtureowner\/leaky: needs attention/);
    assert.match(out, /Secret scanning is off/);
    assert.match(out, /Push protection is off/);
    assert.match(out, /Dependabot alerts are off/);
    assert.match(out, /Private vulnerability reporting is off/);
    assert.match(out, /There is no licence file/);
    assert.match(out, /GitHub itself has 2 open secret-scanning alerts/);
    assert.match(out, /publishes a website with GitHub Pages/);
    assert.match(out, new RegExp(`${pagesUrl.replace(/[/.]/g, '\\$&')} : not contacted: the address is not a public internet address`));
    assert.match(out, /2 pages on the live site look internal/);
    assert.match(out, /staging\/index\.html \(path contains "staging"\): not contacted/);
    assert.match(out, /console\.html \(page title contains "admin"\): not contacted/);
    assert.match(out, /gh api --method PUT repos\/fixtureowner\/leaky\/vulnerability-alerts/);
    // every gh call was an explicit GET of an expected path
    const calls = gh.calls();
    assert.ok(calls.length >= 7);
    for (const args of calls) {
      assert.deepEqual(args.slice(0, 3), ['api', '--method', 'GET']);
      assert.ok(!args.some((a) => /^(-X|--input|-f|-F|--field|--raw-field)$/.test(a)));
    }
    assert.deepEqual(seen, [], 'a loopback address must never be contacted');
    assertNothingLeaked(r.stdout, r.stderr);
    assert.equal(h.treeHash(site.root), before);
    assert.deepEqual(r.tmpLeft, []);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('a private repository is refused and nothing about it is read', async () => {
  const table = ghTable('http://127.0.0.1:9/', { 'repos/fixtureowner/leaky': { body: { full_name: 'fixtureowner/leaky', private: true } } });
  const gh = h.makeFakeGh(h.tempDir(), table);
  const r = await h.runCli(['--local', leaky.root, '--repo', 'fixtureowner/leaky'], { env: { GH_BIN: gh.bin } });
  assert.equal(r.code, 2);
  assert.match(r.stderr, /this repository is private/);
  assert.equal(r.stdout, '');
  assert.equal(gh.calls().length, 2, 'only "who am I" and the repository lookup');
});

test('default listing: public non-fork non-archived repositories only', async () => {
  const mirror = path.join(parent);
  fs.mkdirSync(path.join(parent, 'fixtureowner'), { recursive: true });
  for (const name of ['leaky', 'clean']) {
    const link = path.join(parent, 'fixtureowner', name);
    if (!fs.existsSync(link)) fs.symlinkSync(path.join(parent, name), link, 'dir');
  }
  const row = (name, extra = {}) => ({ full_name: `fixtureowner/${name}`, private: false, fork: false, archived: false, ...extra });
  const meta = (name) => ({ body: { ...row(name), license: { key: 'mit' }, security_and_analysis: { secret_scanning: { status: 'enabled' }, secret_scanning_push_protection: { status: 'enabled' } } } });
  const table = {
    user: { body: { login: 'fixtureowner', id: 4242 } },
    'user/repos?visibility=public&affiliation=owner&per_page=100&page=1': { body: [row('leaky'), row('clean'), row('a-fork', { fork: true }), row('old-thing', { archived: true }), row('hidden-thing', { private: true })] },
    'repos/fixtureowner/leaky': meta('leaky'),
    'repos/fixtureowner/clean': meta('clean'),
    'repos/fixtureowner/leaky/vulnerability-alerts': { status: 204 },
    'repos/fixtureowner/clean/vulnerability-alerts': { status: 204 },
    'repos/fixtureowner/leaky/private-vulnerability-reporting': { body: { enabled: true } },
    'repos/fixtureowner/clean/private-vulnerability-reporting': { body: { enabled: true } },
    'repos/fixtureowner/clean/secret-scanning/alerts?state=open&per_page=100&hide_secret=true': { body: [] },
  };
  const gh = h.makeFakeGh(h.tempDir(), table);
  const r = await h.runCli(['--no-site-probes', '--quiet'], { env: { GH_BIN: gh.bin, REPO_SAFETY_CHECK_MIRROR: mirror } });
  assert.equal(r.code, 1, r.stderr);
  assert.match(r.stdout.replace(/\s+/g, ' '), /2 repositories checked: 1 needs attention, 1 looks fine\./);
  assert.match(r.stdout.replace(/\s+/g, ' '), /== fixtureowner\/clean: looks fine \(0 high, 0 worth a look, 0 tidy-up\) ==/);
  for (const hidden of ['a-fork', 'old-thing', 'hidden-thing']) assert.ok(!(r.stdout + r.stderr).includes(hidden));
  assert.ok(!gh.calls().some((args) => /a-fork|old-thing|hidden-thing/.test(args.join(' '))));
  assertNothingLeaked(r.stdout, r.stderr);
  assert.deepEqual(r.tmpLeft, []);
});

test('nothing is installed or run, and dependency files are not judged (--no-network still works as an alias)', async () => {
  const r = await h.runCli(['--local', nodeRepo.root, '--no-network', '--quiet']);
  assert.equal(r.code, 0, r.stdout + r.stderr);
  const out = r.stdout.replace(/\s+/g, ' ');
  assert.doesNotMatch(out, /Python package|lock file|not valid JSON/);
  assert.match(out, /Whether live sites still answer \(--no-site-probes\)/);
  assert.deepEqual(fs.readdirSync(nodeRepo.markers), []);
});

test('gh never sees unrelated environment variables, only its own sign-in ones', async () => {
  const table = ghTable('http://127.0.0.1:9/', { 'repos/fixtureowner/leaky': { body: { full_name: 'fixtureowner/leaky', private: true } } });
  const gh = h.makeFakeGh(h.tempDir(), table);
  const r = await h.runCli(['--local', leaky.root, '--repo', 'fixtureowner/leaky', '--quiet'],
    { env: { GH_BIN: gh.bin, AWS_SECRET_ACCESS_KEY: 'x', GH_TOKEN: 'only-for-gh' } });
  assert.equal(r.code, 2);
  const envs = gh.envs();
  assert.ok(envs.length >= 1);
  for (const keys of envs) {
    assert.ok(!keys.includes('AWS_SECRET_ACCESS_KEY'), 'gh must not see AWS_SECRET_ACCESS_KEY');
    assert.ok(keys.includes('GH_TOKEN'), 'gh keeps its own sign-in variable');
  }
});

test('--deep and --no-build are refused: the tool never installs, builds or runs a scanned repository', async () => {
  for (const flag of ['--deep', '--no-build']) {
    const r = await h.runCli(['--local', nodeRepo.root, '--no-site-probes', '--quiet', flag]);
    assert.equal(r.code, 2);
    assert.match(r.stderr, /was removed in 0\.1\.1: this tool never installs, builds or runs/);
    assert.deepEqual(fs.readdirSync(nodeRepo.markers), []);
    assert.deepEqual(r.tmpLeft, []);
  }
});

test('--local refuses the home folder and folders of keys or settings', async () => {
  const r = await h.runCli(['--local', require('node:os').homedir(), '--no-site-probes', '--quiet']);
  assert.equal(r.code, 2);
});

test('the built-in scan is used, and says it is weaker, when gitleaks is unavailable', async () => {
  const r = await h.runCli(['--local', leaky.root, '--no-site-probes'], { env: { REPO_SAFETY_CHECK_NO_GITLEAKS: '1' } });
  assert.equal(r.code, 1);
  assert.match(r.stderr, /gitleaks is not installed: using the weaker built-in secret patterns/);
  assert.match(r.stdout.replace(/\s+/g, ' '), /That is weaker and will miss things\. Install gitleaks/);
  assert.match(r.stdout.replace(/\s+/g, ' '), /A secret \(AWS access key\) is published/);
  assert.match(r.stdout.replace(/\s+/g, ' '), /A secret \(private key\) is published/);
  assert.match(r.stdout.replace(/\s+/g, ' '), /probably a placeholder/);
  assertNothingLeaked(r.stdout, r.stderr);
  assertNoTrapFired(leaky.markers);
});

test('large files, committed node_modules, GeoIP databases and deleted notes are found in history', async () => {
  const extras = h.makeExtrasRepo(parent);
  const r = await h.runCli(['--local', extras.root, '--no-site-probes', '--quiet']);
  const out = r.stdout.replace(/\s+/g, ' ');
  assert.equal(r.code, 1, r.stderr);
  assert.match(out, /1 file larger than 10 MB is in the history/);
  assert.match(out, /media\/backup\.tar: deleted, but still in history \(first committed 2025-03-02\), 11\.0 MB/);
  assert.match(out, /A node_modules folder was committed \(1 file\)/);
  assert.match(out, /1 GeoIP database \(\.mmdb\) was committed/);
  assert.match(out, /Planning or internal notes were deleted but are still readable in the history \(1 file\)/);
  assert.match(out, /Only what has been committed in this clone was checked/);
  assert.deepEqual(r.tmpLeft, []);
});

test('--gists checks public gists only', async () => {
  const publicId = 'abc123def4567890';
  const secretId = 'feedfacefeedface';
  fs.mkdirSync(path.join(parent, 'gist'), { recursive: true });
  fs.mkdirSync(path.join(parent, 'fixtureowner'), { recursive: true });
  const link = path.join(parent, 'gist', publicId);
  if (!fs.existsSync(link)) fs.symlinkSync(leaky.root, link, 'dir');
  const cleanLink = path.join(parent, 'fixtureowner', 'clean');
  if (!fs.existsSync(cleanLink)) fs.symlinkSync(clean.root, cleanLink, 'dir');
  const gh = h.makeFakeGh(h.tempDir(), {
    user: { body: { login: 'fixtureowner', id: 4242 } },
    'repos/fixtureowner/clean': { body: { full_name: 'fixtureowner/clean', private: false, license: { key: 'mit' } } },
    'repos/fixtureowner/clean/vulnerability-alerts': { status: 204 },
    'repos/fixtureowner/clean/private-vulnerability-reporting': { body: { enabled: true } },
    'users/fixtureowner/gists?per_page=100&page=1': { body: [{ id: publicId, public: true }, { id: secretId, public: false }] },
  });
  const r = await h.runCli(['--repo', 'fixtureowner/clean', '--gists', '--no-site-probes', '--quiet'], { env: { GH_BIN: gh.bin, REPO_SAFETY_CHECK_MIRROR: parent } });
  const out = r.stdout.replace(/\s+/g, ' ');
  assert.equal(r.code, 1, r.stderr);
  assert.match(out, /2 repositories checked: 1 needs attention, 1 looks fine\./);
  assert.match(out, new RegExp(`== gist ${publicId}: needs attention`));
  assert.match(out, /Could not read the secret-scanning settings/);
  assert.ok(!(r.stdout + r.stderr).includes(secretId));
  // only the account's public gist list is asked for, never the signed-in list that includes secret gists
  assert.ok(gh.calls().some((args) => args.includes('users/fixtureowner/gists?per_page=100&page=1')));
  assert.ok(!gh.calls().some((args) => args.some((a) => /^gists\b/.test(a))));
  assertNothingLeaked(r.stdout, r.stderr);
  assert.deepEqual(r.tmpLeft, []);
});
