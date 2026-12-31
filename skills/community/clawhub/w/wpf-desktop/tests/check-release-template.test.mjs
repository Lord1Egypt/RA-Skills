import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {load} from '../scripts/vendor/js-yaml.mjs';
import {checkReleaseTemplate} from '../scripts/check-release-template.mjs';

const tool = join(import.meta.dirname, '../scripts/check-project.mjs');
const template = readFileSync(join(import.meta.dirname, '../templates/ci-release.yml'), 'utf8');

test('release template rejects non-stable tags before signing', {skip:process.platform !== 'win32'}, () => {
  const tagCheck = load(template).jobs['build-release'].steps.find(step => step.name === 'Check tag');
  const r = spawnSync('pwsh',['-NoProfile','-Command',`
    $check = { ${tagCheck.run} }
    $env:TAG = 'v0.10.20'
    & $check
    foreach ($tag in @('1.2.3','V1.2.3','v1.2.3-rc.1','v1.02.3','v1.2.٣')) {
      $env:TAG = $tag
      try { & $check; throw 'Accepted invalid tag' } catch {
        if ($_.Exception.Message -notlike 'Expected a stable vX.Y.Z tag:*') { throw }
      }
    }
    exit 0
  `],{encoding:'utf8'});
  assert.equal(r.status,0,r.stderr);
});

test('PowerShell binds separate ZIP targets and workspace paths as expected', {skip:process.platform !== 'win32'}, () => {
  const result = spawnSync('pwsh', ['-NoProfile', '-Command', `
    $ErrorActionPreference = 'Stop'
    function Test-ReleaseBinding {
      [CmdletBinding()]param([string[]]$ZipTargets, [Parameter(Mandatory)][string]$AssetDirectory)
      if ([IO.Path]::GetFullPath($AssetDirectory, $PWD.Path) -ne (Join-Path $PWD 'release-assets')) { throw 'Wrong path' }
      $ZipTargets.Count
    }
    $env:GITHUB_WORKSPACE = $PWD.Path
    Test-ReleaseBinding -ZipTargets x64,x64-needs-dotnet10,arm64,arm64-needs-dotnet10 -AssetDirectory ./release-assets
    Test-ReleaseBinding -ZipTargets 'x64', "x64-needs-dotnet10", arm64, arm64-needs-dotnet10 -AssetDirectory $env:GITHUB_WORKSPACE/release-assets
    Test-ReleaseBinding -ZipTargets "x64,x64-needs-dotnet10,arm64,arm64-needs-dotnet10" -AssetDirectory "$env:GITHUB_WORKSPACE/release-assets"
  `], {encoding:'utf8'});
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(result.stdout.trim().split(/\s+/), ['4','4','1']);
});

test('package, Guard and Publish share argument boundaries and reject unknown parameters', () => {
  const workflow = load(template);
  const pack = workflow.jobs['build-release'].steps.find(step => step.id === 'package');
  const steps = [pack, ...workflow.jobs.release.steps.filter(step => step.run?.includes('publish-release.ps1'))];
  assert.equal(steps.length, 3);
  for (const step of steps) {
    const original = step.run;
    const check = (command, expected) => {
      assert.notEqual(command, original);
      step.run = command;
      const issues = checkReleaseTemplate(workflow);
      if (expected) assert.match(issues.join('\n'), expected, command);
      else assert.deepEqual(issues, [], command);
    };
    check(original.replace(/^[^\n]+/, '$& # -ZipTargets ignored -PortableOnly -Smoke:$false'));
    check(original.replace('-ZipTargets', '-ZipTargetz'), /ZipTargetz/);
    check(original.replace('-ZipTargets', '-Unknown x -ZipTargets'), /Unknown/);
    check(original.replace('-ZipTargets', '-tag y -ZipTargets'), /duplicate parameter/i);
    check(original.replace('-ZipTargets', '-ziptargets:'));
    check(original.replace('-AppName Xxx -Tag $env:TAG', '-Tag $env:TAG -AppName "Xxx"'));
    if (step === pack) {
      check(original.replace(' -Smoke ', ' -RequiredFiles "a # -ZipTargets",b -SmokeEnvironment @{Mode="test"} -Smoke '));
      check(original.replace('-RequireSigning:', '# -RequireSigning:'), /RequireSigning/);
      check(original.replace('-PublishRoot', '-PublishRot'), /PublishRot/);
    } else {
      for (const path of ['release-assets/.', '"$pwd/release-assets"', '$pWd/./release-assets/.',
        '"${{ github.workspace }}/release-assets"', '././release-assets//']) {
        check(original.replace('release-assets', path));
      }
      for (const path of ['/release-assets', '$pwd/../release-assets', 'Release-Assets', 'elsewhere/release-assets'])
        check(original.replace('release-assets', path), /AssetDirectory/);
    }
    step.run = original;
  }
});

