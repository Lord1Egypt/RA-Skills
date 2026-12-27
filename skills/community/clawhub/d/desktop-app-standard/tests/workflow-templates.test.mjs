import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {assertNsisEnglish} from '../scripts/delivery-checks.mjs';
import * as yaml from '../scripts/vendor/js-yaml.mjs';

const skill = path.resolve(import.meta.dirname, '..');

test('default desktop workflows publish automatically through gated release jobs', () => {
  const tauri = yaml.load(fs.readFileSync(path.join(skill, 'templates/workflows/release-tauri.yml'), 'utf8'));
  const electron = yaml.load(fs.readFileSync(path.join(skill, 'templates/workflows/release-electron.yml'), 'utf8'));
  for (const [config, publisher] of [[tauri, tauri.jobs.verify], [electron, electron.jobs.publish]]) {
    assert.deepEqual(config.on, {push:{tags:['v*']},workflow_dispatch:null});
    for (const job of [config.jobs.validate,config.jobs.build,publisher]) assert.equal(job.if,undefined);
    assert.equal(publisher.steps.at(-1).if,undefined);
    assert.equal(config.env.TAG, '${{ github.ref_name }}');
    assert.equal(config.jobs.validate.steps[0].if, "github.ref_type != 'tag'");
    assert.equal(config.jobs.validate.steps[1].with.ref, '${{ github.sha }}');
    assert.equal(config.jobs.build.steps[0].with.ref, '${{ needs.validate.outputs.commit }}');
    assert.equal(config.jobs.build.needs, 'validate');
    assert.deepEqual(publisher.needs, ['validate', 'build']);
    assert.deepEqual(publisher.concurrency, { group: 'desktop-release-publication', queue: 'max' });
    assert.equal(config.jobs.validate.steps.some(step => step.run?.endsWith('release-state.mjs guard')), true);
    assert.match(publisher.steps.at(-1).run, /release-state\.mjs publish/);
    assert.equal(publisher.environment, undefined);
  }
  const build = tauri.jobs.build.steps;
  const action = build.findIndex(step => step.id === 'tauri');
  assert.match(build[action - 1].run, /release-state\.mjs guard/);
  assert.equal(build[action].with.releaseDraft, true);
  assert.equal(build[action + 1].env.PACKAGED_VERSION, '${{ steps.tauri.outputs.appVersion }}');
  assert.equal(tauri.jobs.verify.env.RELEASE_ID, '${{ needs.build.outputs.release_id }}');
  const publish = electron.jobs.publish.steps;
  const stage = publish.findIndex(step => step.id === 'stage');
  assert.match(publish[stage - 1].run, /release-state\.mjs guard/);
  assert.equal(publish[stage].with.draft, true);
  assert.equal(publish[stage + 1].env.RELEASE_ID, '${{ steps.stage.outputs.id }}');
});

test('Tauri default workflow delegates complete feed and digest verification', () => {
  const tauri = yaml.load(fs.readFileSync(path.join(skill, 'templates/workflows/release-tauri.yml'), 'utf8'));
  const step = tauri.jobs.verify.steps.find(step => step.run?.includes('verify-draft'));
  assert.match(step.run, /gh api.*release.json/);
  assert.match(step.run, /release-assets.mjs verify-draft/);
  assert.equal(tauri.jobs.verify.env.PLATFORMS.split(' ').length, 6);
  assert.equal(tauri.jobs.verify.steps.at(-1).run, 'node .github/scripts/release-state.mjs publish dist');
});

