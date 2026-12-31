const commit = '${{ needs.build-release.outputs.commit }}';
const artifactId = '${{ needs.build-release.outputs.artifact-id }}';
const signing = "vars.AZURE_CLIENT_ID != ''";
const script = step => String(step?.run ?? '').replace(/^\s*#.*$/gm, '').replaceAll('\\', '/');
const action = (job, name) => job.steps.find(step => step.uses?.startsWith(name + '@'));
const needs = (job, name) => [job.needs].flat().includes(name);

// Parse the template's single invocation without evaluating workflow text.
const targets = ['x64', 'x64-needs-dotnet10', 'arm64', 'arm64-needs-dotnet10'];
const common = {appname: 'value', tag: 'value', ziptargets: 'list', expectedproductversion: 'value'};
const packageParams = {...common, publishroot: 'value', installer: 'value', outputdirectory: 'value',
  requiredfiles: 'list', nativelibraries: 'list', smokeenvironment: 'table', smokemarker: 'value',
  smoke: 'switch', requiresigning: 'switch'};
const publishParams = {...common, phase: 'value', commit: 'value', assetdirectory: 'value',
  releaseid: 'value', expectedlatesttag: 'value', makelatest: 'switch', stablechannel: 'switch'};

function releaseArguments(step, phase, issues) {
  const packaging = phase === 'package';
  const schema = packaging ? packageParams : publishParams;
  const line = script(step).trim();
  const path = /^\.[\w./-]*\/(package|publish)-release\.ps1(?=[ \t])/.exec(line);
  const fail = message => { issues.push(phase + ': ' + message); return null; };
  if (!path || path[1] !== (packaging ? 'package' : 'publish')) return fail('expected release script invocation');
  const args = new Map();
  const parameter = /[ \t]+-([a-z][\w-]*)(?=[: \t]|$)/iy;
  const value = /[ \t]*(?:"([^"\r\n]*)"|'([^'\r\n]*)'|\((\$env:\w+)\)|([\w.:/-]+|\$(?:env:\w+|PWD)(?:\/[\w./-]+)?))(?=[ \t,]|$)/iy;
  const comma = /[ \t]*,/y;
  const signing = /:[ \t]*\(\$env:REQUIRE_SIGNING[ \t]+-eq[ \t]+'true'\)(?=[ \t]|$)/y;
  const table = /[ \t]*@\{[^{}\r\n]*\}(?=[ \t]|$)/y;
  let pos = path[0].length;
  while (pos < line.length) {
    // A hash starts a comment only at a token boundary, outside quoted values.
    if (/^[ \t]+#[^\r\n]*$/.test(line.slice(pos))) break;
    parameter.lastIndex = pos;
    const raw = parameter.exec(line)?.[1];
    if (!raw) return fail('unexpected text after release arguments');
    const key = raw.toLowerCase();
    if (!Object.hasOwn(schema, key)) return fail('unexpected parameter -' + raw);
    if (args.has(key)) return fail('duplicate parameter -' + raw);
    pos = parameter.lastIndex;
    if (schema[key] === 'switch') {
      if (key === 'requiresigning') {
        signing.lastIndex = pos;
        if (!signing.test(line)) return fail('expected configured -RequireSigning expression');
        pos = signing.lastIndex;
      } else if (line[pos] === ':') {
        return fail(key === 'smoke' ? 'require unpacked smoke' : 'unexpected switch override -' + raw);
      }
      args.set(key, true);
      continue;
    }
    if (line[pos] === ':') pos++;
    if (schema[key] === 'table') {
      table.lastIndex = pos;
      if (!table.test(line)) return fail('expected inline hashtable for -' + raw);
      args.set(key, true);
      pos = table.lastIndex;
      continue;
    }
    const items = [];
    do {
      value.lastIndex = pos;
      const match = value.exec(line);
      if (!match || match[2]?.includes('$') || match[4]?.startsWith('-'))
        return fail('invalid or missing value for -' + raw);
      const item = match[1] ?? match[2] ?? match[3] ?? match[4];
      items.push(item.replace(/^\$env:/i, '$env:'));
      pos = value.lastIndex;
      comma.lastIndex = pos;
      if (schema[key] !== 'list' || !comma.test(line)) break;
      pos = comma.lastIndex;
    } while (true);
    args.set(key, schema[key] === 'list' ? items : items[0]);
  }
  return args;
}

function releaseAssets(value, powershell = false) {
  if (typeof value !== 'string') return false;
  // PowerShell variables are case-insensitive. Linux path components are not.
  if (value.startsWith('/')) return false;
  if (powershell && /^\$pwd\//i.test(value)) value = value.slice(5);
  else if (powershell && value.startsWith('$env:GITHUB_WORKSPACE/')) value = value.slice('$env:GITHUB_WORKSPACE/'.length);
  else value = value.replace(/^\$\{\{\s*github\.workspace\s*\}\}\//, '');
  return value.split('/').filter(part => part && part !== '.').join('/') === 'release-assets';
}

export function checkReleaseTemplate(workflow) {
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
    gate(job, id, id === 'build-release' ? "github.event_name == 'push' && github.ref_type == 'tag'" : undefined);
    if (!Array.isArray(job?.steps) || !job.steps.length) return [...issues, id + ': expected template steps'];
  }
  const {test, 'build-release': build, 'verify-arm64': arm, release} = jobs;
  require(workflow.on?.push?.tags?.includes('v*') && Object.hasOwn(workflow.on, 'pull_request'),
    'release: require PR checks and version tag trigger');
  require(workflow.concurrency?.['cancel-in-progress'] === "${{ github.ref_type != 'tag' }}",
    'release: protect tag builds from cancellation');
  for (const [id,job] of Object.entries(jobs)) {
    const permissions = job.permissions ?? workflow.permissions;
    if (id === 'release') require(permissions?.contents === 'write', 'release: contents write required');
    else require(permissions === 'read-all' || (permissions && typeof permissions === 'object' &&
      Object.entries(permissions).every(([key,value]) => ['read','none'].includes(value) ||
        (id === 'build-release' && ['id-token','attestations'].includes(key) && value === 'write'))), id + ': require read-only permissions outside publication');
  }
  for (const job of [test, build, arm]) {
    const sdk = action(job, 'actions/setup-dotnet');
    gate(sdk, 'setup-dotnet');
    require(sdk?.with?.['global-json-file'] === 'global.json' && !sdk.with['dotnet-version'], 'setup-dotnet: use global.json');
  }
  for (const job of [build, arm, release])
    require(job.env?.TAG === '${{ github.ref_name }}', 'release: derive TAG from current ref');
  for (const job of [test, build, arm, release]) {
    const checkout = action(job, 'actions/checkout');
    gate(checkout, 'checkout');
    require(checkout?.with?.['persist-credentials'] === false, 'checkout: disable persisted credentials');
  }
  for (const job of [test,build]) {
    const sdkGate = job.steps.find(step => script(step).includes('dotnet --version'));
    gate(sdkGate, 'stable SDK');
    require(script(sdkGate).includes('$sdk -notmatch'), 'stable SDK: verify the selected version');
  }
  const tagCheck = build.steps.find(step => script(step).includes('$env:TAG -cnotmatch'));
  gate(tagCheck, 'version tag');
  const profiles = build.steps.find(step => /^\s*dotnet publish /m.test(script(step)));
  gate(profiles, 'publish profiles');
  require(build.steps.indexOf(tagCheck) < build.steps.indexOf(profiles), 'validate tag before publishing');
  for (const arch of ['x64','arm64']) {
    for (const form of ['', '-needs-dotnet10']) {
      const spec = 'win-' + arch + form + ' win-' + arch + ' ' + !form;
      require(script(profiles).includes("'" + spec + "'"), 'publish: missing profile ' + spec);
    }
  }
  require(script(profiles).includes('$props.RuntimeIdentifier -ne $rid') &&
    script(profiles).includes('$props.SelfContained -ne $selfContained'), 'publish: verify RID and runtime mode');
  require(/\$v\s*=\s*\$env:TAG\.Substring\(1\)/.test(script(profiles)) &&
    /^\s*dotnet publish [^\n]* -p:Version=\$v(?:\s|$)/m.test(script(profiles)), 'publish: inject tag version');
  const installed = build.steps.find(step => /-File "\.\/test-installed-release\.ps1"/.test(script(step)));
  gate(installed, 'installed smoke');
  require(/-ExecutableName\s+(?:"[^"]+"|\S+)(?:\s+-SettingsRelativePath\s+(?:"[^"]+"|\S+))?(?:\s+-NoShellTray)?\s+-ExpectedHash\b/.test(script(installed)),
    'installed smoke: specify executable and settings location');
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
  const provenance = action(build, 'actions/attest-build-provenance');
  gate(provenance, 'build-release: provenance',
    "github.event.repository.visibility == 'public' || vars.WPF_ATTEST_PRIVATE == 'true'");
  for (const permission of ['id-token', 'attestations']) {
    require(build.permissions?.[permission] === 'write', `build-release: provenance requires ${permission}: write`);
  }
  require(provenance?.with?.['subject-checksums'] === 'SHA256SUMS.txt' &&
    build.steps.indexOf(provenance) > build.steps.indexOf(pack) && build.steps.indexOf(provenance) < build.steps.indexOf(upload),
    'build-release: attest final checksums before upload');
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
  const packaged = releaseArguments(pack, 'package', issues);
  const name = packaged?.get('appname');
  if (!packaged) return issues;
  require(packaged.get('publishroot')?.trim(), 'package: require -PublishRoot');
  require(packaged.has('requiresigning') &&
    pack.env?.REQUIRE_SIGNING === '${{ ' + signing + ' }}', 'package: pass configured -RequireSigning to package-release.ps1');
  const paths = String(app?.with?.files ?? '').replaceAll('\\', '/').split(/\r?\n/);
  for (const arch of ['x64', 'arm64']) {
    for (const form of ['', '-needs-dotnet10']) {
      const expected = '/publish-' + arch + form + '/' + name + '.exe';
      require(paths.some(file => file.trim().endsWith(expected)), 'application signing: missing ' + expected);
    }
  }
  const asset = '${{ steps.installer.outputs.asset }}';
  require(setup?.with?.files?.endsWith(asset) && pack?.env?.INSTALLER === asset && packaged.get('installer') === '$env:INSTALLER',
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
    gate(download, label + ': download');
    require(checkout?.with?.ref === commit && download?.with?.['artifact-ids'] === artifactId,
      label + ': reuse build-release commit and artifact-id');
  }

  require(release.concurrency?.group === 'desktop-release-publication' && release.concurrency.queue === 'max',
    'release: serialize publication with queue max');
  const draft = action(release, 'softprops/action-gh-release');
  const index = release.steps.indexOf(draft);
  const guard = release.steps[index - 1], publish = release.steps[index + 1];
  const before = releaseArguments(guard, 'Guard', issues), after = releaseArguments(publish, 'Publish', issues);
  const phases = [before, after];
  require(releaseAssets(action(release, 'actions/download-artifact')?.with?.path),
    'release: download artifacts into release-assets to match -AssetDirectory');
  for (const [phase, args] of [['package', packaged], ['Guard', before], ['Publish', after]]) {
    if (!args) continue;
    const requested = args.get('ziptargets') ?? targets;
    require(name && args.get('appname') === name && args.get('tag') === '$env:TAG' &&
      requested.length === targets.length && targets.every((target, i) => requested[i] === target),
      phase + ': package names and targets must agree; check -ZipTargets');
    if (phase !== 'package') require(releaseAssets(args.get('assetdirectory'), true),
      phase + ' requires -AssetDirectory pointing to release-assets');
  }
  require(phases.every(args => args?.has('makelatest') && args.get('commit') === '$env:SOURCE_COMMIT'),
    'release: require stable version and verified commit');
  gate(guard, 'release: guard');
  gate(draft, 'release: draft');
  gate(publish, 'release: publish');
  require(before?.get('phase') === 'Guard' && after?.get('phase') === 'Publish' &&
    after.get('releaseid') === '$env:RELEASE_ID' &&
    draft?.id === 'upload' && publish.env?.RELEASE_ID === '${{ steps.upload.outputs.id }}',
    'release: guard before draft and publish the verified draft ID');
  const options = draft?.with;
  // The Actions runner uppercases input names and replaces spaces with underscores.
  const inputs = Object.keys(options ?? {}).map(key => key.replaceAll(' ', '_').toUpperCase());
  require(['BODY', 'BODY_PATH', 'APPEND_BODY', 'GENERATE_RELEASE_NOTES'].every(key => !inputs.includes(key)) &&
    publish?.env?.WPF_RELEASE_NOTES_PREFIX?.trim?.(), 'release: preserve draft body and supply fallback notes only at publication');
  require(release.env?.SOURCE_COMMIT === commit && options?.target_commitish === '${{ env.SOURCE_COMMIT }}' &&
    options.tag_name === '${{ env.TAG }}' && options.prerelease === false &&
    options.files === 'release-assets/*' && options.draft === true && options.overwrite_files === false &&
    options.fail_on_unmatched_files === true, 'release: require non-overwriting draft for the build commit and matched assets');
  return issues;
}
