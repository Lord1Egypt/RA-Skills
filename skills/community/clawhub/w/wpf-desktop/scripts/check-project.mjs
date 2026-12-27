import {readFileSync, statSync} from 'node:fs';
import {join} from 'node:path';
import {load} from './vendor/js-yaml.mjs';

const commit = '${{ needs.build-release.outputs.commit }}';
const artifactId = '${{ needs.build-release.outputs.artifact-id }}';
const signing = "vars.AZURE_CLIENT_ID != ''";
const script = step => String(step?.run ?? '').replace(/^\s*#.*$/gm, '').replaceAll('\\', '/');
const action = (job, name) => job.steps.find(step => step.uses?.startsWith(name + '@'));
const needs = (job, name) => [job.needs].flat().includes(name);

function checkWorkflow(workflow) {
  const jobs = workflow?.jobs;
  const issues = [];
  function require(ok, message) {
    if (!ok) issues.push(message);
  }
  function gate(step, name, condition = undefined) {
    require(step && step.if === condition && (step['continue-on-error'] ?? false) === false,
      name + ': missing gate, unexpected condition or continue-on-error');
  }
  for (const id of ['test', 'build-release', 'verify-arm64', 'release']) {
    const job = jobs?.[id];
    gate(job, id, id === 'build-release' ? "github.ref_type == 'tag'" : undefined);
    if (!Array.isArray(job?.steps) || !job.steps.length) return [...issues, id + ': expected template steps'];
  }
  const {test, 'build-release': build, 'verify-arm64': arm, release} = jobs;
  for (const [id,job] of Object.entries(jobs)) {
    const permissions = job.permissions ?? workflow.permissions;
    if (id === 'release') require(permissions?.contents === 'write', 'release: contents write required');
    else require(permissions === 'read-all' || (permissions && typeof permissions === 'object' &&
      Object.entries(permissions).every(([key,value]) => ['read','none'].includes(value) ||
        (id === 'build-release' && key === 'id-token' && value === 'write'))), id + ': require read-only permissions outside publication');
  }
  for (const job of [test, build, arm]) {
    const sdk = action(job, 'actions/setup-dotnet');
    gate(sdk, 'setup-dotnet');
    require(sdk?.with?.['global-json-file'] === 'global.json' && !sdk.with['dotnet-version'], 'setup-dotnet: use global.json');
  }
  for (const job of [build, arm, release])
    require(job.env?.TAG === '${{ github.ref_name }}', 'release: derive TAG from current ref');
  const profiles = build.steps.find(step => /^\s*dotnet publish /m.test(script(step)));
  gate(profiles, 'publish profiles');
  require(/\$v\s*=\s*\$env:TAG\.Substring\(1\)/.test(script(profiles)) &&
    /^\s*dotnet publish [^\n]* -p:Version=\$v(?:\s|$)/m.test(script(profiles)), 'publish: inject tag version');
  const installed = build.steps.find(step => /-File "\.\/test-installed-release\.ps1"/.test(script(step)));
  gate(installed, 'installed smoke');
  require(/\.ExitCode\)\s*\{\s*throw/.test(script(installed)), 'installed smoke: propagate failure');
  const native = arm.steps.find(step => /test-release-smoke\.ps1 -Executable/.test(script(step)));
  require(/Get-FileHash .* -Algorithm SHA256/.test(script(native)) &&
    /\$checksums -cnotcontains [^\n]*throw/.test(script(native)) &&
    /foreach \(\$form in '', '-needs-dotnet10'\)/.test(script(native)), 'verify-arm64: hash both packages');
  const tests = test.steps.find(step => /^\s*dotnet test\s/.test(script(step)));
  gate(tests, 'test: dotnet test');
  require(/\s--minimum-expected-tests\s+[1-9]\d*(?:\s|$)/.test(script(tests).split('#')[0]),
    'test: require --minimum-expected-tests >= 1');
  for (const job of [test, arm]) {
    const smoke = job.steps.find(step => /^\s*\S*\/test-release-smoke\.ps1\s+-Executable\s/m.test(script(step)));
    gate(smoke, job === test ? 'test: smoke' : 'verify-arm64: smoke');
  }
  require(needs(build, 'test') && needs(arm, 'build-release') && needs(release, 'build-release') &&
    needs(release, 'verify-arm64'), 'needs: require test → build-release → verify-arm64 and both release dependencies');
  require(arm['runs-on'] === 'windows-11-arm', 'verify-arm64: require native windows-11-arm runner');

  const signs = build.steps.filter(step => step.uses?.startsWith('azure/artifact-signing-action@'));
  const [app, setup] = signs;
  const installer = build.steps.find(step => step.id === 'installer');
  const pack = build.steps.find(step => step.id === 'package');
  const upload = action(build, 'actions/upload-artifact');
  gate(app, 'build-release: application signing', signing);
  gate(installer, 'build-release: installer');
  gate(setup, 'build-release: installer signing', signing + " && steps.installer.outputs.asset != ''");
  gate(pack, 'build-release: package');
  gate(upload, 'build-release: upload');
  require(/\$appVersion\s*=\s*\$env:TAG\.Substring\(1\)/.test(script(installer)) &&
    script(installer).includes('/DAppVersion=$appVersion'), 'installer: inject tag version');
  const order = [profiles, app, installer, setup, installed, pack, upload].map(step => build.steps.indexOf(step));
  require(signs.length === 2 && order.every((index, i) => index >= 0 && (!i || index > order[i - 1])),
    'build-release: sign apps, build installer, sign installer, package, then upload');
  const name = script(pack).match(/\/package-release\.ps1\s+-AppName\s+(?:"([^"]+)"|'([^']+)'|(\S+))/)?.slice(1).find(Boolean);
  require(name && /-RequireSigning:\(\$env:REQUIRE_SIGNING -eq 'true'\)/.test(script(pack)) &&
    pack.env?.REQUIRE_SIGNING === '${{ ' + signing + ' }}', 'package: pass configured -RequireSigning to package-release.ps1');
  const paths = String(app?.with?.files ?? '').replaceAll('\\', '/').split(/\r?\n/);
  for (const arch of ['x64', 'arm64']) {
    for (const form of ['', '-needs-dotnet10']) {
      const expected = '/publish-' + arch + form + '/' + name + '.exe';
      require(paths.some(file => file.trim().endsWith(expected)), 'application signing: missing ' + expected);
    }
  }
  const asset = '${{ steps.installer.outputs.asset }}';
  require(setup?.with?.files?.endsWith(asset) && pack?.env?.INSTALLER === asset,
    'package: sign and package the same installer');
  require(upload?.id === 'artifact' && upload.with?.path === '${{ steps.package.outputs.files }}' &&
    upload.with?.['if-no-files-found'] === 'error' && build.outputs?.['artifact-id'] === '${{ steps.artifact.outputs.artifact-id }}',
    'build-release: upload package files and expose artifact-id');
  require(action(build, 'actions/checkout')?.id === 'source' && build.outputs?.commit === '${{ steps.source.outputs.commit }}',
    'build-release: expose checked-out source commit');
  for (const job of [arm, release]) {
    const label = job === arm ? 'verify-arm64' : 'release';
    const checkout = action(job, 'actions/checkout');
    const download = action(job, 'actions/download-artifact');
    gate(checkout, label + ': checkout');
    gate(download, label + ': download');
    require(checkout?.with?.ref === commit && download?.with?.['artifact-ids'] === artifactId,
      label + ': reuse build-release commit and artifact-id');
  }

  require(release.concurrency?.group === 'desktop-release-publication' && release.concurrency.queue === 'max',
    'release: serialize publication with queue max');
  const draft = action(release, 'softprops/action-gh-release');
  const index = release.steps.indexOf(draft);
  const guard = release.steps[index - 1], publish = release.steps[index + 1];
  gate(guard, 'release: guard');
  gate(draft, 'release: draft');
  gate(publish, 'release: publish');
  require(/\/publish-release\.ps1 -Phase Guard\b/.test(script(guard)) &&
    /\/publish-release\.ps1 -Phase Publish\b/.test(script(publish)) &&
    draft?.id === 'upload' && publish.env?.RELEASE_ID === '${{ steps.upload.outputs.id }}',
    'release: guard before draft and publish the verified draft ID');
  const options = draft?.with;
  require(release.env?.SOURCE_COMMIT === commit && options?.target_commitish === '${{ env.SOURCE_COMMIT }}' &&
    options.files === 'release-assets/*' && options.draft === true && options.overwrite_files === false &&
    options.fail_on_unmatched_files === true, 'release: require non-overwriting draft for the build commit and matched assets');
  return issues;
}

let file = process.argv[2];
if (process.argv.length !== 3 || file === '--help') {
  console.error('Usage: node check-project.mjs <project-root | workflow.yml>');
  process.exitCode = file === '--help' ? 0 : 2;
} else {
  try {
    if (statSync(file).isDirectory()) file = join(file, '.github', 'workflows', 'ci.yml');
    const issues = checkWorkflow(load(readFileSync(file, 'utf8')));
    for (const issue of issues) console.error(file + ': ' + issue);
    if (issues.length) process.exitCode = 1;
    else console.log(file + ': WPF workflow checks passed');
  } catch (error) {
    console.error(file + ': ' + error.message);
    process.exitCode = 2;
  }
}
