import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {load} from '../scripts/vendor/js-yaml.mjs';

const tool = join(import.meta.dirname, '../scripts/check-project.mjs');
const template = readFileSync(join(import.meta.dirname, '../templates/ci.yml'), 'utf8');

test('basic CI requires TRX results from this run with passing tests', {skip:process.platform !== 'win32'}, t => {
  const root = mkdtempSync(join(tmpdir(), 'CI reports '));
  t.after(() => rmSync(root, {recursive:true,force:true}));
  const step = load(template).jobs.build.steps.find(s => s.name === 'Test');
  const script = join(root,'test.ps1');
  writeFileSync(script, `
    $ErrorActionPreference = 'Stop'
    function Invoke-FixtureTest {
      $global:LASTEXITCODE = 0
      $null = [IO.Directory]::CreateDirectory($results)
      if ($env:CASE -eq 'missing') { return }
      $count = if ($env:CASE -eq 'empty') { 0 } else { 1 }
      $passed = if ($env:CASE -eq 'failed') { 0 } else { $count }
      '<TestRun><ResultSummary outcome="Completed"><Counters executed="{0}" passed="{1}"/></ResultSummary></TestRun>' -f $count,$passed |
        Set-Content -LiteralPath (Join-Path $results 'sample.trx')
    }
    ${step.run.replace('dotnet test', 'Invoke-FixtureTest')}
  `);
  for (const mode of ['valid','empty','missing','failed']) {
    const r = spawnSync('pwsh',['-NoProfile','-File',script],{cwd:root,encoding:'utf8',
      env:{...process.env,RUNNER_TEMP:root,CASE:mode}});
    assert.equal(r.status,mode === 'valid' ? 0 : 1,r.stdout + r.stderr);
    if (mode !== 'valid') assert.match(r.stderr,/No TRX reports|No passing test run/);
  }
});

test('WPF checks the supplied workflow and the default project path outside the installation', t => {
  const cwd = mkdtempSync(join(tmpdir(), 'WPF project '));
  t.after(() => rmSync(cwd, {force: true, recursive: true}));
  mkdirSync(join(cwd, '.github/workflows'), {recursive: true});
  const file = '.github/workflows/ci.yml';
  function check(input, status, diagnostic, target = file, ...options) {
    writeFileSync(join(cwd, file), input);
    const result = spawnSync(process.execPath, [tool, target, ...options], {cwd, encoding: 'utf8', timeout: 10000});
    assert.equal(result.status, status, result.error?.message || result.stderr + result.stdout);
    if (diagnostic) assert.match(result.stderr, diagnostic);
  }
  check(template, 0, null, '.', '--require-tests');
  const parsed = template.replace('App.slnx', 'My tools.sln').replace('  build:', '  verify-desktop:');
  check(parsed, 0);
  assert.doesNotMatch(template, /contents: write|id-token: write|New-LocalUser|arm64|azure\/|gh-release|publish-release|installer|--smoke/i);
  check('jobs: [', 2, /ci.yml/);
  check('jobs: {}', 1, /jobs mapping/);
  const basic = `on: push
jobs:
  compile:
    runs-on: windows-2025
    steps:
      - run: dotnet build Client.csproj
`;
  check(basic, 0);
  check(basic, 1, /no direct dotnet test/, file, '--require-tests');
  check(basic.replace('dotnet build', 'msbuild.exe'), 0);
  check(basic.replace('dotnet build', 'dotnet publish -r win-x64'), 0);
  check(basic.replace('dotnet build', 'dotnet test --project'), 0);
  check(basic.replace('dotnet build', 'dotnet msbuild -getProperty:TargetFramework'), 1, /no direct/);
  check(basic.replace('dotnet build', 'echo dotnet build'), 1, /no direct/);
  check(basic.replace('dotnet build', 'dotnet test --no-build'), 1, /no direct/);
  check(basic.replace('dotnet build', 'dotnet build || true #'), 1, /ignore failure/);
  check(template.replace('- name: Test', '- name: Test\n        continue-on-error: true'), 1, /ignore failure/);
  check(template.replace('--logger trx', '--minimum-expected-tests 0'), 1, /positive/);
  check(template.replace('dotnet test', 'dotnet test --list-tests'), 1, /no direct dotnet test/, file, '--require-tests');
  check(basic + '      - uses: actions/upload-artifact@v7\n', 1, /missing path/);
  const release = basic + `  verify:
    runs-on: windows-latest
    needs: compile
    steps:
      - run: dotnet test --no-build
  deliver:
    runs-on: ubuntu-latest
    needs: verify
    permissions:
      contents: write
    steps:
      - run: gh release create v1.2.3
`;
  check(release, 0);
  const linked = release.replace('    needs: compile', `    needs: compile
    outputs:
      bundle: \${{ steps.store.outputs.artifact-id }}`).replace('  deliver:', `      - uses: actions/upload-artifact@v7
        id: store
        with:
          path: out
  deliver:`).replace('      - run: gh release', `      - uses: actions/download-artifact@v8
        with:
          artifact-ids: \${{ needs.verify.outputs.bundle }}
      - run: gh release`);
  check(linked, 0);
  check(linked.replace('outputs.bundle', 'outputs.missing'), 1, /missing upstream/);
  check(linked.replace('store.outputs.artifact-id', 'store.outputs.artifact-url'), 1, /invalid upstream/);
  check(linked.replace('id: store','id: other'), 1, /invalid upstream/);
  check(linked.replace('run: gh release create v1.2.3', 'uses: softprops/action-gh-release@v3\n        with:\n          files: dist/*\n          fail_on_unmatched_files: false'), 1, /unmatched files/);
  check(release.replace('needs: verify', 'needs: verify\n    if: always()'), 1, /bypass/);
  check(release.replace('needs: compile', '').replace('test --no-build', 'test'), 1, /follow a build/);
  check(release.replace('needs: verify', 'needs: compile').replace('test --no-build', 'test --list-tests'), 1, /no direct dotnet test/, file, '--require-tests');
  check(release.replace('needs: verify', 'needs: compile'), 1, /follow tests/);
  check(release.replace('needs: compile', 'needs: missing'), 1, /unknown dependency/);
  check(release.replace('needs: verify', ''), 1, /follow a build/);
  check(release.replace('contents: write', 'contents: read'), 1, /contents write/);
  check(release.replace('run: gh release create v1.2.3', 'uses: softprops/action-gh-release@v3'), 0);
});