test('PowerShell binds the package template parameters without executing its body', {skip:process.platform !== 'win32'}, () => {
  const result = spawnSync('pwsh', ['-NoProfile', '-Command', `
    $ErrorActionPreference = 'Stop'
    $paramBlock = [scriptblock]::Create((Get-Content -Raw -LiteralPath $env:SOURCE)).Ast.ParamBlock.Extent.Text
    $probe = [scriptblock]::Create($paramBlock + [Environment]::NewLine + '$ZipTargets.Count')
    & $probe -AppName Xxx -Tag v1.2.3 -PublishRoot test -ZipTargets x64,x64-needs-dotnet10,arm64,arm64-needs-dotnet10 # -ZipTargets ignored
    try { & $probe -AppName Xxx -Tag v1.2.3 -PublishRoot test -ZipTargetz x64; throw 'Accepted typo' }
    catch [System.Management.Automation.ParameterBindingException] { 'rejected' }
    foreach ($path in 'release-assets/.', "$pwd/release-assets") {
      if ([IO.Path]::GetFullPath($path, $PWD.Path).TrimEnd([IO.Path]::DirectorySeparatorChar) -ne (Join-Path $PWD 'release-assets')) { throw 'Wrong path' }
    }
  `], {encoding:'utf8', env:{...process.env, SOURCE:join(import.meta.dirname,'../templates/package-release.ps1.txt')}});
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(result.stdout.trim().split(/\s+/), ['4','rejected']);
});

