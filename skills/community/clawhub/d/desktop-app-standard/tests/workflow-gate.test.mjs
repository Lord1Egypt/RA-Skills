import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {spawnSync} from 'node:child_process';

const base = resolve(import.meta.dirname, '..');
function project(t) {
  const cwd = fs.mkdtempSync(join(tmpdir(), 'target app '));
  t.after(() => fs.rmSync(cwd, {force:true, recursive:true}));
  const write = (file, value) => fs.writeFileSync(join(cwd, file), value);
  const run = (tool, args, expected) => {
    const result = spawnSync(process.execPath, [join(base, 'scripts', tool), ...args], {cwd, encoding:'utf8', timeout:10000});
    assert.equal(result.status, expected, result.error?.message || result.stderr + result.stdout);
    return result;
  };
  return {write, run};
}

for (const name of ['ci', 'release-electron', 'release-tauri']) {
  test(name + ' rejects drift in the target workflow', t => {
    const {write, run} = project(t);
    const source = fs.readFileSync(join(base, 'templates/workflows', name + '.yml'), 'utf8');
    const args = ['build.yml', 'package-lock.json'];
    if (name !== 'ci') args.push('--' + name);
    write('package-lock.json', '{}');
    const check = (text, status) => {
      write('build.yml', text);
      return run('check-workflow.mjs', args, status).stderr;
    };
    check(source, 0);
    if (name === 'ci') {
      assert.match(check(source.replace('contents: read', 'contents: write'), 1), /read-only/);
      assert.match(check(source.replace('npm run build', 'echo ${{ secrets.KEY }}'), 1), /PR checks/);
      assert.match(check(source.replace('npm run build', 'node audit.mjs . || true'), 1), /exit status/);
    }
    assert.match(check(source.replace(/node-version: \d+/, 'node-version: latest'), 1), /pin Node/);
    assert.match(check(source.replace('cache: npm', 'cache: yarn'), 1), /align cache/);
    assert.match(check(source.replace('run: npm ci', 'run: npm install'), 1), /restore using/);
    assert.match(check(source.replace('run: npm ci', 'if: false\n        run: npm ci'), 1), /restore using/);
    if (name !== 'ci') {
      assert.match(check(source.replace('workflow_dispatch:', 'pull_request:'), 1), /release triggers/);
      assert.match(check(source.replace("tags: ['v*']", "branches: [main]"), 1), /release triggers/);
      assert.match(check(source.replace('ref_type', 'event_name'), 1), /require a tag/);
      check(source.replace('  workflow_dispatch:', ''), 0);
      for (const tags of ["['v1.*']","['v1.*','v2.*','!v2.*-beta']"])
        check(source.replace("['v*']",tags),0);
      for (const tags of ["['visit']","['v1.0']","['v*','!v*']","['v1.*','!v*']","['v1.*','v2.*','!v1.*','!v2.*']"])
        assert.match(check(source.replace("['v*']",tags),1),/release triggers/);
      for (const tags of ["['v1.2.3']","['v*','!v*','v2.*']","['v1.*','v2.*','!v1.*']"])
        check(source.replace("['v*']",tags),0);
      check(source.replace("['v*']","['v1.2.3-rc.1']"),name === 'release-tauri' ? 0 : 1);
      assert.match(check(source.replace("['v*']","['v[0-9]+.*']"),0),/review.*tag/i);
      for (const tags of ["['v1.*','vNext','!vNext']","['v1.*','vNext','!vN*']",
        "['v1.*','v2.0.0-rc.1','!v2.0.0-rc.1']"])
        check(source.replace("['v*']",tags),0);
      for (const tags of ["['vNext','!vNext']","['v1.*','vNext','!vNext','vNext']"])
        assert.match(check(source.replace("['v*']",tags),1),/release triggers/);
      for (const exclude of ['!vNext**','!vNext/test'])
        check(source.replace("['v*']",JSON.stringify(['v1.*','vNext/test',exclude])),0);
      assert.match(check(source.replace("['v*']","['v1.*','vNext/test','!vNext*']"),1),/release triggers/);
      const manual = source.replace(/  push:\s+tags: \['v\*'\]\s+workflow_dispatch:/,'  workflow_dispatch:');
      assert.notEqual(manual,source);
      check(manual,0);
      check(manual.replace(/on:\s+workflow_dispatch:/,'on: workflow_dispatch'),0);
      assert.match(check(manual.replace('ref_type','event_name'),1),/require a tag/);
      for (const tags of ["['*']","['v*','other']","['!v1.*']","[]"])
        assert.match(check(source.replace("['v*']",tags),1),/release triggers/);
      assert.match(check(manual.replace('workflow_dispatch:','{}'),1),/release triggers/);
      assert.match(check(source.replace('workflow_dispatch:', 'release:'), 1), /release triggers/);
      assert.match(check(source.replace('npm test','echo skip'), 1), /project tests/);
      assert.match(check(source.replace('cancel-in-progress: false','cancel-in-progress: true'), 1), /cancellation/);
      assert.match(check(source.replace('release-version.mjs resolve','echo skip'), 1), /resolve tag/);
      assert.match(check(source.replace('exit 1', 'exit 0'), 1), /require a tag/);
      assert.match(check(source.replace('release-version.mjs apply', 'echo skip'), 1), /apply the tag/);
      assert.match(check(source.replace('needs.validate.outputs.commit', 'github.ref'), 1), /validated commit/);
      assert.match(check(source.replace('queue: max', 'cancel-in-progress: true'), 1), /serialize/);
      assert.match(check(source.replace(/(draft|releaseDraft): true/, '$1: false'), 1), /creating a draft/);
      assert.match(check(source.replace('publish dist', 'publish other'), 1), /final step/);
    }
    if (name === 'release-tauri') {
      assert.match(check(source.replace('max-parallel: 1','max-parallel: 2'), 1), /feed writes/);
      assert.match(check(source.replace('uploadUpdaterJson: true','uploadUpdaterJson: false'), 1), /feed writes/);
      assert.match(check(source.replace('release-assets.mjs verify-draft', 'echo skip'), 1), /verify assets/);
      assert.match(check(source.replace('secrets.TAURI_SIGNING_PRIVATE_KEY ', 'secrets.OTHER '), 1), /from secrets/);
      for (const key of ['TAURI_SIGNING_PRIVATE_KEY', 'TAURI_SIGNING_PRIVATE_KEY_PASSWORD']) {
        const bad = check(source.replace('$' + '{{ secrets.' + key + ' }}', 'never-log-me'), 1);
        assert.match(bad, /from secrets/);
        assert.doesNotMatch(bad, /never-log-me/);
      }
    } else if (name === 'release-electron') {
      assert.match(check(source.replace('--publish never','--publish always'), 1), /electron-builder/);
      assert.match(check(source.replace('fail_on_unmatched_files: true','fail_on_unmatched_files: false'), 1), /matching files/);
    }
  });
}

