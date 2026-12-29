import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { versionFromTag } from '../scripts/release-version.mjs';

const exec = promisify(execFile);
const script = name => fileURLToPath(new URL('../scripts/' + name + '.mjs', import.meta.url));
const temp = t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desktop-release-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
};

test('template channels use strict SemVer identifiers', () => {
  for (const tag of ['1.2.3', 'v01.2.3', 'v1.2.3-', 'v1.2.3-01', 'v1.2.3-beta..1', 'v1.2.3-beta.01', 'v1.2.3+build', 'v1.2.3\n']) {
    assert.throws(() => versionFromTag(tag, 'tauri'), /Invalid/);
  }
  for (const tag of ['v0.0.0-0', 'v1.2.3-beta.1', 'v1.2.3-rc-test.0', 'v1.2.3-01a']) {
    assert.equal(versionFromTag(tag, 'tauri'), tag.slice(1));
    assert.throws(() => versionFromTag(tag, 'electron'), /Invalid/);
  }
  assert.equal(versionFromTag('v1.2.3', 'electron'), '1.2.3');
});

test('MSI limits follow the merged Windows bundle settings before npm ci', async t => {
  const cwd = temp(t);
  fs.mkdirSync(path.join(cwd, 'src-tauri'));
  const write = (file, data) => fs.writeFileSync(path.join(cwd, file), JSON.stringify(data));
  write('package.json', { name: 'fixture', version: '0.0.0' });
  write('src-tauri/tauri.conf.json', { bundle: {targets: 'nsis'} });
  const windows = 'src-tauri/tauri.windows.conf.json';
  const apply = version => exec(process.execPath, [script('release-version'), 'apply', 'tauri'],
    { cwd, env: {...process.env, APP_VERSION: version} });
  write(windows, {bundle: {targets: ['nsis', 'msi']}});
  for (const version of ['1.0.0-beta.1', '1.0.0-65536', '1.256.0']) {
    await assert.rejects(apply(version), /Invalid MSI version/);
  }
  await apply('1.0.0-65535');
  write(windows, {bundle: {targets: 'all', windows: {wix: {version: '1.0.0.7'}}}});
  await apply('1.0.0-beta.1');
  write(windows, {bundle: {targets: 'nsis'}});
  await apply('1.0.0-beta.1');
});

