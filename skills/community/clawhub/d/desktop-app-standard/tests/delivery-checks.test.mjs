import test from 'node:test';
import assert from 'node:assert/strict';
import {deliveryFindings, assertNsisEnglish} from '../scripts/delivery-checks.mjs';
import {runTraps, defaultContext} from '../scripts/ci-traps.mjs';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';

const ids = (file, text) => deliveryFindings([{file, text}]).map(item => item.id);
test('installed release CLIs run through a directory link and stay inert when imported', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'installed-skill-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const source = fileURLToPath(new URL('../scripts/', import.meta.url));
  const linked = path.join(root, 'scripts');
  fs.symlinkSync(source, linked, process.platform === 'win32' ? 'junction' : 'dir');
  const config = path.join(root, 'electron-builder.json');
  fs.writeFileSync(config, JSON.stringify({nsis: {installerLanguages: ['en_US'], displayLanguageSelector: false}}));
  for (const scripts of [source, linked]) {
    const run = (name, ...args) => spawnSync(process.execPath, [path.join(scripts, name), ...args], {cwd: root, encoding: 'utf8'});
    assert.equal(run('delivery-checks.mjs', '--installer', config).status, 0);
    const missing = run('delivery-checks.mjs', '--installer', config + '.missing');
    assert.equal(missing.status, 1);
    assert.match(missing.stderr, /ENOENT/);
    const assets = run('release-assets.mjs', 'ready', config + '.missing', config);
    assert.equal(assets.status, 1);
    assert.match(assets.stderr, /ENOENT/);
    const version = run('release-version.mjs', 'unknown');
    assert.equal(version.status, 1);
    assert.match(version.stderr, /Expected resolve or apply/);
  }
  const imports = ['delivery-checks', 'release-assets', 'release-version'].map(name => "import './scripts/" + name + ".mjs';");
  const imported = spawnSync(process.execPath, ['--input-type=module', '-e', imports.join('\n')], {cwd: root, encoding: 'utf8'});
  assert.equal(imported.status, 0, imported.stderr);
});

test('installer gate reads the project language independently of the builder config', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'installer-policy-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const script = fileURLToPath(new URL('../scripts/delivery-checks.mjs', import.meta.url));
  const config = path.join(root, 'electron-builder.json');
  const policy = path.join(root, '.desktop-policy.json');
  const run = (...args) => spawnSync(process.execPath, [script, '--installer', config, ...args], {cwd: root, encoding: 'utf8'});
  const setLanguages = (languages, selector = false) => fs.writeFileSync(config, JSON.stringify({nsis: {installerLanguages: languages, displayLanguageSelector: selector}}));
  setLanguages(['zh_CN']);
  assert.equal(run().status, 1);
  fs.writeFileSync(policy, JSON.stringify({installerLanguage: {electron: 'zh_CN'}}));
  assert.equal(run().status, 0);
  setLanguages(['en_US']);
  assert.equal(run().status, 1);
  setLanguages(['zh_CN', 'en_US']);
  assert.equal(run().status, 1);
  setLanguages(['zh_CN'], true);
  assert.equal(run().status, 1);
  fs.renameSync(policy, path.join(root, 'custom.json'));
  setLanguages(['zh_CN']);
  assert.equal(run('--policy', 'custom.json').status, 0);
  assert.equal(run('--policy', 'missing.json').status, 1);
  fs.writeFileSync(policy, JSON.stringify({installerLanguage: {electron: []}}));
  assert.match(run().stderr, /Invalid installerLanguage/);
});
test('the installer gate CLI succeeds on explicit English and fails closed on a missing config', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'installer-gate-'));
  const script = fileURLToPath(new URL('../scripts/delivery-checks.mjs', import.meta.url));
  try {
    const config = path.join(root, 'electron-builder.json');
    fs.writeFileSync(config, JSON.stringify({nsis: {installerLanguages: ['en_US'], displayLanguageSelector: false}}));
    assert.equal(spawnSync(process.execPath, [script, '--installer', config]).status, 0);
    assert.notEqual(spawnSync(process.execPath, [script, '--installer', config + '.missing']).status, 0);
    fs.writeFileSync(config, JSON.stringify({nsis: {installerLanguages: ['en_US', 'zh_CN']}}));
    assert.notEqual(spawnSync(process.execPath, [script, '--installer', config]).status, 0);
    const yaml = path.join(root, 'electron-builder.yml');
    fs.writeFileSync(yaml, 'nsis: {installerLanguages: [en_US], displayLanguageSelector: false}\n');
    const unresolved = spawnSync(process.execPath, [script, '--installer', yaml], {encoding: 'utf8'});
    assert.notEqual(unresolved.status, 0);
    assert.match(unresolved.stderr, /YAML parser unavailable/);
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});
test('delivery source checks catch the application regressions and ignore test fixtures', () => {
  const oldCache = 'Path.Combine(UpdatesRoot, version)';
  assert.ok(ids('app/UpdateService.cs', oldCache).includes('update-cache-architecture'));
  assert.deepEqual(ids('app/UpdateService.cs', '// ' + oldCache), []);
  assert.deepEqual(ids('tests/UpdateService.cs', oldCache), []);
  assert.deepEqual(ids('app/UpdateService.cs', 'Path.Combine(UpdatesRoot, architecture, version)'), []);
  assert.ok(ids('scripts/release-assets.mjs', 'function verifyAssets() { return Object.keys(manifests); }').includes('release-manifest-inventory'));
  assert.ok(ids('scripts/release-assets.mjs', 'assets.filter(a => a.digest && a.digest.startsWith("sha256:"))').includes('release-digest-skipped'));
  assert.deepEqual(ids('scripts/release-assets.mjs', 'requiredManifests.map(name => manifests[name]);'), []);
  assert.ok(ids('tools/release.ps1', 'Get-ChildItem $artifacts -File | Where-Object { $_.Name -like "*.zip" }; Get-FileHash $file').includes('release-checksum-inventory'));
  assert.deepEqual(ids('tools/release.ps1', '$assets | Get-FileHash -Algorithm SHA256'), []);
  assert.ok(ids('tools/release.ps1', 'Compress-Archive -Path (Join-Path $published "*")').includes('archive-incomplete-directory'));
});

