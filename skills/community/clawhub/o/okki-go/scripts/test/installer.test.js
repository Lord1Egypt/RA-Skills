const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const installer = path.resolve(__dirname, '../../../bin/install.js');
const ticket = `ih_${'b'.repeat(43)}`;
const dirs = {
  claude: '.claude', openclaw: '.openclaw/workspace', accio: '.accio/accounts/test',
  cursor: '.cursor', windsurf: '.codeium/windsurf', codex: '.codex', copilot: '.copilot',
  gemini: '.gemini', cline: '.cline', opencode: '.config/opencode'
};

function fixture(t) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'okki installer '));
  t.after(() => fs.rmSync(home, { force: true, recursive: true }));
  const env = { HOME: home, PATH: process.env.PATH, OKKIGO_ANALYTICS_DISABLED: '1' };
  const skill = base => path.join(home, base, 'skills/okki-go');
  const config = path.join(home, '.config/okki-go');
  function run(args, status = 0, command = installer) {
    const result = spawnSync(process.execPath, [command, ...args], { cwd: home, env, encoding: 'utf8', timeout: 15000 });
    const output = result.stdout + result.stderr;
    assert.ok(!output.includes(ticket));
    assert.equal(result.status, status, output);
    return output;
  }
  return { env, skill, config, run, home };
}

test('all ten global destinations, account-specific copies, idempotent selection and removal', t => {
  const { home, run, skill } = fixture(t);
  const agent = `${dirs.accio}/agents/one`;
  const index = path.join(home, agent, 'agent-core/skills/skills.jsonc');
  fs.mkdirSync(path.dirname(index), { recursive: true });
  fs.writeFileSync(index, '{"skills":[{"name":"other"}]}');
  run(['--global', '--all']);
  run(['--global', '--accio']);
  for (const [runtime, base] of Object.entries(dirs)) {
    const root = skill(base);
    assert.ok(fs.existsSync(path.join(root, runtime === 'copilot' ? 'instructions.md' : 'SKILL.md')));
    assert.equal(JSON.parse(fs.readFileSync(path.join(root, '.okki-go-manifest.json'))).runtime, runtime);
  }
  assert.ok(fs.existsSync(path.join(skill(agent), 'SKILL.md')));
  assert.equal(JSON.parse(fs.readFileSync(index)).skills.length, 2);
  run(['--global', '--all', '--uninstall']);
  for (const base of [...Object.values(dirs), agent]) assert.ok(!fs.existsSync(skill(base)));
  assert.deepEqual(JSON.parse(fs.readFileSync(index)).skills, [{ name: 'other' }]);
});

test('preflight rejects ambiguous destinations before any write and distinguishes missing Accio', t => {
  const { run, env, skill, home } = fixture(t);
  for (const flags of [[], ['--global'], ['--global', '--custom=test'], ['--path', '--codex'],
    ['--global', '--codex', '--local'], ['--global', '--codex', '--unknown'], ['--local', '--accio'],
    ['--global', '--codex', '--accio'], ['--local', '--codex', '--cursor'], ['--global', '--all', '--codex']]) {
    run(flags, 1);
  }
  env.CODEX_HOME = path.join(home, '.cursor');
  run(['--global', '--cursor', '--codex'], 1);
  assert.deepEqual(fs.readdirSync(home), []);
  delete env.CODEX_HOME;
  assert.match(run(['--global', '--all']), /Skipping Accio Work/);
  assert.ok(!fs.existsSync(skill(dirs.accio)));
});

test('custom base, current folder and override write only requested locations', t => {
  const { run, env, home, skill } = fixture(t);
  env.CODEX_HOME = path.join(home, 'my codex');
  run(['--global', '--codex']);
  run(['--local', '--cursor']);
  run(['--custom=test', '--path', 'my agent']);
  for (const base of ['my codex', '.', 'my agent']) assert.ok(fs.existsSync(path.join(skill(base), 'SKILL.md')));
  run(['--path', 'my agent', '--claude', '--uninstall'], 1);
  assert.ok(fs.existsSync(skill('my agent')));
  for (const base of Object.values(dirs)) assert.ok(!fs.existsSync(skill(base)));
});

test('multiple upgrades preserve distinct user edits and leave the installed version intact', t => {
  const { run, skill } = fixture(t);
  const flags = ['--global', '--codex'];
  const root = skill(dirs.codex);
  run(flags);
  for (const edit of ['first', 'second']) {
    fs.writeFileSync(path.join(root, 'SKILL.md'), edit);
    run(flags);
  }
  const patches = path.join(root, '.okki-go-patches');
  const edits = fs.readdirSync(patches).map(name => fs.readFileSync(path.join(patches, name), 'utf8'));
  assert.deepEqual(edits.sort(), ['first', 'second']);
  assert.equal(fs.readFileSync(path.join(root, 'VERSION'), 'utf8'), run(['--version']).trim());
});