test('workflow gate reads the target Yarn lock and rejects malformed inputs', t => {
  const {write, run} = project(t);
  const args = ['build.yml', 'yarn.lock'];
  write('build.yml', 'jobs: {build: {steps: [{uses: actions/setup-node@v7, with: {node-version: 24, cache: yarn}}, {run: yarn install --immutable}]}}');
  run('check-workflow.mjs', args, 2);
  write('yarn.lock', '# yarn lockfile v1');
  run('check-workflow.mjs', args, 1);
  write('yarn.lock', '__metadata:\n  version: 8');
  run('check-workflow.mjs', args, 0);
  write('build.yml', 'jobs: [');
  run('check-workflow.mjs', args, 2);
});

test('strict mode preserves incomplete status and separates confirmed findings from heuristics', t => {
  const {write, run} = project(t);
  const audit = (expected, ...flags) => JSON.parse(run('audit.mjs', ['.', '--ci-only', '--json', ...flags], expected).stdout);
  const configure = url => write('tauri.conf.json', JSON.stringify({plugins:{updater:{endpoints:[url]}}}));
  configure('http://example.org/');
  assert.equal(audit(0).blocking, undefined);
  assert.deepEqual(audit(3, '--strict').blocking.map(f => f.id), ['tauri-updater-https']);
  assert.equal(audit(2, '--strict', '--offline').blocking.length, 1);
  write('.desktop-policy.json', JSON.stringify({deviations:[{rule:'tauri-updater-https', reason:'test', revisitWhen:'release'}]}));
  assert.deepEqual(audit(0, '--strict').blocking, []);
  configure('https://example.org/');
  const report = audit(0, '--strict');
  assert.ok(report.ciFindings.some(f => f.id === 'tauri-updater-pubkey'));
  assert.deepEqual(report.blocking, []);
});
