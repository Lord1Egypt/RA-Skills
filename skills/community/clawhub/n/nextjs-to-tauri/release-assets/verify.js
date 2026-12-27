import fs from 'node:fs';
import { isDeepStrictEqual } from 'node:util';
import path from 'node:path';
import { hashFile, platformForTarget, readJson, requireValue, safeName } from './common.js';
import { verifyFeed } from './feed.js';
export async function verifyEvidence({directory, evidence, targets, version, repo, tag, commit, runId, assets, preferNsis = false}) {
  requireValue(tag === 'v' + version, 'Tag and built app version mismatch');
  requireValue(targets.length > 0 && evidence.length === targets.length && new Set(evidence.map(item => item.target)).size === targets.length, 'Missing or duplicate target evidence');
  const published = new Map(assets.map(asset => [asset.name, asset]));
  requireValue(published.size === assets.length, 'Duplicate release asset');
  const expected = new Set();
  const platforms = {};
  for (const item of evidence) {
    requireValue(targets.includes(item.target) && item.version === version && item.tag === tag && item.repo === repo &&
      item.commit === commit && String(item.runId) === String(runId), 'Evidence source or version mismatch');
    const platform = platformForTarget(item.target);
    requireValue(item.files.length > 0 && item.platforms[platform], 'Incomplete target evidence');
    for (const file of item.files) {
      requireValue(safeName(file.name) && /^[a-f0-9]{64}$/.test(file.sha256), 'Invalid evidence file');
      requireValue(!expected.has(file.name), ("Duplicate build asset " + (file.name)));
      requireValue(published.get(file.name)?.digest?.toLowerCase() === 'sha256:' + file.sha256,
        'Draft asset digest differs from evidence: ' + file.name);
      expected.add(file.name);
    }
    for (const [key, entry] of Object.entries(item.platforms)) {
      requireValue(key === platform || key.startsWith(platform + '-'), 'Updater platform differs from build target: ' + key);
      requireValue(!platforms[key], ("Duplicate updater platform " + (key)));
      platforms[key] = entry;
    }
  }
  const actual = fs.readdirSync(directory).filter(name => name !== 'SHA256SUMS').sort();
  const remote = [...published.keys()].filter(name => name !== 'SHA256SUMS').sort();
  requireValue(isDeepStrictEqual(actual, [...expected, 'latest.json'].sort()) &&
    isDeepStrictEqual(remote, actual), 'Draft asset set differs from this build');
  for (const name of actual) {
    const asset = published.get(name);
    const local = path.join(directory, name);
    const stat = fs.lstatSync(local);
    requireValue(stat.isFile(), 'Invalid draft file: ' + name);
    requireValue(asset.size === undefined || asset.size === stat.size, 'Draft size mismatch: ' + name);
    requireValue(asset.digest?.toLowerCase() === 'sha256:' + await hashFile(local), 'Draft digest mismatch: ' + name);
  }
  const feed = readJson(path.join(directory, 'latest.json'));
  requireValue(JSON.stringify(Object.keys(feed.platforms).sort()) === JSON.stringify(Object.keys(platforms).sort()), 'Updater platform set differs from build evidence');
  for (const [key, entry] of Object.entries(platforms)) requireValue(isDeepStrictEqual(feed.platforms[key], entry), ("Updater entry changed: " + (key)));
  const signatures = new Map([...expected].filter(name => name.endsWith('.sig')).map(name => [name, fs.readFileSync(path.join(directory, name), 'utf8')]));
  for (const item of evidence) {
    const files = new Set(item.files.map(file => file.name));
    verifyFeed({...feed, platforms: item.platforms}, {version, repo, tag, assets, files, signatures, preferNsis});
  }
}
