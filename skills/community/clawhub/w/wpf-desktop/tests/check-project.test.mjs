import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const tool = join(import.meta.dirname, '../scripts/check-project.mjs');
const template = readFileSync(join(import.meta.dirname, '../templates/ci.yml'), 'utf8');

test('WPF checks the supplied workflow and the default project path outside the installation', t => {
  const cwd = mkdtempSync(join(tmpdir(), 'WPF project '));
  t.after(() => rmSync(cwd, {force: true, recursive: true}));
  mkdirSync(join(cwd, '.github/workflows'), {recursive: true});
  const file = '.github/workflows/ci.yml';
  function check(input, status, diagnostic, target = file) {
    writeFileSync(join(cwd, file), input);
    const result = spawnSync(process.execPath, [tool, target], {cwd, encoding: 'utf8', timeout: 10000});
    assert.equal(result.status, status, result.error?.message || result.stderr + result.stdout);
    if (diagnostic) assert.match(result.stderr, diagnostic);
  }
  check(template, 0);
  check(template.replaceAll('Xxx', 'My.App').replaceAll('src/', 'desktop/'), 0, null, '.');
  check('jobs: [', 2, /ci.yml/);
  check('jobs: {}', 1, /test:/);
  for (const [from, to, issue] of [
    ['contents: read', 'contents: write', /read-only/],
    ['global-json-file: global.json', 'dotnet-version: 11.x', /global.json/],
    ['$v = $env:TAG.Substring(1)', '$v = "old"', /publish: inject/],
    ['/DAppVersion=$appVersion', '/DAppVersion=1.0.0', /installer: inject/],
    ['if ($test.ExitCode)', 'if ($false)', /propagate failure/],
    ['$checksums -cnotcontains', '$checksums -contains', /hash both/],
    ['--minimum-expected-tests 1', '--minimum-expected-tests 0', /minimum-expected-tests/],
    ['run: dotnet test', 'continue-on-error: true\n        run: dotnet test', /continue-on-error/],
    ['./tools/test-release-smoke.ps1 -Executable', '# ./tools/test-release-smoke.ps1 -Executable', /test: smoke/],
    ['[build-release, verify-arm64]', '[build-release]', /needs:/],
    ['windows-11-arm', 'windows-latest', /native/],
    ['publish-arm64-needs-dotnet10', 'other', /application signing/],
    ["vars.AZURE_CLIENT_ID != '' && steps.installer.outputs.asset != ''", 'false', /installer signing/],
    ['-RequireSigning:', '-Disable:', /RequireSigning/],
    ['steps.package.outputs.files', 'steps.installer.outputs.asset', /upload package/],
    ['needs.build-release.outputs.artifact-id', 'github.run_id', /verify-arm64: reuse/],
    ['needs.build-release.outputs.commit', 'github.ref', /verify-arm64: reuse/],
    ['queue: max', 'cancel-in-progress: true', /serialize/],
    ['-Phase Guard', '-Phase Publish', /guard before draft/],
    ['draft: true', 'draft: false', /non-overwriting/],
    ['fail_on_unmatched_files: true', 'fail_on_unmatched_files: false', /matched assets/],
    ['steps.upload.outputs.id', 'github.run_id', /draft ID/],
  ]) {
    assert.ok(template.includes(from), from);
    check(template.replace(from, to), 1, issue);
  }
});