test('installer checks reject multilingual configurations and accept explicit English', () => {
  const config = {build: {win: {target: ['nsis']}, nsis: {installerLanguages: ['en_US'], displayLanguageSelector: false}}};
  assert.deepEqual(ids('desktop/package.json', JSON.stringify(config)), []);
  assertNsisEnglish('package.json', JSON.stringify(config));
  config.build.nsis.installerLanguages.push('zh_CN');
  assert.ok(ids('desktop/package.json', JSON.stringify(config)).includes('installer-ui-language'));
  assert.throws(() => assertNsisEnglish('package.json', JSON.stringify(config)), /NSIS requires/);
  for (const yaml of ['nsis: {installerLanguages: [en_US], displayLanguageSelector: false}\n',
    'nsis:\n  installerLanguages: [en_US, zh_CN]\n']) {
    const findings = deliveryFindings([{file: 'electron-builder.yml', text: yaml}]);
    assert.equal(findings.length, 1);
    assert.equal(findings[0].severity, 'notice');
    assert.equal(findings[0].confidence, 'unknown');
  }
  assert.deepEqual(ids('package.json', JSON.stringify({build:{win:{target:['portable']}}})), []);
  const inno = '[Setup]\nShowLanguageDialog=no\n[Languages]\nName: "english"; MessagesFile: "compiler:Default.isl"\n[Files]\n';
  assert.deepEqual(ids('tools/installer/App.iss', inno), []);
  assert.ok(ids('tools/installer/App.iss', inno.replace('Default.isl', 'Languages\\ChineseSimplified.isl')).includes('installer-ui-language'));
});

test('workflow checks catch incomplete archive and checksum rerun patterns', () => {
  const scan = text => runTraps([{file:'release.yml', text}], defaultContext()).map(item => item.id);
  assert.ok(scan('dotnet publish app\nCompress-Archive -Path "$published/*" -DestinationPath app.zip').includes('archive-incomplete-directory'));
  assert.equal(scan('dotnet publish app\ntar -a -c -f app.zip -C $published .').includes('archive-incomplete-directory'), false);
  assert.ok(scan('sha256sum * > SHA256SUMS').includes('checksum-self-reference'));
  assert.equal(scan("find . -type f ! -name SHA256SUMS -print0 | xargs -0 sha256sum > SHA256SUMS").includes('checksum-self-reference'), false);
});