test('desktop release jobs install with the tag version even when the source version is stale', () => {
  const bash = process.platform === 'win32' ? 'C:/Program Files/Git/bin/bash.exe' : 'bash';
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'desktop-release-version-'));
  const read = file => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
  const write = (file, value) => fs.writeFileSync(path.join(root, file), JSON.stringify(value));
  try {
    fs.mkdirSync(path.join(root, 'src-tauri'));
    fs.mkdirSync(path.join(root, '.github/scripts'), {recursive: true});
    fs.copyFileSync(path.join(skill, 'scripts/release-version.mjs'), path.join(root, '.github/scripts/release-version.mjs'));
    const stale = { name: 'desktop-fixture', version: '1.2.2' };
    for (const stack of ['electron', 'tauri']) {
      const { jobs } = yaml.load(fs.readFileSync(path.join(skill, 'templates/workflows/release-' + stack + '.yml'), 'utf8'));
      for (const jobName of ['validate', 'build']) {
        const { steps } = jobs[jobName];
        const index = steps.findIndex(step => step.name === 'Apply the release version');
        assert.ok(index > steps.findIndex(step => step.uses?.startsWith('actions/setup-node@')));
        assert.equal(steps[index + 1].run, 'npm ci');
        const step = steps[index];
        assert.equal(step.env.APP_VERSION, jobName === 'validate'
          ? '${{ steps.version.outputs.version }}' : '${{ needs.validate.outputs.version }}');
        const version = stack === 'tauri' ? '1.2.3-beta.1' : '1.2.3';
        const configVersion = jobName === 'validate' ? '../package.json' : stale.version;
        write('package.json', { ...stale, scripts: { version: 'exit 42' } });
        write('package-lock.json', { ...stale, lockfileVersion: 3, packages: { '': stale } });
        write('src-tauri/tauri.conf.json', { version: configVersion, productName: 'Desktop fixture' });
        write('src-tauri/tauri.windows.conf.json', {version: stale.version, bundle: {targets: ['nsis']}});
        write('src-tauri/tauri.linux.conf.json', {productName: 'Linux'});
        assert.equal(step.run, 'node .github/scripts/release-version.mjs apply ' + stack);
        const run = spawnSync(bash, ['-ec', 'node .github/scripts/release-version.mjs apply "$1"\nnpm ci --ignore-scripts --no-audit --no-fund --offline', 'test', stack], {
          cwd: root, encoding: 'utf8', env: { ...process.env, APP_VERSION: version },
        });
        assert.equal(run.status, 0, run.error?.message || run.stderr);
        assert.equal(read('package.json').name, stale.name);
        assert.equal(read('package.json').version, version);
        const lock = read('package-lock.json');
        assert.equal(lock.version, version);
        assert.equal(lock.packages[''].version, version);
        if (stack === 'tauri') {
          assert.deepEqual(read('src-tauri/tauri.windows.conf.json'), {version, bundle: {targets: ['nsis']}});
          assert.deepEqual(read('src-tauri/tauri.linux.conf.json'), {productName: 'Linux'});
          assert.deepEqual(read('src-tauri/tauri.conf.json'), {
            version: configVersion === '../package.json' ? configVersion : version,
            productName: 'Desktop fixture',
          });
        }
      }
    }
    write('src-tauri/tauri.windows.conf.json', {bundle: {targets: ['nsis'], windows: {nsis: {languages: ['SimpChinese']}}}});
    const drifted = spawnSync(process.execPath, ['.github/scripts/release-version.mjs', 'apply', 'tauri'], {
      cwd: root, encoding: 'utf8', env: {...process.env, APP_VERSION: '1.2.3'},
    });
    assert.notEqual(drifted.status, 0);
    assert.match(drifted.stderr, /Tauri NSIS requires languages/);
    write('.desktop-policy.json', {installerLanguage: {tauri: 'SimpChinese'}});
    const matched = spawnSync(process.execPath, ['.github/scripts/release-version.mjs', 'apply', 'tauri'], {
      cwd: root, encoding: 'utf8', env: {...process.env, APP_VERSION: '1.2.3'},
    });
    assert.equal(matched.status, 0, matched.stderr);
    for (const enabled of [true, false]) {
      write('src-tauri/tauri.windows.conf.json', {bundle: {targets: ['nsis'], windows: {nsis: {
        languages: ['SimpChinese'], 'display-language-selector': enabled,
      }}}});
      const alias = spawnSync(process.execPath, ['.github/scripts/release-version.mjs', 'apply', 'tauri'], {
        cwd: root, encoding: 'utf8', env: {...process.env, APP_VERSION: '1.2.3'},
      });
      assert.equal(alias.status, enabled ? 1 : 0, alias.stderr);
      if (enabled) assert.match(alias.stderr, /Tauri NSIS requires languages/);
    }
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});


test('installer YAML gate uses the application parser for block, flow and aliased configurations', () => {
  const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'installer-yaml-'));
  assert.equal(path.dirname(temporary), path.resolve(os.tmpdir()));
  try {
    // Model a strict dependency layout: js-yaml is private to app-builder-lib.
    for (const name of ['electron-builder', 'app-builder-lib']) {
      const directory = path.join(temporary, 'node_modules', name);
      fs.mkdirSync(directory, {recursive: true});
      fs.writeFileSync(path.join(directory, 'package.json'), JSON.stringify({name, main: 'index.js'}));
      fs.writeFileSync(path.join(directory, 'index.js'), 'throw new Error("Do not execute builder code");');
    }
    const dependencies = path.join(temporary, 'node_modules/app-builder-lib/node_modules');
    fs.mkdirSync(dependencies);
    const parser = path.join(dependencies, 'js-yaml');
    fs.mkdirSync(parser);
    fs.writeFileSync(path.join(parser, 'package.json'), JSON.stringify({main: 'index.mjs'}));
    fs.copyFileSync(path.join(skill, 'scripts/vendor/js-yaml.mjs'), path.join(parser, 'index.mjs'));
    const file = path.join(temporary, 'electron-builder.yml');
    const block = 'nsis:\n  installerLanguages: [en_US]\n  displayLanguageSelector: false\n';
    const accepted = [block,
      block.replace('  installerLanguages', '\n    installerLanguages').replace('  displayLanguageSelector', '    displayLanguageSelector').replace('[en_US]', '[en_US] # English only'),
      block.replace('[en_US]', '\n    - en_US'),
      'nsis: {installerLanguages: [en_US], displayLanguageSelector: false}\n',
      'defaults: &english {installerLanguages: [en_US], displayLanguageSelector: false}\nnsis: *english\n',
      'defaults: &english {installerLanguages: [en_US]}\nnsis:\n  <<: *english\n  displayLanguageSelector: false\n',
    ];
    for (const text of accepted) assertNsisEnglish(file, text);
    for (const text of [block.replace('[en_US]', '[en_US, zh_CN]'),
      block.replace('[en_US]', '\n    - en_US\n    - zh_CN'),
      block.replace('false', 'true'), 'nsis: {installerLanguages: [en_US], displayLanguageSelector: false,']) {
      assert.throws(() => assertNsisEnglish(file, text));
    }
    fs.writeFileSync(file, accepted[3]);
    const script = path.join(skill, 'scripts/delivery-checks.mjs');
    const result = spawnSync(process.execPath, [script, '--installer', file], {encoding: 'utf8'});
    assert.equal(result.status, 0, result.stderr);
    fs.writeFileSync(file, block.replace('false', 'true'));
    assert.notEqual(spawnSync(process.execPath, [script, '--installer', file]).status, 0);
  } finally { fs.rmSync(temporary, {recursive: true, force: true}); }
});
