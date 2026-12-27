import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, unlinkSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import test from 'node:test';

const cli = fileURLToPath(new URL('../scripts/check-project.mjs', import.meta.url));

test('Tauri checks external source, exports, and both updater configurations', t => {
  const project = mkdtempSync(path.join(os.tmpdir(), 'tauri target '));
  t.after(() => rmSync(project, {recursive: true, force: true}));
  cpSync(new URL('../templates/', import.meta.url), project, {recursive: true});
  const write = (file, value) => writeFileSync(path.join(project, file), value);
  const read = file => readFileSync(path.join(project, file), 'utf8');
  const mkdir = directory => mkdirSync(path.join(project, directory), {recursive: true});
  const configPath = 'src-tauri/tauri.conf.json';
  const capsPath = 'src-tauri/capabilities/default.json';
  const rustPath = 'src-tauri/src/lib.rs';
  const cargoPath = 'src-tauri/Cargo.toml';
  const pkg = {
    version: '0.1.0',
    scripts: {'build:tauri': 'cross-env TAURI_BUILD=1 next build && node src-tauri/check-export.cjs'},
    dependencies: Object.fromEntries(['opener', 'process', 'updater'].map(plugin => ['@tauri-apps/plugin-' + plugin, '^2'])),
  };
  const config = JSON.parse(read(configPath));
  config.mainBinaryName = 'Sample';
  config.app.windows[0].url = '/en/';
  config.plugins.updater = {endpoints: ['https://example.com/releases/latest/download/latest.json'], pubkey: 'public-key-fixture'};
  write(configPath, JSON.stringify(config));
  write('package.json', JSON.stringify(pkg));
  const env = {...process.env, NODE_PATH: '', NODE_OPTIONS: ''};
  const run = (...args) => spawnSync(process.execPath, [cli, ...args], {cwd: project, env, encoding: 'utf8'});
  const pass = (...args) => {
    const result = run(...args);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /PASS Tauri project/);
  };
  const fail = (diagnostic, ...args) => {
    const result = run(...args);
    assert.equal(result.status, 1, result.stdout + result.stderr);
    assert.match(result.stderr, diagnostic);
  };
  assert.match(run('--help').stdout, /Usage:/);
  assert.equal(run('--help').status, 0);
  fail(/Unknown option/, '--unknown');
  pass('--source-only');
  fail(/missing launch page/);
  mkdir('out/en');
  write('out/en/index.html', '<p>Launch</p>');
  fail(/_next\/ needs exported assets/);
  mkdir('out/_next/static');
  write('out/_next/static/client.js', 'export {}');
  pass();
  const exported = spawnSync(process.execPath, ['src-tauri/check-export.cjs'],
    {cwd: project, env, encoding: 'utf8'});
  assert.equal(exported.status, 0, exported.stderr);

  for (const [change, diagnosis] of [
    [copy => { copy.app.windows[0].url = '/en'; }, /main window URL/],
    [copy => { copy.app.security.csp['script-src'] = '*'; }, /production CSP/],
    [copy => { copy.plugins.updater.endpoints = ['http://example.com/latest.json']; }, /HTTPS feed/],
    [copy => { copy.version = '0.2.0'; }, /synchronize the desktop version/],
  ]) {
    const copy = structuredClone(config);
    change(copy);
    write(configPath, JSON.stringify(copy));
    fail(diagnosis);
  }
  write(configPath, JSON.stringify(config));
  const rust = read(rustPath);
  const original = JSON.parse(read(capsPath));
  for (const [permission,diagnostic] of [['updater:deny-check',/allow check/],
    ['process:deny-restart',/allow restart/],['opener:deny-open-url',/allow opening links/]]) {
    write(capsPath, JSON.stringify({...original,permissions:[...original.permissions,permission]}));
    fail(diagnostic,'--source-only');
  }
  write(capsPath,JSON.stringify({...original,permissions:original.permissions.map(p =>
    p === 'updater:default' ? 'updater:deny-check' : p)}));
  fail(/allow check/);
  write(capsPath, JSON.stringify(original));
  write(rustPath, rust.replace('let mut builder = tauri::Builder::default();',
    'let mut builder = tauri::Builder::default().plugin(tauri_plugin_process::init());'));
  fail(/register it before other plugins/);
  write(rustPath, rust);

  delete config.plugins.updater;
  config.bundle.createUpdaterArtifacts = false;
  write(configPath, JSON.stringify(config));
  fail(/align JS dependency/);
  delete pkg.dependencies['@tauri-apps/plugin-updater'];
  write('package.json', JSON.stringify(pkg));
  write(rustPath, rust.replace(/^.*\.plugin\(tauri_plugin_updater::.*\r?\n/m, ''));
  write(cargoPath, read(cargoPath).replace(/^tauri-plugin-updater.*\r?\n/m, ''));
  const caps = JSON.parse(read(capsPath));
  caps.permissions = caps.permissions.filter(permission => permission !== 'updater:default');
  write(capsPath, JSON.stringify(caps));
  fail(/missing dependency @tauri-apps\/plugin-updater/);
  unlinkSync(path.join(project,'desktop/updater.ts'));
  unlinkSync(path.join(project,'desktop/useAutoUpdate.ts'));
  pass();
});