test('full release template rejects missing verification and publication safeguards', t => {
  const cwd = mkdtempSync(join(tmpdir(), 'WPF project '));
  t.after(() => rmSync(cwd, {force: true, recursive: true}));
  mkdirSync(join(cwd, '.github/workflows'), {recursive: true});
  const file = '.github/workflows/ci.yml';
  function check(input, status, diagnostic, target = file) {
    writeFileSync(join(cwd, file), input);
    const result = spawnSync(process.execPath, [tool, '--release-template', target], {cwd, encoding: 'utf8', timeout: 10000});
    assert.equal(result.status, status, result.error?.message || result.stderr + result.stdout);
    if (diagnostic) assert.match(result.stderr, diagnostic);
  }
  check(template, 0);
  const targets = 'x64,x64-needs-dotnet10,arm64,arm64-needs-dotnet10';
  check(template.replaceAll(targets, `'x64', "x64-needs-dotnet10", arm64, arm64-needs-dotnet10`), 0);
  const directory = '-AssetDirectory release-assets';
  for (const path of ['./release-assets', '$env:GITHUB_WORKSPACE/release-assets', '"$Env:GITHUB_WORKSPACE/release-assets"', '$PWD/release-assets'])
    check(template.replaceAll(directory, '-AssetDirectory ' + path), 0);
  for (const phase of ['Guard', 'Publish']) {
    const mutate = (from, to) => template.split('\n').map(line =>
      line.includes('-Phase ' + phase) ? line.replace(from, to) : line).join('\n');
    for (const quote of ['"', "'"]) check(mutate(targets, quote + targets + quote), 1, /ZipTargets/);
    for (const bad of ['', '-AssetDirectory', '-AssetDirectory ""', '-AssetDirectory other', "-AssetDirectory '$env:GITHUB_WORKSPACE/release-assets'"])
      check(mutate(directory, bad), 1, /AssetDirectory/);
    check(mutate(directory, '-AssetDirectroy release-assets'), 1, /AssetDirectroy/);
    check(mutate(directory, directory + ' -Unknown dummy'), 1, /Unknown/);
  }
  check(template.replace(targets, '"' + targets + '"'), 1, /targets must agree/);
  check(template.replace('path: release-assets', 'path: elsewhere'), 1, /download artifacts/);
  check(template.replace(directory, directory + ' -assetdirectory other'), 1, /duplicate parameter/);
  check(template.replace('-ReleaseId $env:RELEASE_ID', '-ReleaseId:$Env:RELEASE_ID'), 0);
  check(template.replace('-ReleaseId $env:RELEASE_ID', '-ReleaseId "$env:RELEASE_ID"'), 0);
  const id = '-ReleaseId $env:RELEASE_ID';
  const reordered = template.replace(' ' + id, '').replace('-Phase Publish', '-Phase Publish -releaseid   ($env:RELEASE_ID)');
  check(reordered, 0);
  check(template.replace(id, '-ReleaseID   $env:RELEASE_ID  # uploaded draft'), 0);
  check(template.replace(' ' + id, '')
    .replace('-Phase Publish -AppName Xxx', '-AppName Xxx ' + id + ' -Phase Publish'), 0);
  check(template.replace('run: ./tools/publish-release.ps1 -Phase Publish', 'run: |\n          ./tools/publish-release.ps1 -Phase Publish')
    .replace(id, id + ' # -ReleaseId 999'), 0);
  check(template.replaceAll(' -ZipTargets x64,x64-needs-dotnet10,arm64,arm64-needs-dotnet10', '')
    .replace(' -Smoke ', ' ').replaceAll(' -StableChannel ', ' ')
    .replace(' -SettingsRelativePath "Xxx/settings.json"', ''), 0);
  check(template.replaceAll('Xxx', 'My.App').replaceAll('src/', 'desktop/'), 0, null, '.');
  check('jobs: [', 2, /ci.yml/);
  check('jobs: {}', 1, /test:/);
  for (const [from, to, issue] of [
    ['persist-credentials: false', 'persist-credentials: true', /persisted credentials/],
    ['-Smoke -RequireSigning:', '-Smoke:$false -RequireSigning:', /unpacked smoke/],
    ['-ZipTargets x64,', '-ZipTargets ', /targets must agree/],
    ['-StableChannel -MakeLatest', '-StableChannel:$false -MakeLatest', /stable version/],
    ['win-arm64 win-arm64 true', 'win-arm64 win-x64 true', /missing profile/],
    ['contents: read', 'contents: write', /read-only/],
    ['global-json-file: global.json', 'dotnet-version: 11.x', /global.json/],
    ['$v = $env:TAG.Substring(1)', '$v = "old"', /publish: inject/],
    ['/DAppVersion=$appVersion', '/DAppVersion=1.0.0', /installer: inject/],
    ['-SettingsRelativePath', '-WrongPath', /settings location/],
    ['if ($test.ExitCode)', 'if ($false)', /propagate failure/],
    ['$checksums -cnotcontains', '$checksums -contains', /hash both/],
    ['--minimum-expected-tests 1', '--minimum-expected-tests 0', /minimum-expected-tests/],
    ['run: dotnet test', 'continue-on-error: true\n        run: dotnet test', /continue-on-error/],
    ['./tools/test-release-smoke.ps1 -Executable', '# ./tools/test-release-smoke.ps1 -Executable', /test: smoke/],
    ['[build-release, verify-arm64]', '[build-release]', /needs:/],
    ['windows-11-arm', 'windows-latest', /native/],
    ['publish-arm64-needs-dotnet10', 'other', /application signing/],
    ["vars.AZURE_CLIENT_ID != '' && steps.installer.outputs.asset != ''", 'false', /installer signing/],
    ['-RequireSigning:', '-Disable:', /unexpected parameter -Disable/],
    ["-RequireSigning:($env:REQUIRE_SIGNING -eq 'true')", '', /RequireSigning/],
    ['subject-checksums: SHA256SUMS.txt', 'subject-checksums: other.txt', /attest final checksums/],
    ["if: github.event.repository.visibility == 'public' || vars.WPF_ATTEST_PRIVATE == 'true'", '', /build-release: provenance/],
    ["visibility == 'public'", "visibility != 'public'", /build-release: provenance/],
    ["vars.WPF_ATTEST_PRIVATE == 'true'", "vars.WPF_ATTEST_PRIVATE != 'false'", /build-release: provenance/],
    ['attestations: write', 'attestations: read', /attestations: write/],
    ['id-token: write', '', /id-token: write/],
    ['id-token: write', 'id-token: read', /id-token: write/],
    ['steps.package.outputs.files', 'steps.installer.outputs.asset', /upload package/],
    ['needs.build-release.outputs.artifact-id', 'github.run_id', /verify-arm64: reuse/],
    ['needs.build-release.outputs.commit', 'github.ref', /verify-arm64: reuse/],
    ['queue: max', 'cancel-in-progress: true', /serialize/],
    ['-Phase Guard', '-Phase Publish', /guard before draft/],
    ['draft: true', 'draft: false', /non-overwriting/],
    ...['body: replacement', 'body_path: notes.md', 'append_body: true', 'generate_release_notes: true',
      'BODY: replacement', 'Body_Path: notes.md', 'Append_Body: true', 'GENERATE_RELEASE_NOTES: true', 'Body Path: notes.md']
      .map(input => ['overwrite_files: false', 'overwrite_files: false\n          ' + input, /preserve draft body/]),
    ['WPF_RELEASE_NOTES_PREFIX:', 'UNUSED_PREFIX:', /fallback notes/],
    ['fail_on_unmatched_files: true', 'fail_on_unmatched_files: false', /matched assets/],
    ['steps.upload.outputs.id', 'github.run_id', /draft ID/],
    ...['', '-ReleaseId 999', '-ReleaseId $env:OTHER', '-ReleaseId 999 # -ReleaseId $env:RELEASE_ID',
      "-ReleaseId '$env:RELEASE_ID'", '-ReleaseId 999 -releaseid $env:RELEASE_ID',
      '-ReleaseId 999 -ReleaseId $env:RELEASE_ID', '-ReleaseId $env:RELEASE_ID; echo test',
      '-ReleaseId 999 -Example "-ReleaseId $env:RELEASE_ID"'].map(value => [id, value, /draft ID/]),
  ]) {
    assert.ok(template.includes(from), from);
    check(template.replace(from, to), 1, issue);
  }
});