test('resolve, retry and publish use the event SHA, draft ID and current Latest', async t => {
  const cwd = temp(t);
  const git = (...args) => execFileSync('git', args, {cwd, encoding: 'utf8'}).trim();
  git('init', '--quiet');
  git('config', 'user.name', 'Fixture');
  git('config', 'user.email', 'fixture@example.test');
  git('commit', '--allow-empty', '-qm', 'fixture');
  git('remote', 'add', 'origin', cwd);
  const sha = git('rev-parse', 'HEAD');
  const tag = 'v1.10.0';
  git('tag', '-a', tag, '-m', 'annotated');
  git('tag', tag + '-beta.1');
  const draft = {id: 7, tag_name: tag, draft: true, prerelease: false, assets: []};
  let latest = null;
  let latestError = false;
  let publicAssets;
  const writes = [];
  const server = http.createServer(async (req, res) => {
    let body;
    let status = 200;
    const route = req.url.replace('/repos/test/app/releases', '');
    if (route === '/latest' && latestError) status = 503;
    else if (route === '/latest' && latest) body = {tag_name: latest};
    else if (route === '/7' && req.method === 'PATCH') {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      body = JSON.parse(Buffer.concat(chunks));
      writes.push(body);
      draft.draft = body.draft;
      if (body.make_latest === 'true') latest = draft.tag_name;
    } else if (route === '/7') body = draft;
    else if (route === '/tags/' + draft.tag_name && !draft.draft) body = {...draft, assets: publicAssets ?? draft.assets};
    else status = 404;
    res.writeHead(status, {'Content-Type': 'application/json'}).end(JSON.stringify(body ?? {}));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const env = {...process.env, GITHUB_API_URL: 'http://127.0.0.1:' + server.address().port,
    GITHUB_REPOSITORY: 'test/app', GH_TOKEN: 'fixture', TAG: tag, SOURCE_COMMIT: sha, RELEASE_ID: '7',
    GITHUB_REF_TYPE: 'tag', GITHUB_SHA: git('rev-parse', tag), GITHUB_OUTPUT: path.join(cwd, 'output')};
  const run = (name, args, extra = {}) => exec(process.execPath, [script(name), ...args], {cwd, env: {...env, ...extra}});
  await run('release-version', ['resolve', 'electron']);
  assert.equal(fs.readFileSync(env.GITHUB_OUTPUT, 'utf8'), 'version=1.10.0\ncommit=' + sha + '\n');
  await assert.rejects(run('release-version', ['resolve', 'electron'], {GITHUB_REF_TYPE: 'branch'}), /tag ref/);
  const state = (...args) => run('release-state', args);
  await state('guard');
  await assert.rejects(run('release-state', ['guard'], {SOURCE_COMMIT: '0'.repeat(40)}), /Tag moved/);
  fs.mkdirSync(path.join(cwd, 'dist'));
  await assert.rejects(state('publish'), /Expected publish/);
  await assert.rejects(state('publish', 'dist'), /Empty build inventory/);
  fs.writeFileSync(path.join(cwd, 'dist/app.zip'), 'build');
  await assert.rejects(state('publish', 'dist'), /inventory/);
  draft.assets = [{name: 'app.zip', digest: 'sha256:old'}];
  await assert.rejects(state('publish', 'dist'), /completed upload/);
  draft.assets[0].state = 'uploaded';
  await assert.rejects(state('publish', 'dist'), /differs from this build/);
  draft.assets[0].digest = 'sha256:' + createHash('sha256').update('build').digest('hex');
  latestError = true;
  await assert.rejects(state('publish', 'dist'), /503/);
  assert.equal(writes.length, 0);
  latestError = false;
  for (const [previous, expected] of [[null, 'true'], ['v1.9.9', 'true'], ['v2.0.0', 'false']]) {
    latest = previous;
    draft.draft = true;
    await state('publish', 'dist');
    assert.deepEqual(writes.at(-1), {draft: false, make_latest: expected});
    await assert.rejects(state('guard'), /already public/);
    await assert.rejects(state('publish', 'dist'), /unpublished draft/);
  }
  draft.draft = true;
  const manifest = path.join(cwd, 'SHA256SUMS');
  const payload = {...draft.assets[0], state: 'uploaded'};
  const rows = payload.digest.slice('sha256:'.length) + '  app.zip\n';
  fs.writeFileSync(manifest, rows);
  const checksumAsset = {name: 'SHA256SUMS', state: 'uploaded',
    digest: 'sha256:' + createHash('sha256').update(rows).digest('hex')};
  const original = [payload, checksumAsset];
  const before = writes.length;
  for (const assets of [[payload], [...original, {name: 'extra.zip'}],
    [payload, {...checksumAsset, digest: payload.digest}],
    [{...payload, digest: checksumAsset.digest}, checksumAsset],
    [{name: 'unverified.zip', state: 'uploaded'}, checksumAsset]]) {
    draft.assets = assets;
    await assert.rejects(state('publish', '--checksums', manifest), /inventory differs|verified checksum manifest/);
  }
  draft.assets = original;
  fs.writeFileSync(manifest, rows + rows);
  await assert.rejects(state('publish', '--checksums', manifest), /duplicate checksum/);
  fs.writeFileSync(manifest, rows.replaceAll('\n', '\r\n'));
  await assert.rejects(state('publish', '--checksums', manifest), /LF-terminated/);
  await assert.rejects(state('publish', '--checksums'), /Expected publish/);
  assert.equal(writes.length, before);
  fs.writeFileSync(manifest, rows);
  await state('publish', '--checksums', manifest);
  assert.equal(writes.length, before + 1);
  draft.assets = [payload];
  draft.draft = true;
  draft.tag_name = tag + '-beta.1';
  await assert.rejects(state('publish', 'dist'), /unpublished draft/);
  await assert.rejects(run('release-state', ['publish', 'dist'], {TAG: draft.tag_name}), /channel/);
  draft.prerelease = true;
  await run('release-state', ['publish', 'dist'], {TAG: draft.tag_name});
  assert.equal(writes.at(-1).make_latest, 'false');
  assert.equal(latest, 'v2.0.0');
  for (const assets of [[], [{name: 'app.zip', digest: 'sha256:replaced-after-publication'}]]) {
    publicAssets = assets;
    draft.draft = true;
    await assert.rejects(run('release-state', ['publish', 'dist'], {TAG: draft.tag_name}), /Public release asset inventory or digests differ/);
    assert.equal(draft.draft, false);
  }
});
