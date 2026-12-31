import {dotnetProject} from './dotnet.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {stripVTControlCharacters} from 'node:util';
import {sourcePath} from './source.mjs';

import {load} from '../scripts/vendor/js-yaml.mjs';
const skill = path.resolve(import.meta.dirname, '..');
const workflow = load(fs.readFileSync(path.join(skill,'templates/ci-release.yml'),'utf8'));
const normalizePwshOutput = (text) => stripVTControlCharacters(text).replace(/[ \t]*\r?\n[ \t]*\|[ \t]+/g, ' ');

test('installed smoke accepts custom paths without overwriting settings', {skip: process.platform !== 'win32'}, t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'wpf settings '));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const template = fs.readFileSync(path.join(skill, 'templates/test-installed-release.ps1.txt'), 'utf8');
  const setup = template.slice(template.indexOf('$base ='), template.indexOf('$flags ='));
  assert.match(setup, /CreateNew/);
  const run = relative => spawnSync('pwsh', ['-NoProfile', '-Command', [
    "$ErrorActionPreference = 'Stop'",
    "[void][scriptblock]::Create((Get-Content -Raw -LiteralPath $env:SOURCE))",
    '$ExecutableName = "Sample.exe"',
    '$SettingsRelativePath = $env:RELATIVE',
    '$env:APPDATA = $env:LOCALAPPDATA = $env:FIXTURE',
    '$SettingsSentinel = "{}"',
    setup,
  ].join('\n')], {encoding:'utf8', env:{...process.env, FIXTURE:root, RELATIVE:relative,
    SOURCE:path.join(skill,'templates/test-installed-release.ps1.txt')}});
  assert.equal(run('').status, 0);
  assert.equal(fs.readFileSync(path.join(root,'Sample/settings.json'),'utf8'), '{}');
  const name = 'Example App/preferences.cfg';
  const result = run(name);
  assert.equal(result.status, 0, result.stderr);
  const file = path.join(root,name);
  assert.equal(fs.readFileSync(file,'utf8'), '{}');
  fs.writeFileSync(file, 'existing');
  assert.notEqual(run(name).status, 0);
  assert.equal(fs.readFileSync(file,'utf8'), 'existing');
  assert.match(run('../' + path.basename(root) + '-outside/preferences.cfg').stderr, /Expected a settings file/);
});

test('loaded profile repair uses actual process token and settings hashes reject mutations', {skip: process.platform !== 'win32'}, () => {
  const template = path.join(skill, 'templates/test-installed-release.ps1.txt');
  const check = spawnSync('pwsh', ['-NoProfile', '-Command', [
    "$ErrorActionPreference = 'Stop'",
    '$source = Get-Content -LiteralPath $env:SOURCE -Raw',
    '$ast = [System.Management.Automation.Language.Parser]::ParseInput($source,[ref]$null,[ref]$null)',
    '$profile = $ast.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq "Initialize-LoadedProfileEnvironment"},$true)',
    '. ([scriptblock]::Create($profile.Extent.Text))',
    '$id = [Security.Principal.WindowsIdentity]::GetCurrent()',
    '$expected = (Get-ItemProperty "HKLM:/SOFTWARE/Microsoft/Windows NT/CurrentVersion/ProfileList/$($id.User.Value)").ProfileImagePath',
    'foreach ($key in "USERPROFILE","APPDATA","LOCALAPPDATA","TEMP","TMP") { [Environment]::SetEnvironmentVariable($key,"C:/not-the-test-user","Process") }',
    'Initialize-LoadedProfileEnvironment',
    'if ($env:USERPROFILE -ne $expected -or !$env:APPDATA.StartsWith($expected,[StringComparison]::OrdinalIgnoreCase) -or !$env:LOCALAPPDATA.StartsWith($expected,[StringComparison]::OrdinalIgnoreCase) -or $env:TEMP -ne (Join-Path $env:LOCALAPPDATA "Temp") -or $env:TEMP -ne $env:TMP) { throw "Profile recovery failed" }',
    '$hashGuard = $ast.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq "Assert-SettingsPreserved"},$true)',
    '. ([scriptblock]::Create($hashGuard.Extent.Text))',
    '$sentinel = [IO.Path]::GetTempFileName()',
    'try { [IO.File]::WriteAllText($sentinel,"synthetic preferences"); $sentinelHash = (Get-FileHash -LiteralPath $sentinel).Hash; Assert-SettingsPreserved "Install"; [IO.File]::AppendAllText($sentinel," changed"); try { Assert-SettingsPreserved "Smoke"; throw "Accepted changed data" } catch { if ($_.Exception.Message -notlike "*changed the settings sentinel*") { throw } } } finally { Remove-Item -LiteralPath $sentinel }',
  ].join('\n')], {encoding:'utf8', env:{...process.env, SOURCE:template}});
  assert.equal(check.status, 0, check.stderr + check.stdout);
});

test('normalizePwshOutput unwraps 80-column ConciseView errors with ANSI escapes', () => {
  const wrapped =
    '\x1B[31;1mException: \x1B[0m/tmp/wpf-publish-S48piJ/publish-release.ps1:55\x1B[0m\n' +
    '\x1B[31;1m\x1B[0m\x1B[36;1mLine |\x1B[0m\n' +
    '\x1B[31;1m\x1B[0m\x1B[36;1m\x1B[36;1m  55 | \x1B[0m         \x1B[36;1mthrow "Release manifest does not describe the packaged assets\x1B[0m …\x1B[0m\n' +
    '\x1B[31;1m\x1B[0m\x1B[36;1m\x1B[36;1m\x1B[0m\x1B[36;1m\x1B[0m\x1B[36;1m     | \x1B[31;1m         ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~\x1B[0m\n' +
    '\x1B[31;1m\x1B[0m\x1B[36;1m\x1B[36;1m\x1B[0m\x1B[36;1m\x1B[0m\x1B[36;1m\x1B[31;1m\x1B[31;1m\x1B[36;1m     | \x1B[31;1mRelease manifest does not describe the packaged assets with LF line\x1B[0m\n' +
    '\x1B[31;1m\x1B[0m\x1B[36;1m\x1B[36;1m\x1B[0m\x1B[36;1m\x1B[0m\x1B[36;1m\x1B[31;1m\x1B[31;1m\x1B[36;1m\x1B[31;1m\x1B[36;1m     | \x1B[31;1mendings: /tmp/wpf-publish-S48piJ/assets\x1B[0m\n';
  assert.doesNotMatch(wrapped, /LF line endings/);
  assert.match(normalizePwshOutput(wrapped), /Release manifest does not describe the packaged assets with LF line endings: \/tmp\/wpf-publish-S48piJ\/assets/);
});