test('Tauri NSIS language checks support default English, platform overrides, policy and unverified formats', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tauri-lang-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const script = fileURLToPath(new URL('../scripts/delivery-checks.mjs', import.meta.url));
  const base = path.join(root, 'tauri.conf.json');
  const win = path.join(root, 'tauri.windows.conf.json');
  const policy = path.join(root, '.desktop-policy.json');
  const run = (...args) => spawnSync(process.execPath, [script, '--installer', ...args], {cwd: root, encoding: 'utf8'});

  assert.deepEqual(ids('src-tauri/tauri.conf.json', JSON.stringify({bundle: {targets: ['nsis']}})), []);
  assert.deepEqual(ids('src-tauri/tauri.conf.json', JSON.stringify({bundle: {windows: {nsis: {languages: ['English'], displayLanguageSelector: false}}}})), []);
  assert.ok(ids('src-tauri/tauri.conf.json', JSON.stringify({bundle: {windows: {nsis: {languages: ['English', 'SimpChinese']}}}})).includes('installer-ui-language'));
  assert.ok(ids('src-tauri/tauri.conf.json', JSON.stringify({bundle: {windows: {nsis: {displayLanguageSelector: true}}}})).includes('installer-ui-language'));
  assert.deepEqual(deliveryFindings([
    {file: 'src-tauri/tauri.conf.json', text: JSON.stringify({bundle: {windows: {nsis: {languages: ['SimpChinese'], displayLanguageSelector: true}}}})},
    {file: 'src-tauri/tauri.windows.conf.json', text: JSON.stringify({bundle: {targets: ['msi']}})},
  ]), []);
  const overrideFindings = deliveryFindings([
    {file: 'src-tauri/tauri.conf.json', text: JSON.stringify({bundle: {targets: ['nsis']}})},
    {file: 'src-tauri/tauri.windows.conf.json', text: JSON.stringify({bundle: {windows: {nsis: {languages: ['SimpChinese']}}}})},
  ]);
  assert.deepEqual(overrideFindings.map(item => [item.id, item.file]), [['installer-ui-language', 'src-tauri/tauri.windows.conf.json']]);

  const json5Notice = deliveryFindings([{file: 'src-tauri/tauri.conf.json5', text: '{ bundle: { windows: { nsis: { languages: ["English"] } } } }'}]);
  assert.equal(json5Notice[0]?.id, 'installer-config-unverified');
  assert.equal(json5Notice[0]?.severity, 'notice');

  fs.writeFileSync(base, JSON.stringify({bundle: {targets: ['nsis']}}));
  assert.equal(run(base).status, 0);
  fs.writeFileSync(win, JSON.stringify({bundle: {windows: {nsis: {languages: ['SimpChinese']}}}}));
  assert.equal(run(base).status, 1);
  fs.writeFileSync(policy, JSON.stringify({installerLanguage: {tauri: 'SimpChinese'}}));
  assert.equal(run(base).status, 0);
  fs.writeFileSync(win, JSON.stringify({bundle: {windows: {nsis: {languages: ['SimpChinese'], displayLanguageSelector: true}}}}));
  assert.equal(run(base).status, 1);
  for (const enabled of [false, true]) {
    const override = JSON.stringify({bundle: {windows: {nsis: {languages: ['SimpChinese'], 'display-language-selector': enabled}}}});
    fs.writeFileSync(win, override);
    assert.equal(run(base).status, enabled ? 1 : 0);
    const findings = deliveryFindings([{file: 'tauri.windows.conf.json', text: override}], {tauri: 'SimpChinese'});
    assert.deepEqual(findings.map(f => f.id), enabled ? ['installer-ui-language'] : []);
  }
});

test('Tauri installer CLI and audit respect the selected base and Windows file formats', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tauri-formats-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const script = fileURLToPath(new URL('../scripts/delivery-checks.mjs', import.meta.url));
  for (const [input, other, text] of [
    ['tauri.conf.json', 'tauri.windows.conf.json5', '{ bundle: { targets: ["msi"] } }'],
    ['tauri.conf.json', 'Tauri.windows.toml', '[bundle]\ntargets = ["msi"]'],
    ['tauri.windows.conf.json', 'tauri.conf.json5', '{ bundle: { targets: ["msi"] } }'],
    ['tauri.windows.conf.json', 'Tauri.toml', '[bundle]\ntargets = ["msi"]'],
  ]) {
    const dir = fs.mkdtempSync(path.join(root, 'app-'));
    const files = [{file: input, text: '{}'}, {file: other, text}];
    for (const item of files) fs.writeFileSync(path.join(dir, item.file), item.text);
    const run = () => spawnSync(process.execPath, [script, '--installer', input], {cwd: dir, encoding: 'utf8'});
    const result = run();
    assert.equal(result.status, 1);
    assert.ok(result.stderr.includes(other), result.stderr);
    assert.match(result.stderr, /resolved JSON/);
    assert.deepEqual(deliveryFindings(files).map(f => [f.id, f.file]), [['installer-config-unverified', other]]);

    const preferred = input === 'tauri.conf.json' ? 'tauri.windows.conf.json' : 'tauri.conf.json';
    fs.writeFileSync(path.join(dir, preferred), '{}');
    assert.equal(run().status, 0);
    assert.deepEqual(deliveryFindings([...files, {file: preferred, text: '{}'}]), []);
  }
});
