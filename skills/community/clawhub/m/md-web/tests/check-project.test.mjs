import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { createPublishHelpers } from '../upload.js';

const cli = fileURLToPath(new URL('../check-project.mjs', import.meta.url));
const skill = dirname(cli);

function project(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'md web project '));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const env = { ...process.env, MD_WEB_ACCESS_KEY: 'test access', MD_WEB_SECRET_KEY: 'test secret' };
  delete env.NODE_PATH;
  return { cwd, run: (...args) => spawnSync(process.execPath, [cli, ...args], { cwd, env, encoding: 'utf8' }) };
}

test('check-project reads Markdown and protects credentials while checking config', t => {
  const { cwd, run } = project(t);
  mkdirSync(join(cwd, 'private'), { mode: 0o700 });
  const file = join(cwd, 'private', 'config.json');
  const config = {
    endpoint: 'https://s3.invalid:8443/', public_url: 'https://pages.invalid/prefix/',
    bucket: 'example', region: 'auto', secret_key: 'private value',
  };
  const writeConfig = data => writeFileSync(file, JSON.stringify(data), { mode: 0o600 });
  writeConfig(config);
  writeFileSync(join(cwd, 'public draft.md'), '---\ntitle: metadata\n---\n\nDocument\n========\n![photo][pic]\n\n[pic]: https://images.invalid/photo.png\n');
  const good = run('--config', 'private/config.json', 'public draft.md');
  assert.equal(good.status, 0, good.stderr);
  assert.match(good.stdout, /"expireDays":null/);
  assert.match(good.stdout, /"check":"document"/);
  assert.doesNotMatch(good.stdout, /private value|test access|s3\.invalid/);
  assert.deepEqual(JSON.parse(readFileSync(file, 'utf8')), config);
  writeConfig({ ...config, expire_days: '0' });
  assert.match(run('--config', 'private/config.json').stdout, /"expireDays":0/);

  writeConfig({ ...config, access_key: 'fake\naccess' });
  const badKey = run('--config', 'private/config.json');
  assert.equal(badKey.status, 1);
  assert.match(badKey.stderr, /access_key/);
  assert.doesNotMatch(badKey.stderr, /fake/);

  writeConfig({ ...config, expire_days: -1 });
  writeFileSync(join(cwd, 'public draft.md'), '# Document\n![photo](./private.png)\n');
  const failure = run('--config', 'private/config.json', 'public draft.md');
  assert.equal(failure.status, 1);
  assert.match(failure.stderr, /absolute HTTPS image URL/);
  assert.match(failure.stderr, /expire_days must be a non-negative integer/);

  writeFileSync(file, '{"secret_key":"private value" invalid syntax}');
  const invalid = run('--config', 'private/config.json');
  assert.equal(invalid.status, 1);
  assert.match(invalid.stderr, /cannot read config as JSON/);
  assert.doesNotMatch(invalid.stderr, /private value/);
  if (process.platform !== 'win32') {
    chmodSync(file, 0o644);
    assert.match(run('--config', 'private/config.json').stderr, /owner-only/);
    assert.equal(statSync(file).mode & 0o777, 0o644);
  }
});

test('check-project detects missing or changed files in source and deployed viewer layouts', t => {
  const { cwd, run } = project(t);
  const target = join(cwd, 'static viewer');
  cpSync(join(skill, 'docsify-server'), target, { recursive: true });
  const source = run('--viewer', 'static viewer');
  assert.equal(source.status, 0, source.stderr);
  assert.match(source.stdout, /"layout":"source"/);
  writeFileSync(join(target, 'assets', 'config.js'), 'window.$docsify = {}');
  const modified = run('--viewer', 'static viewer');
  assert.equal(modified.status, 1);
  assert.match(modified.stderr, /assets\/config\.js differs/);

  const deployment = createPublishHelpers(skill).createViewerDeployment();
  for (const { key, payload } of [{ key: 'index.html', payload: deployment.index }, ...deployment.files]) {
    const out = join(target, key);
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, payload);
  }
  const deployed = run('--viewer', 'static viewer');
  assert.equal(deployed.status, 0, deployed.stderr);
  assert.match(deployed.stdout, /"layout":"deployed"/);
  rmSync(join(target, 'assets', deployment.hash, 'docsify.min.js'));
  const missing = run('--viewer', 'static viewer');
  assert.equal(missing.status, 1);
  assert.match(missing.stderr, /docsify\.min\.js/);
});