function plan(tag = 'v1.2.3', version = '1.2.3') {
  return {tag, version, executable:'Xxx.exe', installer:'Xxx-' + tag + '-setup.exe',
    packages:['x64','arm64'].flatMap(arch => ['', '-needs-dotnet10'].map(variant => ({
      arch, variant, directory:'publish-' + arch + variant, name:'Xxx-' + tag + '-win-' + arch + variant + '.zip'
    })))};
}
function copyReader(root) {
  fs.copyFileSync(path.join(skill,'templates/read-release-plan.ps1.txt'),path.join(root,'read-release-plan.ps1'));
}

test('release plans reject unsafe names and ambiguous variants before packaging', {skip:process.platform !== 'win32'}, t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'wpf-plan-'));
  t.after(() => fs.rmSync(root,{recursive:true,force:true}));
  copyReader(root);
  const check = (data, tag = data.tag) => {
    fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify(data));
    return spawnSync('pwsh',['-NoProfile','-File','read-release-plan.ps1','-Plan','plan.json','-Tag',tag],{cwd:root,encoding:'utf8'});
  };
  const example = JSON.parse(fs.readFileSync(path.join(skill,'references/release-plan.json'),'utf8'));
  assert.equal(check(example).status,0);
  const custom = plan('preview/2026.12-rc.2','2026.12.0.4');
  custom.installer = 'Setup.msi';
  for (const p of custom.packages) p.name = p.directory + '.zip';
  assert.equal(check(custom).status,0);
  assert.notEqual(check(custom,'other').status,0);
  for (const installer of ['../outside.exe', 'bad\\nname.exe', 'CON.exe', 'sha256sums.TXT', custom.packages[0].name]) {
    assert.notEqual(check({...custom,installer}).status,0,installer);
  }
  custom.packages[1].variant = '';
  assert.match(check(custom).stderr,/Ambiguous/);
});

function installerFixture(t, installer, swap = false) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'wpf-installer-'));
  t.after(() => fs.rmSync(root,{recursive:true,force:true}));
  copyReader(root);
  fs.copyFileSync(path.join(skill,'templates/package-release.ps1.txt'),path.join(root,'package-release.ps1'));
  const input = path.join(root,'input.EXE');
  const original = fs.readFileSync(process.env.ComSpec);
  fs.writeFileSync(input,original);
  const result = spawnSync('pwsh',['-NoProfile','-Command',[
    "$ErrorActionPreference = 'Stop'",
    "$version = (Get-Item ./input.EXE).VersionInfo.ProductVersion",
    "@{tag='v1';version=$version;installer=$env:ASSET;packages=@()} | ConvertTo-Json | Set-Content plan.json",
    // Replace the source after reading its version, without relying on timing.
    swap ? "Set-PSBreakpoint -Script ./package-release.ps1 -Variable productVersion -Mode Read -Action { Set-Content ./input.EXE 'replaced' } | Out-Null" : '',
    './package-release.ps1 -Plan plan.json -Tag v1 -Installer ./input.EXE -PublishRoot . -OutputDirectory out',
  ].join('\n')],{cwd:root,encoding:'utf8',env:{...process.env,ASSET:installer,GITHUB_OUTPUT:''}});
  return {result,input,original,out:path.join(root,'out')};
}

test('WPF installer packaging keeps the validated bytes when the source changes', {skip:process.platform !== 'win32'}, t => {
  const {result,input,original,out} = installerFixture(t,'Setup.exe',true);
  assert.equal(result.status,0,result.stdout + result.stderr);
  assert.equal(fs.readFileSync(input,'utf8').trim(),'replaced');
  assert.deepEqual(fs.readdirSync(out).sort(),['SHA256SUMS.txt','Setup.exe']);
  const digest = createHash('sha256').update(original).digest('hex');
  assert.equal(createHash('sha256').update(fs.readFileSync(path.join(out,'Setup.exe'))).digest('hex'),digest);
  assert.equal(fs.readFileSync(path.join(out,'SHA256SUMS.txt'),'utf8'),digest+'  Setup.exe\n');
});

test('WPF installer packaging rejects an EXE labeled as MSI', {skip:process.platform !== 'win32'}, t => {
  const {result,out} = installerFixture(t,'Setup.msi');
  assert.notEqual(result.status,0);
  assert.match(normalizePwshOutput(result.stderr),/Installer extension/);
  assert.equal(fs.existsSync(out),false);
});

test('WPF installer-only MSI checks the actual ProductVersion without installing', {skip:process.platform !== 'win32'}, t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'wpf-msi-package-'));
  t.after(() => fs.rmSync(root,{recursive:true,force:true}));
  copyReader(root);
  fs.copyFileSync(path.join(skill,'templates/package-release.ps1.txt'),path.join(root,'package-release.ps1'));
  const fixture = path.join(root,'actual.msi');
  const create = spawnSync('pwsh',['-NoProfile','-Command', [
    "$ErrorActionPreference = 'Stop'",
    '$wi = New-Object -ComObject WindowsInstaller.Installer',
    '$db = $wi.OpenDatabase($env:FIXTURE, 3)',
    "$view = $db.OpenView('CREATE TABLE `Property` (`Property` CHAR(72) NOT NULL, `Value` CHAR(0) PRIMARY KEY `Property`)')",
    '$view.Execute(); $view.Close(); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($view)',
    "$view = $db.OpenView('INSERT INTO `Property` (`Property`, `Value`) VALUES (''ProductVersion'', ''1.2.3'')')",
    '$view.Execute(); $view.Close(); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($view)',
    '$db.Commit(); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($db)',
    '[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($wi)',
  ].join('\n')],{encoding:'utf8',env:{...process.env,FIXTURE:fixture}});
  assert.equal(create.status,0,create.stdout + create.stderr);
  const run = (version, dir, installer = 'Setup.msi') => {
    fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify({tag:'v'+version,version,installer,packages:[]}));
    return spawnSync('pwsh',['-NoProfile','-File','package-release.ps1','-Plan','plan.json','-Tag','v'+version,
      '-Installer',fixture,'-PublishRoot','.','-OutputDirectory',dir],{cwd:root,encoding:'utf8'});
  };
  const mislabeled = run('1.2.3','mislabeled','Setup.exe');
  assert.notEqual(mislabeled.status,0);
  assert.match(normalizePwshOutput(mislabeled.stderr),/Installer extension/);
  assert.equal(fs.existsSync(path.join(root,'mislabeled')),false);
  const wrong = run('1.2.4','wrong');
  assert.notEqual(wrong.status,0,'An older MSI was packaged under a newer tag');
  assert.match(normalizePwshOutput(wrong.stdout + wrong.stderr),/Expected product version 1\.2\.4[\s\S]*1\.2\.3/);
  assert.deepEqual(fs.readdirSync(path.join(root,'wrong')),[]);
  const correct = run('1.2.3','correct');
  assert.equal(correct.status,0,correct.stdout + correct.stderr);
  assert.deepEqual(fs.readFileSync(path.join(root,'correct/Setup.msi')),fs.readFileSync(fixture));
  assert.equal(fs.readFileSync(path.join(root,'correct/SHA256SUMS.txt'),'utf8').trim().split('\n').length,1);
});

