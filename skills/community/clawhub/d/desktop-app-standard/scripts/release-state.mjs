// Shared by both GitHub release workflows. Only publish a verified draft by ID.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { versionFromTag } from './release-version.mjs';

const { TAG, GH_TOKEN, GITHUB_REPOSITORY, SOURCE_COMMIT, RELEASE_ID } = process.env;
const endpoint = String(process.env.GITHUB_API_URL) + '/repos/' + GITHUB_REPOSITORY + '/releases';

async function api(resource, { optional = false, body } = {}) {
  const response = await fetch(endpoint + resource, {
    method: body ? 'PATCH' : 'GET',
    headers: { Authorization: 'Bearer ' + GH_TOKEN, 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
  });
  if (optional && response.status === 404) return null;
  if (!response.ok) throw new Error('Release API ' + resource + ': HTTP ' + response.status);
  return response.json();
}

function verifyRemoteTag() {
  const ref = 'refs/tags/' + TAG;
  const output = execFileSync('git', ['ls-remote', '--exit-code', 'origin', ref, ref + '^{}'], { encoding: 'utf8' });
  const refs = new Map(output.trim().split(/\r?\n/).map(line => line.split('\t').reverse()));
  if ((refs.get(ref + '^{}') ?? refs.get(ref)) !== SOURCE_COMMIT) throw new Error('Tag moved after validation');
}

function shouldAdvanceLatest(currentTag) {
  if (TAG.includes('-')) return false;
  if (!currentTag) return true;
  const current = versionFromTag(currentTag, 'electron').split('.').map(BigInt);
  const candidate = versionFromTag(TAG, 'electron').split('.').map(BigInt);
  const difference = candidate.findIndex((part, i) => part !== current[i]);
  return difference !== -1 && candidate[difference] > current[difference];
}

async function verifyUpload(directory, assets) {
  if (!fs.lstatSync(directory).isDirectory()) throw new Error('Expected a build directory');
  const files = fs.readdirSync(directory);
  if (!files.length) throw new Error('Empty build inventory');
  if (files.length !== assets.length) throw new Error('Draft asset inventory differs from this build');
  for (const name of files) {
    const asset = assets.find(a => a.name === name);
    if (!fs.lstatSync(path.join(directory, name)).isFile() || asset?.state !== 'uploaded') {
      throw new Error('Expected a regular file and completed upload: ' + name);
    }
    const hash = createHash('sha256');
    for await (const chunk of fs.createReadStream(path.join(directory, name))) hash.update(chunk);
    if (asset.digest !== 'sha256:' + hash.digest('hex')) {
      throw new Error('Draft asset differs from this build: ' + name);
    }
  }
}

function verifyChecksums(manifest, assets) {
  if (!fs.lstatSync(manifest).isFile()) throw new Error('Expected a regular checksum file');
  const file = fs.readFileSync(manifest);
  const name = path.basename(manifest);
  const text = file.toString('utf8');
  if (!text.endsWith('\n') || text.includes('\r')) throw new Error('Expected an LF-terminated checksum manifest');
  const expected = new Map([[name, 'sha256:' + createHash('sha256').update(file).digest('hex')]]);
  for (const row of text.slice(0, -1).split('\n')) {
    const match = /^([0-9a-f]{64})  (?:\.\/)?([^/\\\r\n]+)$/i.exec(row);
    if (!match || expected.has(match[2])) throw new Error('Invalid or duplicate checksum manifest entry');
    expected.set(match[2], 'sha256:' + match[1].toLowerCase());
  }
  if (assets.length !== expected.size || new Set(assets.map(asset => asset.name)).size !== expected.size) {
    throw new Error('Draft asset inventory differs from the verified checksum manifest');
  }
  for (const asset of assets) {
    if (asset.state !== 'uploaded' || !expected.has(asset.name) || expected.get(asset.name) !== asset.digest) {
      throw new Error('Draft asset differs from the verified checksum manifest: ' + asset.name);
    }
  }
}

async function main() {
  versionFromTag(TAG, 'tauri');
  verifyRemoteTag();
  const [command, input, manifest, ...extra] = process.argv.slice(2);
  if (command === 'guard') {
    const release = await api('/tags/' + TAG, { optional: true });
    if (release && !release.draft) throw new Error('Release already public; use a new version');
    return;
  }
  if (command !== 'publish' || !/^\d+$/.test(RELEASE_ID ?? '')) throw new Error('Expected a draft release ID');
  if (!input || extra.length || (input === '--checksums' ? !manifest : manifest || input?.startsWith('--'))) {
    throw new Error('Expected publish <directory> or publish --checksums <file>');
  }
  const draft = await api('/' + RELEASE_ID);
  if (String(draft.id) !== RELEASE_ID || draft.draft !== true || draft.tag_name !== TAG || draft.prerelease !== TAG.includes('-')) {
    throw new Error('Expected the unpublished draft for this tag and channel');
  }
  if (input === '--checksums') verifyChecksums(manifest, draft.assets);
  else await verifyUpload(input, draft.assets);
  const previous = await api('/latest', { optional: true });
  const advance = shouldAdvanceLatest(previous?.tag_name);
  verifyRemoteTag();
  await api('/' + RELEASE_ID, { body: { draft: false, make_latest: String(advance) } });
  const published = await api('/tags/' + TAG);
  if (published.id !== draft.id || published.tag_name !== TAG || published.draft !== false || published.prerelease !== draft.prerelease) {
    throw new Error('Public release does not match the verified draft');
  }
  const draftDigests = new Map(draft.assets.map(asset => [asset.name, asset.digest]));
  if (published.assets.length !== draftDigests.size ||
      new Set(published.assets.map(asset => asset.name)).size !== draftDigests.size ||
      published.assets.some(asset => asset.state !== 'uploaded' || !draftDigests.has(asset.name) || draftDigests.get(asset.name) !== asset.digest)) {
    throw new Error('Public release asset inventory or digests differ from the verified draft');
  }
  const latest = await api('/latest', { optional: true });
  if ((latest?.tag_name ?? null) !== (advance ? TAG : previous?.tag_name ?? null)) {
    throw new Error('Unexpected Latest release after publication');
  }
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