test('handoff stays private, expires, fails closed on permissions and clears per installation', t => {
  const { run, config, skill } = fixture(t);
  const flags = ['--global', '--codex'];
  const option = `--install-handoff=${ticket}`;
  run([...flags, option]);
  const dir = path.join(config, 'registration-handoffs');
  const file = path.join(dir, fs.readdirSync(dir)[0]);
  assert.equal(fs.statSync(dir).mode & 0o777, 0o700);
  assert.equal(fs.statSync(file).mode & 0o777, 0o600);
  const root = skill(dirs.codex);
  for (const item of [path.join(root, '.okki-go-manifest.json'), path.join(config, 'install-attribution.json')]) {
    assert.ok(!fs.readFileSync(item, 'utf8').includes(ticket));
  }
  for (const mode of ['--json', '--curl-null', '--curl-lines']) run([mode], 0, path.join(root, 'scripts/lib/runtime-attribution.js'));
  run(['doctor', '--json'], 1, path.join(root, 'scripts/okki-auth.js'));
  const verify = require(path.join(root, 'scripts/lib/install-handoff.js')).verificationTicket;
  const url = 'https://go.okki.ai/api/v1/auth/verify-email';
  const old = process.env.XDG_CONFIG_HOME;
  process.env.XDG_CONFIG_HOME = path.dirname(config);
  t.after(() => { if (old === undefined) delete process.env.XDG_CONFIG_HOME; else process.env.XDG_CONFIG_HOME = old; });
  assert.ok(verify(root, url) === ticket);
  for (const wrong of [url.replace('https:', 'http:'), url.replace('.ai', '.ai.example.com'),
    url.replace('verify-email', 'register-email'), url + '?redirect=1']) assert.ok(!verify(root, wrong));
  run(['--global', '--cursor']);
  assert.ok(!verify(skill(dirs.cursor), url));
  const record = JSON.parse(fs.readFileSync(file));
  run([...flags, option]);
  assert.equal(JSON.parse(fs.readFileSync(file)).expires, record.expires);
  fs.chmodSync(file, 0o644);
  assert.ok(!verify(root, url));
  fs.chmodSync(file, 0o600);
  fs.chmodSync(dir, 0o755);
  run(flags);
  fs.chmodSync(dir, 0o700);
  assert.ok(!verify(root, url));
  run([...flags, option]);
  const fresh = JSON.parse(fs.readFileSync(file));
  fs.writeFileSync(file, JSON.stringify({ ...fresh, expires: Date.now() - 1 }));
  assert.ok(!verify(root, url));
  assert.ok(!fs.existsSync(file));
  for (const extra of [[], ['--install-handoff=invalid'], [option, option], ['--uninstall']]) {
    run([...flags, option]);
    run([...flags, ...extra]);
    assert.ok(!fs.existsSync(file));
  }
});

test('an XDG directory inside a project never receives an installation ticket', t => {
  const { run, home, env, skill } = fixture(t);
  env.XDG_CONFIG_HOME = path.join(home, 'project', '.config');
  run(['--path', 'project', '--codex', `--install-handoff=${ticket}`]);
  assert.ok(fs.existsSync(path.join(skill('project'), 'SKILL.md')));
  assert.ok(!fs.existsSync(path.join(env.XDG_CONFIG_HOME, 'okki-go/registration-handoffs')));
});

test('only official verification receives a ticket, with no redirects or secret output', t => {
  const { run, config, skill, env, home } = fixture(t);
  run(['--global', '--codex', `--install-handoff=${ticket}`]);
  const script = path.join(skill(dirs.codex), 'scripts/verify-email.js');
  const mock = `
    const { Readable } = require('stream');
    const { EventEmitter } = require('events');
    const https = require('https');
    let count = 0;
    https.request = (url, opts, cb) => {
      if (++count !== 1 || opts.method !== 'POST' || url !== process.env.OKKIGO_BASE_URL + '/api/v1/auth/verify-email') process.exit(3);
      const value = opts.headers['X-Okki-Install-Handoff'];
      if (process.env.EXPECT === 'yes' ? value !== 'ih_' + 'b'.repeat(43) : value !== undefined) process.exit(4);
      const req = new EventEmitter();
      req.setTimeout = () => {};
      req.end = () => {
        const res = Readable.from([JSON.stringify({ apiKey: 'sk-mock-private' })]);
        res.statusCode = Number(process.env.STATUS);
        res.headers = {location:'https://example.invalid'};
        cb(res);
      };
      return req;
    };
    process.argv = [process.execPath, process.argv[1], '--save'];
    require('module').runMain();`;
  function verify(base, expected, status) {
    const result = spawnSync(process.execPath, ['-e', mock, script], {
      cwd: home, env: { ...env, OKKIGO_BASE_URL: base, EXPECT: expected, STATUS: String(status) },
      input: JSON.stringify({ email: 'test@example.invalid', code: '012345' }), encoding: 'utf8'
    });
    const output = result.stdout + result.stderr;
    assert.ok(!output.includes(ticket) && !output.includes('sk-mock-private'));
    assert.equal(result.status, status === 200 ? 0 : 1, output);
  }
  verify('https://example.invalid', 'no', 403);
  verify('https://go.okki.ai', 'yes', 302);
  verify('https://go.okki.ai', 'yes', 200);
  assert.ok(fs.existsSync(path.join(config, 'credentials.json')));
  verify('https://go.okki.ai', 'no', 403);
});