test('WPF publication validates the artifact, draft, latest and public assets', {
  skip: process.platform !== 'win32' && spawnSync('pwsh', ['-NoProfile', '-Command', 'exit']).error?.code === 'ENOENT',
}, () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'wpf-publish-'));
  try {
    copyReader(root);
    fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify(plan()));
    const tag = 'v1.2.3';
    const commit = 'a'.repeat(40);
    const directory = path.join(root, 'assets');
    const manifest = path.join(directory, 'SHA256SUMS.txt');
    const mutation = path.join(root, 'published.txt');
    fs.mkdirSync(directory);
    const files = ['setup.exe', 'win-x64.zip', 'win-x64-needs-dotnet10.zip', 'win-arm64.zip', 'win-arm64-needs-dotnet10.zip']
      .map(suffix => `Xxx-${tag}-${suffix}`);
    const digest = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
    for (const file of files) fs.writeFileSync(path.join(directory, file), file);
    const sums = files.map(file => `${digest(path.join(directory, file))}  ${file}\n`).join('');
    fs.writeFileSync(manifest, sums);
    fs.copyFileSync(path.join(skill, 'templates/publish-release.ps1.txt'), path.join(root, 'publish-release.ps1'));
    fs.writeFileSync(path.join(root, 'remote.json'), JSON.stringify({
      sha: commit,
      assets: [...files, 'SHA256SUMS.txt'].map(name => ({
        name, state: 'uploaded', digest: 'sha256:' + digest(path.join(directory, name)),
      })),
    }));
    fs.writeFileSync(path.join(root, 'test.ps1'), String.raw`
param([string]$Phase)
$fixture = Get-Content -LiteralPath "$PSScriptRoot/remote.json" -Raw | ConvertFrom-Json
$remoteDraft = @{ id = 42; tag_name = 'v1.2.3'; draft = $true; prerelease = $false }
$manual = "  人工说明" + [char]13 + [char]10 + '## Notes $1  '
$generated = "安装说明" + [char]10 + [char]10 + 'Changes "quoted"'
switch ($env:CASE) {
    'notes-manual' { $remoteDraft.body = $manual }
    'notes-retry' { $remoteDraft.body = $generated }
    'notes-empty' { $remoteDraft.body = '  ' }
    'notes-new' { $remoteDraft.body = $null }
}
function gh {
    $global:LASTEXITCODE = 0
    switch ($args[1]) {
        'repos/demo/Wpf/commits/refs%2Ftags%2Fv1.2.3' {
            $sha = if ($env:CASE -eq 'moved') { 'b' * 40 } else { $fixture.sha }
            @{ sha = $sha } | ConvertTo-Json -Compress
        }
        'repos/demo/Wpf/releases?per_page=100' {
            switch ($env:CASE) {
                'api' { $global:LASTEXITCODE = 1 }
                'published' { '[[{"id":42,"tag_name":"v1.2.3","draft":false,"prerelease":false}]]' }
                'stable-ok' { '[[{"id":43,"tag_name":"v1.2.2","draft":false,"prerelease":false}]]' }
                'stable-older' { '[[{"id":43,"tag_name":"v2.0.0","draft":false,"prerelease":false}]]' }
                'older' { '[[],[{"id":43,"tag_name":"v2.0.0","draft":false,"prerelease":false}]]' }
                default { '[[],[{"id":42,"tag_name":"v1.2.3","draft":true,"prerelease":false}]]' }
            }
        }
        'repos/demo/Wpf/releases/generate-notes' {
            if ($env:CASE -notin 'notes-new','notes-empty','notes-late','notes-error' -or
                $args -notcontains 'POST' -or $args -notcontains 'tag_name=v1.2.3' -or
                $args -notcontains "target_commitish=$($fixture.sha)") { throw 'Unexpected notes generation' }
            if ($env:CASE -eq 'notes-error') { $global:LASTEXITCODE = 1; return }
            if ($env:CASE -eq 'notes-late') { $remoteDraft.body = $manual }
            @{body='Changes "quoted"'} | ConvertTo-Json -Compress
        }
        'repos/demo/Wpf/releases/42' {
            if ($args -contains 'PATCH') {
                $latest = if ($env:CASE -in 'wrong-latest','promote','stable-ok') { 'true' } else { 'false' }
                if ($env:CASE -in 'notes-new','notes-empty') {
                    $request = $input | ConvertFrom-Json
                    if ($args -notcontains '--input' -or $request.draft -ne $false -or
                        $request.make_latest -cne $latest -or $request.body -cne $generated) { throw 'Incorrect fallback notes' }
                    $remoteDraft.body = $request.body
                } elseif (($args -join ' ') -cne "api repos/demo/Wpf/releases/42 --method PATCH -F draft=false -f make_latest=$latest") {
                    throw 'Incorrect publish request or unexpected draft body write'
                }
                if ($env:CASE -in 'notes-manual','notes-late' -and $remoteDraft.body -cne $manual) { throw 'Lost manual notes' }
                if ($env:CASE -eq 'notes-retry' -and $remoteDraft.body -cne $generated) { throw 'Duplicated notes' }
                New-Item -ItemType File -Path "$PSScriptRoot/published.txt" -Force | Out-Null
                $remoteDraft.draft = $false
                $remoteDraft | ConvertTo-Json -Compress
            } else {
                if ($env:CASE -eq 'wrong-draft') { $remoteDraft.tag_name = 'v1.2.4' }
                $remoteDraft | ConvertTo-Json -Compress
            }
        }
        'repos/demo/Wpf/releases/42/assets?per_page=100' {
            $assets = @($fixture.assets)
            if ($env:CASE -eq 'wrong-digest') { $assets[0].digest = 'sha256:' + ('0' * 64) }
            if ($env:CASE -eq 'missing-asset') { $assets = @($assets | Select-Object -Skip 1) }
            if ($env:CASE -eq 'extra-asset') { $assets += @{ name = 'extra.zip' } }
            '[[' + (($assets | ForEach-Object { ConvertTo-Json -InputObject $_ -Compress }) -join ',') + ']]'
        }
        'repos/demo/Wpf/releases/latest' {
            if ($env:CASE -eq 'wrong-latest' -or ($env:CASE -eq 'stable-ok' -and !(Test-Path "$PSScriptRoot/published.txt"))) { '{"id":40,"tag_name":"v1.2.2"}' }
            else { '{"id":42,"tag_name":"v1.2.3"}' }
        }
        'download' {
            $destination = $args[6]
            Copy-Item "$PSScriptRoot/assets/*" -Destination $destination
            if ($env:CASE -in 'wrong-download', 'changed-download-with-manifest') {
                $installer = Join-Path $destination 'Xxx-v1.2.3-setup.exe'
                [IO.File]::AppendAllText($installer, 'changed')
                if ($env:CASE -eq 'changed-download-with-manifest') {
                    $manifest = Join-Path $destination 'SHA256SUMS.txt'
                    $hash = (Get-FileHash -LiteralPath $installer).Hash.ToLowerInvariant()
                    $rows = Get-Content -LiteralPath $manifest
                    $rows[0] = "$hash  Xxx-v1.2.3-setup.exe"
                    [IO.File]::WriteAllText($manifest, ($rows -join [char]10) + [char]10)
                }
            }
        }
        default { throw "Unexpected gh command: $args" }
    }
}
$options = @{ Phase = $Phase; Plan = 'plan.json'; Tag = 'v1.2.3'; Commit = $fixture.sha; AssetDirectory = "$PSScriptRoot/assets" }
if ($env:CASE -eq 'preview') {
    $options.Prerelease = $true
    $remoteDraft.prerelease = $true
}
if ($Phase -ne 'Guard') { $options.ReleaseId = '42' }
if ($env:CASE -in 'wrong-latest','older','promote') { $options.MakeLatest = $true }
if ($env:CASE -like 'stable-*') { $options.StableChannel = $true; $options.MakeLatest = $true }
if ($env:CASE -eq 'portable') { $options.Plan = 'single.json' }
if ($env:CASE -eq 'conventional') {
    $options.Remove('Plan')
    $options.AppName = 'Xxx'
}
& "$PSScriptRoot/publish-release.ps1" @options
`);
    const run = (phase, mode, expected, published = false) => {
      fs.rmSync(mutation, {force: true});
      const env = {...process.env, GITHUB_REPOSITORY: 'demo/Wpf', CASE: mode,
        WPF_RELEASE_NOTES_PREFIX: mode.startsWith('notes-') ? '安装说明\n' : ''};

      const result = spawnSync('pwsh', ['-NoProfile', '-File', path.join(root, 'test.ps1'), phase], {cwd:root, env, encoding: 'utf8'});
      const output = normalizePwshOutput(result.stdout + result.stderr);
      assert.equal(result.status, expected ? 1 : 0, output);
      if (expected) assert.match(output, expected);
      assert.equal(fs.existsSync(mutation), published, output);
    };
    run('Guard', 'valid');
    run('Guard', 'moved', /no longer points/);
    run('Guard', 'api', /GitHub API failed/);
    run('Guard', 'published', /already public/);
    run('Guard', 'older', /newer stable version/);
    run('Publish', 'stable-older', /newer stable version/);
    run('Publish', 'stable-ok', null, true);
    fs.writeFileSync(manifest, sums.replaceAll('\n', '\r\n'));
    run('Guard', 'valid', /LF line endings/);
    fs.writeFileSync(manifest, sums);
    run('Publish', 'wrong-draft', /unpublished draft/);
    run('Publish', 'missing-asset', /Draft asset inventory/);
    run('Publish', 'extra-asset', /Draft asset inventory/);
    run('Publish', 'wrong-digest', /Draft asset differs/);
    run('Publish', 'wrong-latest', /Latest does not point/, true);
    run('Publish', 'wrong-download', /manifest does not describe/, true);
    run('Publish', 'changed-download-with-manifest', /Published asset differs from the verified draft/, true);
    run('VerifyDraft', 'valid');
    run('VerifyDraft', 'notes-empty');
    for (const mode of ['notes-new', 'notes-empty', 'notes-manual', 'notes-late', 'notes-retry'])
      run('Publish', mode, null, true);
    run('Publish', 'notes-error', /GitHub API failed/);
    run('VerifyDraft', 'conventional');
    run('Publish', 'preview', null, true);
    run('Publish', 'valid', null, true);
    run('Publish', 'promote', null, true);
    const single = plan();
    delete single.installer;
    single.packages.length = 1;
    fs.writeFileSync(path.join(root,'single.json'),JSON.stringify(single));
    run('Guard', 'portable', /asset inventory/);
    for (const file of files.filter(file => file !== files[1])) fs.unlinkSync(path.join(directory, file));
    fs.writeFileSync(manifest, sums.split('\n')[1] + '\n');
    run('Guard', 'portable');
    fs.writeFileSync(path.join(directory,files[1]),'');
    run('Guard', 'portable', /Empty release file/);
  } finally {
    fs.rmSync(root, {recursive: true, force: true});
  }
});

