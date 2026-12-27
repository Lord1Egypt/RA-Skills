import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import test from 'node:test';

const cli = fileURLToPath(new URL('../scripts/check-project.mjs', import.meta.url));

test('Electron checks the external project, export, and unpacked resources', t => {
  const project = mkdtempSync(path.join(os.tmpdir(), 'electron target '));
  t.after(() => rmSync(project, {recursive: true, force: true}));
  cpSync(new URL('../templates/', import.meta.url), project, {recursive: true});
  const write = (file, value) => writeFileSync(path.join(project, file), value);
  const mkdir = directory => mkdirSync(path.join(project, directory), {recursive: true});
  write('package.json', JSON.stringify({
    type: 'module', main: 'electron/main.js',
    devDependencies: {electron: '^42', 'electron-builder': '^26'},
    scripts: {'electron:build': 'next build && node scripts/check-export.cjs && electron-builder --win dir',
      'test:electron': 'node --test electron/*.test.js'},
  }));
  mkdir('build');
  const next = "export default {output:'export',images:{unoptimized:true}}";
  write('next.config.mjs',next);
  const icon = Buffer.from('89504e470d0a1a0a0000000d494844520000010000000100', 'hex');
  write('build/icon.png', icon);
  const env = {...process.env, NODE_PATH: '', NODE_OPTIONS: ''};
  const run = (...args) => spawnSync(process.execPath, [cli, ...args], {cwd: project, env, encoding: 'utf8'});
  const pass = (...args) => {
    const result = run(...args);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /PASS Electron project/);
  };
  const projectExportCheck = () => spawnSync(process.execPath, ['scripts/check-export.cjs'],
    {cwd: project, env, encoding: 'utf8'});
  const fail = (diagnostic, ...args) => {
    const result = run(...args);
    assert.equal(result.status, 1, result.stdout + result.stderr);
    assert.match(result.stderr, diagnostic);
  };
  assert.equal(run('--help').status, 0);
  assert.match(run('--help').stdout, /Usage:/);
  fail(/Unknown option/, '--unknown');
  const defaults = readFileSync(path.join(project, 'electron/constants.js'), 'utf8');
  const rootOnly = defaults.replace(/const LOCALES = \[.*\]/, 'const LOCALES = []');
  write('electron/constants.js', rootOnly);
  pass('--source-only');
  write('next.config.mjs',next.replace('unoptimized:true','unoptimized:false'));
  fail(/unoptimized images/,'--source-only');
  write('next.config.mjs',next);
  fail(/missing launch page/);
  mkdir('out/_next/static');
  write('out/index.html', '<p>Launch</p>');
  fail(/out\/_next\/ needs exported assets/);
  write('out/_next/static/client.js', 'export {}');
  pass();
  const exported = projectExportCheck();
  assert.equal(exported.status, 0, exported.stderr);

  const main = readFileSync(path.join(project, 'electron/main.js'), 'utf8');
  for (const [valid, invalid] of [
    ['sandbox: true', 'sandbox: false'],
    ['contextIsolation: true', 'contextIsolation: false'],
    ['nodeIntegration: false', 'nodeIntegration: true'],
  ]) {
    write('electron/main.js', main.replace(valid, invalid));
    fail(new RegExp(invalid.split(':')[0]));
  }
  write('electron/main.js',main.replace('sandbox: true','sandbox: true, webSecurity: false'));
  fail(/webSecurity/);
  write('electron/main.js',main.replace('win.focus();',''));
  fail(/restore, show and focus/);
  write('electron/main.js', main.replace('if (isDev || !tray) app.quit();', 'if (isDev) app.quit();'));
  fail(/quit after the last window closes/);
  write('electron/main.js', main);
  const builder = readFileSync(path.join(project, 'electron-builder.yml'), 'utf8');
  write('electron-builder.yml', builder.replace('to: icon.png', 'to: wrong.png'));
  fail(/map build\/icon.png to icon.png/);
  write('electron-builder.yml', builder);
  const single = rootOnly.replace('DEFAULT_LOCALE = ""', 'DEFAULT_LOCALE = "en"');
  write('electron/constants.js', single);
  fail(/include DEFAULT_LOCALE/);
  assert.match(projectExportCheck().stderr, /include DEFAULT_LOCALE/);
  const english = single.replace('LOCALES = []', 'LOCALES = ["en"]');
  write('electron/constants.js', english);
  fail(/missing launch page for app:\/\/local\/en/);
  write('out/en.html', '<p>Locale</p>');
  write('electron/constants.js', english.replace('["en"]', '["en","pt-BR"]'));
  fail(/missing launch page for app:\/\/local\/pt-BR/);
  assert.match(projectExportCheck().stderr, /pt-BR/);
  for (const [list, expected] of [
    ['["en", // "el" retired\n]', 0],
    ['["en", // ]\n "nl",]', 1],
    ['["en", `nl`]', 1],
  ]) {
    write('electron/constants.js', english.replace('["en"]', list));
    for (const result of [projectExportCheck(), run()]) {
      assert.equal(result.status, expected, list + result.stderr);
      if (expected) assert.match(result.stderr, /missing launch page for app:\/\/local\/nl/);
    }
  }
  write('electron/constants.js', english);
  assert.equal(spawnSync(process.execPath, ['--test','electron/locale.test.js'], {cwd: project, env}).status, 0);
  pass();

  mkdir('dist-electron/win-unpacked/resources');
  const unpacked = 'dist-electron/win-unpacked';
  write(unpacked + '/Program.exe', 'exe placeholder');
  cpSync(path.join(project, 'out'), path.join(project, unpacked, 'resources/out'), {recursive: true});
  fail(/resources[\\/]icon.png/, '--unpacked', unpacked);
  write(unpacked + '/resources/icon.png', icon);
  pass('--unpacked', unpacked);
  write(unpacked + '/Program.exe', '');
  fail(/nonempty Windows EXE/, '--unpacked', unpacked);
  write(unpacked + '/Program.exe', 'exe placeholder');
  write(unpacked + '/resources/out/retired.html', 'previous');
  fail(/unexpected packaged file/, '--unpacked', unpacked);
  rmSync(path.join(project, unpacked, 'resources/out/retired.html'));
  write(unpacked + '/resources/out/_next/static/client.js','old app');
  fail(/stale packaged file/,'--unpacked',unpacked);
});