test('WPF build checker evaluates project profiles and rejects inconsistent labels and outputs', {skip: process.platform !== 'win32'}, () => {
  const root = dotnetProject('wpf-profile-');
  const run = (script, overrides = {}) => spawnSync('pwsh', ['-NoProfile', '-File', path.join(root, script)], {
    cwd: root, encoding: 'utf8', timeout: 30000, env: {...process.env, TAG: 'v1.2.3', ...overrides},
  });

  assert.match(JSON.parse(fs.readFileSync(path.join(root, 'global.json'), 'utf8')).sdk.version, /^10\./);
  try {
    const app = path.join(root, 'src/Xxx.App');
    const profiles = path.join(app, 'Properties/PublishProfiles');
    fs.mkdirSync(profiles, {recursive: true});
    const project = path.join(app, 'Xxx.App.csproj');
    const writeProject = (tfm) => fs.writeFileSync(project,
      `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>${tfm}</TargetFramework><UseWPF>true</UseWPF></PropertyGroup></Project>`);
    writeProject('net10.0-windows');
    const writeProfile = (name, rid, selfContained, output = name) => fs.writeFileSync(path.join(profiles, `${name}.pubxml`),
      `<Project><PropertyGroup><RuntimeIdentifier>${rid}</RuntimeIdentifier><SelfContained>${selfContained}</SelfContained><PublishDir>out/${output}/</PublishDir></PropertyGroup></Project>`);
    const single = 'Office build';
    writeProfile(single, 'win-x64', false);
    writeProfile('win-x64', 'win-x64', false);
    const check = () => spawnSync('pwsh', ['-NoProfile', '-File', path.join(skill, 'scripts/check-build.ps1'), project, '-Profiles',
      ...(fs.existsSync(path.join(root,'plan.json')) ? ['-Plan','plan.json'] : [])],
      {cwd: root, encoding: 'utf8', timeout: 30000});
    const standalone = check();
    const strict = () => spawnSync('pwsh',['-NoProfile','-File',path.join(skill,'scripts/check-build.ps1'),project,'-ReleaseTemplate'],
      {cwd:root,encoding:'utf8',timeout:30000});
    assert.notEqual(strict().status,0);
    assert.equal(standalone.status, 0, standalone.stderr);
    assert.match(standalone.stdout, /Office build -> .*out[\\/]Office build/);
    fs.unlinkSync(path.join(profiles, single + '.pubxml'));
    for (const rid of ['win-x64', 'win-arm64']) {
      writeProfile(rid, rid, true, rid.replace('win-', 'publish-'));
      writeProfile(`${rid}-needs-dotnet10`, rid, false, rid.replace('win-', 'publish-') + '-needs-dotnet10');
    }
    writeProfile('win-arm64', 'win-x64', true, 'publish-arm64');
    assert.match(normalizePwshOutput(check().stderr), /requires RuntimeIdentifier=win-arm64/);
    writeProfile('win-arm64', 'win-arm64', false, 'publish-arm64');
    assert.match(normalizePwshOutput(check().stderr), /requires SelfContained=True/);
    writeProfile('win-arm64', 'win-arm64', true, 'publish-arm64');
    const full = strict();
    assert.equal(full.status,0,full.stderr);
    fs.writeFileSync(path.join(root,'plan.json'), JSON.stringify({packages:[
      {profile:'win-x64-needs-dotnet10',arch:'x64',selfContained:false},
      {profile:'win-arm64',arch:'arm64',selfContained:true}
    ]}));
    const valid = check();
    assert.equal(valid.status, 0, valid.error?.message || valid.stderr);
    writeProfile('win-x64-needs-dotnet10', 'win-x64', false, '../out/publish-x64');
    assert.match(normalizePwshOutput(check().stderr), /share PublishDir/);
    writeProfile('win-x64-needs-dotnet10', 'win-x64', false);
    for (const job of ['test', 'build-release']) {
      const sdkCheck = workflow.jobs[job].steps.find(step => step.name?.startsWith('Verify the .NET 10 build SDK'));
      fs.writeFileSync(path.join(root, 'sdk.ps1'), `function Get-TestSdk { $global:LASTEXITCODE = 0; $env:TEST_SDK }\n${sdkCheck.run.replace('dotnet --version', 'Get-TestSdk')}`);
      for (const version of ['10.0.402', '10.0.400-preview.1', '11.0.100']) {
        const result = run('sdk.ps1', {TEST_SDK: version});
        assert.equal(result.status === 0, version === '10.0.402', result.stdout + result.stderr);
      }
    }
    const publish = workflow.jobs['build-release'].steps.find(step => step.name?.startsWith('Publish (x64'));
    fs.writeFileSync(path.join(root, 'profiles.ps1'), publish.run.replace(/dotnet publish [^\n]+/, "'publish accepted'"));
    const good = run('profiles.ps1');
    assert.equal(good.status, 0, good.stdout + good.stderr);
    assert.equal(good.stdout.match(/publish accepted/g)?.length, 4);
    writeProfile('win-x64-needs-dotnet10', 'win-x64', true);
    assert.match(normalizePwshOutput(check().stderr), /SelfContained=False/);
    const mislabeled = run('profiles.ps1');
    assert.notEqual(mislabeled.status, 0);
    assert.match(normalizePwshOutput(mislabeled.stderr), /must target .NET 10 Windows with RID win-x64 and SelfContained=false/);
    writeProfile('win-x64-needs-dotnet10', 'win-x64', false);
    writeProfile('win-arm64', 'win-x64', true);
    assert.match(normalizePwshOutput(check().stderr), /RuntimeIdentifier=win-arm64/);
    const wrongArchitecture = run('profiles.ps1');
    assert.notEqual(wrongArchitecture.status, 0);
    assert.match(normalizePwshOutput(wrongArchitecture.stderr), /RID win-arm64/);
    writeProfile('win-arm64', 'win-arm64', true);
    writeProject('net11.0-windows');
    assert.match(normalizePwshOutput(check().stderr), /net11\.0-windows/);
    const wrongFramework = run('profiles.ps1');
    assert.notEqual(wrongFramework.status, 0);
    assert.doesNotMatch(wrongFramework.stdout, /publish accepted/);
    assert.match(normalizePwshOutput(wrongFramework.stderr), /net11\.0-windows/);
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});

test('WPF package step checks the EXE version, preserves resources and runs the unpacked program', {
  skip: process.platform !== 'win32', timeout: 120000,
}, () => {
  const root = dotnetProject('wpf-package-regression-');
  const markerName = path.basename(root) + '.txt';
  const marker = path.join(os.tmpdir(), markerName);
  const run = (command, args, env = {}) => spawnSync(command, args, {
    cwd: root, encoding: 'utf8', timeout: 90000, env: {...process.env, ...env},
  });
  try {
    fs.writeFileSync(path.join(root, 'Xxx.csproj'), '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><UseAppHost>true</UseAppHost></PropertyGroup></Project>');
    fs.copyFileSync(sourcePath('UpdatePackage.cs'), path.join(root, 'UpdatePackage.cs'));
    fs.writeFileSync(path.join(root, 'Program.cs'), `
      using System;
      using System.IO;
      using DesktopDelivery;
      using System.Runtime.InteropServices;
      var arm = Architecture.Arm64;
      var files = new[] { "Xxx-v1.2.3-win-x64.zip", "Xxx-v1.2.3-win-arm64-needs-dotnet10.zip", "Xxx-v1.2.3-win-arm64.zip" };
      if (UpdatePackage.SelectZip(files, "Xxx", "v1.2.3", arm) != files[2] ||
          UpdatePackage.SelectZip(files[..2], "Xxx", "1.2.3", arm) != null) return 10;
      foreach (var invalid in new[] { "../old", "01.2.3", "v1.02.3", "V1.2.3", "1.2.٣", "1.2.3\\n" }) {
        try { UpdatePackage.StableCacheDirectory("cache", invalid, arm); return 11; }
        catch (ArgumentException) { }
      }
      if (UpdatePackage.CacheDirectory("cache","v1.2.3",arm) != Path.Combine("cache","arm64","1.2.3") ||
          UpdatePackage.CacheDirectory("cache","1.2.3",arm) != Path.Combine("cache","arm64","1.2.3")) return 14;
      if (UpdatePackage.StableCacheDirectory("cache", "v1.2.3", arm) != Path.Combine("cache","arm64","1.2.3") ||
          UpdatePackage.CacheDirectory("cache","preview/x",arm) == UpdatePackage.CacheDirectory("cache","Preview/x",arm)) return 12;
      try { UpdatePackage.Cpu(Architecture.Arm); return 13; }
      catch (PlatformNotSupportedException) { }
      using var json = System.Text.Json.JsonDocument.Parse(File.ReadAllText(Environment.GetEnvironmentVariable("TRUSTED_PLAN")));
      var spec = json.RootElement;
      var tag = spec.GetProperty("tag").GetString();
      var names = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(spec.GetProperty("packages").EnumerateArray(), p => p.GetProperty("name").GetString()));
      if (DesktopDelivery.UpdatePackage.SelectZip(names, spec, tag) != names[0]) return 2;
      if (DesktopDelivery.UpdatePackage.SelectZip(names, spec, "other") != null) return 3;
      if (DesktopDelivery.UpdatePackage.SelectZip(names, spec, tag, variant:"absent") != null) return 4;
      if (tag == "v1.2.3") {
        if (DesktopDelivery.UpdatePackage.SelectZip(names, "Xxx", "1.2.3") != names[0]) return 7;
        if (DesktopDelivery.UpdatePackage.SelectZip(names, "Xxx", tag, variant:"needs-dotnet10") != names[1]) return 8;
        if (DesktopDelivery.UpdatePackage.SelectZip(names, "Other", tag) != null) return 9;
      }
      var cache = DesktopDelivery.UpdatePackage.CacheDirectory("cache", tag);
      if (cache == DesktopDelivery.UpdatePackage.CacheDirectory("cache", tag, variant:"other") ||
          cache == DesktopDelivery.UpdatePackage.CacheDirectory("cache", tag, System.Runtime.InteropServices.Architecture.Arm64) ||
          Path.GetDirectoryName(Path.GetDirectoryName(cache)) != "cache") return 5;
      var smokeRoot = Directory.GetParent(Path.TrimEndingDirectorySeparator(Path.GetTempPath()))!.FullName;
      if (Environment.GetEnvironmentVariable("APPDATA") != Path.Combine(smokeRoot, "data")) return 4;
      var resource = Path.Combine(AppContext.BaseDirectory, "resources", "required.txt");
      if (!File.Exists(resource) || File.ReadAllText(resource) != "required payload") return 1;
      File.AppendAllText(Environment.GetEnvironmentVariable("SMOKE_LOG"), AppContext.BaseDirectory + "\\n");
      File.WriteAllText(Path.Combine(Path.GetTempPath(), "${markerName}"), Environment.GetEnvironmentVariable("SMOKE_RESULT") ?? "OK");
      return 0;
    `);
    const build = run('dotnet', ['build', 'Xxx.csproj', '-c', 'Release', '-p:Version=1.2.3', '-p:InformationalVersion=1.2.3+fixture', '-o', 'fixture']);
    assert.equal(build.status, 0, build.error?.message || build.stdout + build.stderr);
    const armBuild = run('dotnet', ['publish', 'Xxx.csproj', '-c', 'Release', '-p:Version=1.2.3', '-r', 'win-arm64', '--self-contained', 'false', '-o', 'arm-fixture']);
    assert.equal(armBuild.status, 0, armBuild.stdout + armBuild.stderr);
    const fixture = path.join(root, 'fixture');
    fs.mkdirSync(path.join(fixture, 'resources'));
    fs.writeFileSync(path.join(fixture, 'resources/required.txt'), 'required payload');
    fs.writeFileSync(path.join(fixture, 'resources/symbols.PdB'), 'debug symbols');
    fs.writeFileSync(path.join(fixture, '.hidden-resource'), 'included');
    for (const arch of ['x64', 'arm64']) {
      for (const form of ['', '-needs-dotnet10']) {
        const target = path.join(root, `src/Xxx.App/bin/Release/publish-${arch}${form}`);
        fs.cpSync(fixture, target, {recursive: true});
        if (arch === 'arm64') fs.copyFileSync(path.join(root, 'arm-fixture/Xxx.exe'), path.join(target, 'Xxx.exe'));
        // Use real apphost PE headers as Machine fixtures; the smoke program uses managed resources.
        fs.copyFileSync(path.join(target, 'Xxx.exe'), path.join(target, 'required-native.dll'));
      }
    }
    fs.mkdirSync(path.join(root, 'tools'));
    copyReader(path.join(root,'tools'));
    fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify(plan()));
    const stalePlan = plan('v1.2.4','1.2.4');
    delete stalePlan.installer; // isolate the executable check from the installer check
    fs.writeFileSync(path.join(root,'stale.json'),JSON.stringify(stalePlan));
    fs.copyFileSync(path.join(skill, 'templates/package-release.ps1.txt'), path.join(root, 'tools/package-release.ps1'));
    fs.copyFileSync(path.join(skill, 'templates/test-release-smoke.ps1.txt'), path.join(root, 'tools/test-release-smoke.ps1'));
    fs.copyFileSync(path.join(fixture, 'Xxx.exe'), path.join(root, 'Xxx-v1.2.3-setup.exe'));
    fs.writeFileSync(path.join(root, 'unrelated.zip'), 'not a release asset');
    fs.writeFileSync(path.join(root, 'package.ps1'), `./tools/package-release.ps1 -Plan $env:PLAN -Tag $env:TAG -PublishRoot src/Xxx.App/bin/Release -Installer $env:INSTALLER -SmokeMarker '${markerName}' -NativeLibraries required-native.dll -RequiredFiles Xxx.dll -RequireSigning:($env:REQUIRE_SIGNING -eq 'true')`);
    const env = {TRUSTED_PLAN:path.join(root,'plan.json'), PLAN:'plan.json', TAG: 'v1.2.3', INSTALLER: path.join(root, 'Xxx-v1.2.3-setup.exe'), RUNNER_TEMP: path.join(root, 'runner'), GITHUB_OUTPUT: path.join(root, 'outputs'), SMOKE_LOG: path.join(root, 'smokes')};
    fs.mkdirSync(env.RUNNER_TEMP);
    const packaged = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.equal(packaged.status, 0, packaged.error?.message || packaged.stdout + packaged.stderr);
    const smokes = fs.readFileSync(env.SMOKE_LOG, 'utf8').trim().split('\n');
    assert.equal(smokes.length, 2);
    assert.ok(smokes.every(dir => dir.includes('verify-x64')));
    const checksum = fs.readFileSync(path.join(root, 'SHA256SUMS.txt'), 'utf8');
    assert.equal(checksum.trim().split('\n').length, 5);
    assert.doesNotMatch(checksum, /unrelated|  SHA256SUMS/);
    const rerun = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.equal(rerun.status, 0, rerun.stdout + rerun.stderr);
    const rerunRows = fs.readFileSync(path.join(root, 'SHA256SUMS.txt'), 'utf8').trim().split('\n');
    assert.deepEqual(rerunRows.map(row => row.slice(66)), checksum.trim().split('\n').map(row => row.slice(66)));
    for (const row of rerunRows) assert.equal(row.slice(0, 64), createHash('sha256').update(fs.readFileSync(path.join(root, row.slice(66)))).digest('hex'));
    for (const arch of ['x64', 'arm64']) {
      for (const form of ['', '-needs-dotnet10']) {
        const listing = run('tar', ['-t', '-f', `Xxx-v1.2.3-win-${arch}${form}.zip`]);
        assert.equal(listing.status, 0, listing.stderr);
        const names = listing.stdout.trim().split(/\r?\n/);
        assert.equal(names.filter(name => name === 'Xxx.exe').length, 1);
        assert.ok(names.includes('resources/required.txt'));
        assert.ok(names.includes('.hidden-resource'));
        assert.ok(names.every(name => !name.startsWith('./')));
        assert.match(listing.stdout, /\.hidden-resource/);
        assert.doesNotMatch(listing.stdout, /\.pdb$/im);
      }
    }
    const installerStep = workflow.jobs['build-release'].steps.find(step => step.id === 'installer');
    fs.writeFileSync(path.join(root, 'installer.ps1'), '$ErrorActionPreference = "Stop"\n' + installerStep.run);
    const installer = run('pwsh', ['-NoProfile', '-File', 'installer.ps1'], env);
    assert.notEqual(installer.status, 0);
    assert.match(normalizePwshOutput(installer.stdout + installer.stderr), /Expected installer script/);

    const standard = ['-NoProfile','-File','tools/package-release.ps1','-AppName','Xxx','-Tag','v1.2.3',
      '-PublishRoot','src/Xxx.App/bin/Release','-OutputDirectory','standard','-PortableOnly'];
    const fullPackage = workflow.jobs['build-release'].steps.find(step => step.id === 'package');
    fs.writeFileSync(path.join(root,'complete.ps1'), fullPackage.run.replace('-Smoke ', "-Smoke -SmokeMarker '" + markerName + "' "));
    const complete = run('pwsh',['-NoProfile','-File','complete.ps1'],env);
    assert.equal(complete.status,0,complete.stdout + complete.stderr);
    assert.equal(fs.readFileSync(path.join(root,'SHA256SUMS.txt'),'utf8').trim().split('\n').length,5);
    const legacy = run('pwsh',[...standard.slice(0,-3),'-Installer',env.INSTALLER,'-OutputDirectory','legacy','-SmokeMarker',markerName],env);
    assert.equal(legacy.status,0,legacy.stdout + legacy.stderr);
    assert.equal(fs.readFileSync(path.join(root,'legacy/SHA256SUMS.txt'),'utf8').trim().split('\n').length,5);
    const standardRun = run('pwsh',[...standard,'-SmokeMarker',markerName],env);
    assert.equal(standardRun.status,0,standardRun.stdout + standardRun.stderr);
    assert.deepEqual(fs.readdirSync(path.join(root,'standard')).sort(),['SHA256SUMS.txt','Xxx-v1.2.3-win-x64.zip']);
    const missingMarker = run('pwsh',standard,env);
    assert.notEqual(missingMarker.status,0);
    assert.match(normalizePwshOutput(missingMarker.stderr),/Packaged smoke failed/);
    const custom = {tag:'preview/2026.12-rc.2',version:'1.2.3+fixture',checksums:'digests.txt',executable:'Xxx.exe',
      packages:[{directory:'client build',arch:'x64',name:'Client-preview.zip'}]};
    fs.cpSync(fixture,path.join(root,'client build'),{recursive:true});
    fs.writeFileSync(path.join(root,'preview.json'),JSON.stringify(custom));
    const portable = run('pwsh', ['-NoProfile', '-File', 'tools/package-release.ps1', '-Plan', 'preview.json',
      '-Tag', custom.tag, '-PublishRoot', '.', '-OutputDirectory', 'portable', '-SmokeMarker', markerName], {...env,TRUSTED_PLAN:path.join(root,'preview.json')});
    assert.equal(portable.status, 0, portable.stdout + portable.stderr);
    assert.deepEqual(fs.readdirSync(path.join(root, 'portable')).sort(), ['Client-preview.zip','digests.txt']);
    // Verify the exact custom bundle with the real release guard and an offline API fixture.
    fs.copyFileSync(path.join(skill,'templates/publish-release.ps1.txt'),path.join(root,'tools/publish-release.ps1'));
    const guard = run('pwsh', ['-NoProfile','-Command', `
      function gh {
        $global:LASTEXITCODE = 0
        switch ($args[1]) {
          'repos/demo/Wpf/commits/refs%2Ftags%2Fpreview%2F2026.12-rc.2' { @{sha='a'*40} | ConvertTo-Json }
          'repos/demo/Wpf/releases?per_page=100' { '[[]]' }
          default { throw 'Unexpected write or endpoint' }
        }
      }
      ./tools/publish-release.ps1 -Plan 'preview.json' -Tag preview/2026.12-rc.2 -Commit ('a'*40) -AssetDirectory portable
    `], {...env,GITHUB_REPOSITORY:'demo/Wpf'});
    assert.equal(guard.status,0,guard.stderr);
    const planArgs = ['-NoProfile', '-File', 'tools/package-release.ps1', '-Plan', 'preview.json',
      '-Tag', custom.tag, '-PublishRoot', '.', '-OutputDirectory', 'no-smoke'];
    const planSmoke = run('pwsh', planArgs, {...env,TRUSTED_PLAN:path.join(root,'preview.json')});
    assert.notEqual(planSmoke.status,0);
    assert.match(normalizePwshOutput(planSmoke.stderr),/Packaged smoke failed/);
    const withoutSmoke = run('pwsh', [...planArgs,'-Smoke:$false'], {...env,SMOKE_RESULT:'fail'});
    assert.equal(withoutSmoke.status,0,withoutSmoke.stderr);
    const stale = run('pwsh',['-NoProfile','-File','tools/package-release.ps1','-Plan','stale.json',
      '-Tag','v1.2.4','-PublishRoot','src/Xxx.App/bin/Release','-OutputDirectory','stale-app-only'],env);
    assert.notEqual(stale.status, 0, 'An older EXE was packaged under a newer tag');
    assert.match(normalizePwshOutput(stale.stdout + stale.stderr), /Expected product version 1\.2\.4[\s\S]*1\.2\.3\+fixture/);
    for (const name of ['Xxx-v1.2.4-win-x64.zip', 'SHA256SUMS.txt']) {
      assert.equal(fs.existsSync(path.join(root,'stale-app-only',name)),false,name);
    }
    // A correct older installer cannot be relabeled even without a portable ZIP.
    const installerPlan = {tag:'v1.2.4',version:'1.2.4',installer:'Xxx-v1.2.4-setup.exe',packages:[]};
    fs.writeFileSync(path.join(root,'installer-only.json'),JSON.stringify(installerPlan));
    const staleInstaller = run('pwsh',['-NoProfile','-File','tools/package-release.ps1','-Plan','installer-only.json',
      '-Tag',installerPlan.tag,'-Installer',env.INSTALLER,'-PublishRoot','.','-OutputDirectory','stale-installer-only'],env);
    assert.notEqual(staleInstaller.status,0,'An older installer was packaged under a newer tag');
    assert.match(normalizePwshOutput(staleInstaller.stdout + staleInstaller.stderr),/Expected product version 1\.2\.4[\s\S]*1\.2\.3\+fixture/);
    assert.equal(fs.existsSync(path.join(root,'stale-installer-only',installerPlan.installer)),false);
    assert.equal(fs.existsSync(path.join(root,'stale-installer-only/SHA256SUMS.txt')),false);
    const lowercase = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], {...env, SMOKE_RESULT: 'ok'});
    assert.notEqual(lowercase.status, 0);
    assert.match(normalizePwshOutput(lowercase.stdout + lowercase.stderr), /Smoke failed:.*ok/s);
    // A missing external resource must make the same production smoke step fail.
    fs.unlinkSync(path.join(root, 'src/Xxx.App/bin/Release/publish-x64/resources/required.txt'));
    env.RUNNER_TEMP = path.join(root, 'runner-broken');
    fs.mkdirSync(env.RUNNER_TEMP);
    const broken = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.notEqual(broken.status, 0);
    assert.match(normalizePwshOutput(broken.stdout + broken.stderr), /Packaged smoke failed/);
    fs.writeFileSync(path.join(root, 'src/Xxx.App/bin/Release/publish-x64/resources/required.txt'), 'required payload');
    env.REQUIRE_SIGNING = 'true';
    const unsigned = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.notEqual(unsigned.status, 0);
    assert.match(normalizePwshOutput(unsigned.stdout + unsigned.stderr), /Configured signing did not produce valid signatures/);
    env.REQUIRE_SIGNING = 'false';
    const armExe = path.join(root, 'src/Xxx.App/bin/Release/publish-arm64/Xxx.exe');
    const armBytes = fs.readFileSync(armExe);
    fs.copyFileSync(path.join(fixture, 'Xxx.exe'), armExe);
    const wrongArch = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.notEqual(wrongArch.status, 0);
    assert.match(normalizePwshOutput(wrongArch.stdout + wrongArch.stderr), /Wrong PE architecture/);
    fs.writeFileSync(armExe, armBytes);
    const armLibrary = path.join(path.dirname(armExe), 'required-native.dll');
    fs.copyFileSync(path.join(fixture, 'Xxx.exe'), armLibrary);
    const wrongLibrary = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], env);
    assert.notEqual(wrongLibrary.status, 0);
    assert.match(normalizePwshOutput(wrongLibrary.stdout + wrongLibrary.stderr), /Wrong PE architecture[\s\S]*required-native\.dll/);
    fs.writeFileSync(armLibrary, armBytes);
    const missingNative = run('pwsh', ['-NoProfile', '-File', 'tools/package-release.ps1', '-Plan', 'plan.json', '-Tag', 'v1.2.3',
      '-PublishRoot', 'src/Xxx.App/bin/Release', '-Installer', env.INSTALLER, '-RequiredFiles', 'e_sqlite3.dll'], env);
    assert.notEqual(missingNative.status, 0);
    assert.match(normalizePwshOutput(missingNative.stdout + missingNative.stderr), /Missing published file:[\s\S]*e_sqlite3/);
    const missingInstaller = run('pwsh', ['-NoProfile', '-File', 'package.ps1'], {...env, INSTALLER: 'missing-setup.exe'});
    assert.notEqual(missingInstaller.status, 0);
    assert.match(missingInstaller.stderr, /missing-setup/);
  } finally {
    fs.rmSync(marker, {force: true});
    fs.rmSync(root, {recursive: true, force: true});
  }
});
