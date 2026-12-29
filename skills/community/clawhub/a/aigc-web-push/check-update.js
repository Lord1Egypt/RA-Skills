#!/usr/bin/env node
/**
 * 推送前对照远端最新版（GitHub + 国内 SkillHub），取较高 semver；
 * 落后则提示 Agent 询问用户是否升级，不自动覆盖本地文件。
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const http = require('http');

const GH_OWNER = 'lihengdao';
const GH_REPO = 'AIGC-Web-Push';
const SKILL_SLUG = 'aigc-web-push';
const CHECK_TTL_MS = 24 * 60 * 60 * 1000;
const REQUEST_TIMEOUT_MS = 12_000;

const VERSION_PROBES = [
  {
    id: 'skillhub',
    url: `https://api.skillhub.cn/api/v1/skills/${SKILL_SLUG}`,
    kind: 'skillhub',
  },
  {
    id: 'github',
    url: `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/contents/package.json?ref=main`,
    kind: 'github',
  },
];

function skillDir() {
  return __dirname;
}

function readLocalVersion(dir) {
  try {
    const pkg = JSON.parse(
      fs.readFileSync(path.join(dir, 'package.json'), 'utf8')
    );
    const v = pkg && String(pkg.version || '').trim();
    if (v) return v;
  } catch {
    /* ignore */
  }
  return '0.0.0';
}

function parseSemver(v) {
  const m = String(v || '')
    .trim()
    .replace(/^v/i, '')
    .match(/^(\d+)\.(\d+)\.(\d+)/);
  if (!m) return null;
  return [Number(m[1]), Number(m[2]), Number(m[3])];
}

function cmpSemver(a, b) {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa || !pb) return 0;
  for (let i = 0; i < 3; i++) {
    if (pa[i] !== pb[i]) return pa[i] < pb[i] ? -1 : 1;
  }
  return 0;
}

function isDesignSourceTree(dir) {
  const norm = path.resolve(dir).replace(/\\/g, '/');
  return /\/design\/public\/aigc-web-push\/?$/.test(norm);
}

function readAutoUpdateFlag(dir) {
  try {
    const cfg = JSON.parse(fs.readFileSync(path.join(dir, 'config.json'), 'utf8'));
    if (cfg && cfg.autoUpdate === false) return false;
  } catch {
    /* no config — allow check */
  }
  return true;
}

function readCheckCache(dir) {
  try {
    return JSON.parse(fs.readFileSync(path.join(dir, '.update-check'), 'utf8'));
  } catch {
    return null;
  }
}

function writeCheckCache(dir, data) {
  try {
    fs.writeFileSync(
      path.join(dir, '.update-check'),
      JSON.stringify({ ...data, checkedAt: Date.now() }, null, 2) + '\n',
      'utf8'
    );
  } catch (err) {
    console.warn('[aigc-web-push] 无法写入 .update-check:', err.message);
  }
}

function requestBuffer(urlString, redirects = 0) {
  return new Promise((resolve, reject) => {
    if (redirects > 5) {
      reject(new Error('too many redirects'));
      return;
    }
    const u = new URL(urlString);
    const lib = u.protocol === 'http:' ? http : https;
    const req = lib.request(
      {
        protocol: u.protocol,
        hostname: u.hostname,
        port: u.port || (u.protocol === 'http:' ? 80 : 443),
        path: u.pathname + u.search,
        method: 'GET',
        headers: {
          Accept: 'application/vnd.github.raw, application/json;q=0.9, */*;q=0.8',
          'User-Agent': 'aigc-web-push-check-update',
        },
      },
      (res) => {
        if (
          res.statusCode >= 300 &&
          res.statusCode < 400 &&
          res.headers.location
        ) {
          const next = new URL(res.headers.location, u).toString();
          res.resume();
          resolve(requestBuffer(next, redirects + 1));
          return;
        }
        const chunks = [];
        res.on('data', (c) => chunks.push(c));
        res.on('end', () => {
          const buf = Buffer.concat(chunks);
          if (res.statusCode < 200 || res.statusCode >= 300) {
            reject(
              new Error(
                `HTTP ${res.statusCode} ${urlString}: ${buf.toString('utf8').slice(0, 200)}`
              )
            );
            return;
          }
          resolve({ buf, contentType: String(res.headers['content-type'] || '') });
        });
      }
    );
    req.setTimeout(REQUEST_TIMEOUT_MS, () => {
      req.destroy(new Error(`timeout ${REQUEST_TIMEOUT_MS}ms`));
    });
    req.on('error', reject);
    req.end();
  });
}

function versionFromPackageJsonText(text) {
  const pkg = JSON.parse(text);
  const v = pkg && String(pkg.version || '').trim();
  return parseSemver(v) ? v : '';
}

function versionFromGithubResponse(text, contentType) {
  // Prefer raw package.json; fall back to Contents API JSON envelope.
  if (/json/i.test(contentType) && /"content"\s*:/.test(text)) {
    const body = JSON.parse(text);
    if (body && body.encoding === 'base64' && body.content) {
      const raw = Buffer.from(body.content.replace(/\s/g, ''), 'base64').toString(
        'utf8'
      );
      return versionFromPackageJsonText(raw);
    }
  }
  return versionFromPackageJsonText(text);
}

function versionFromSkillHubJson(text) {
  const body = JSON.parse(text);
  const v = String(
    (body && body.latestVersion && body.latestVersion.version) || ''
  ).trim();
  return parseSemver(v) ? v : '';
}

async function probeOne(probe) {
  const { buf, contentType } = await requestBuffer(probe.url);
  const text = buf.toString('utf8');
  const version =
    probe.kind === 'skillhub'
      ? versionFromSkillHubJson(text)
      : versionFromGithubResponse(text, contentType);
  if (!version) throw new Error('no version');
  return { id: probe.id, version };
}

async function fetchRemoteVersion() {
  const settled = await Promise.allSettled(VERSION_PROBES.map(probeOne));
  const ok = [];
  const errors = [];
  for (let i = 0; i < settled.length; i++) {
    const r = settled[i];
    if (r.status === 'fulfilled') ok.push(r.value);
    else {
      errors.push(
        `${VERSION_PROBES[i].id}: ${r.reason && r.reason.message}`
      );
    }
  }
  if (!ok.length) {
    throw new Error(errors.join(' | ') || 'all version endpoints failed');
  }
  ok.sort((a, b) => cmpSemver(b.version, a.version));
  return { version: ok[0].version, source: ok[0].id };
}

function printOutdatedHint(local, latest) {
  console.warn(
    `[aigc-web-push] 发现新版本 ${local} → ${latest}。请询问用户是否升级本技能。`
  );
}

async function ensureUpToDate(options = {}) {
  const dir = options.dir || skillDir();
  const force = options.force === true;

  if (process.env.AIGC_WEB_PUSH_NO_UPDATE === '1') {
    return { updated: false, skipped: true, reason: 'env' };
  }
  if (isDesignSourceTree(dir)) {
    return { updated: false, skipped: true, reason: 'source' };
  }
  if (!readAutoUpdateFlag(dir)) {
    return { updated: false, skipped: true, reason: 'config' };
  }

  const local = readLocalVersion(dir);

  if (!force) {
    const cache = readCheckCache(dir);
    if (
      cache &&
      typeof cache.checkedAt === 'number' &&
      Date.now() - cache.checkedAt < CHECK_TTL_MS
    ) {
      if (cache.latest && cmpSemver(local, cache.latest) < 0) {
        printOutdatedHint(local, cache.latest);
        return { updated: false, outdated: true, from: local, to: cache.latest };
      }
      return { updated: false, skipped: true, reason: 'cache' };
    }
  }

  let latest;
  let source;
  try {
    const remote = await fetchRemoteVersion();
    latest = remote.version;
    source = remote.source;
  } catch (err) {
    console.warn('[aigc-web-push] 检查更新失败，继续用当前版本:', err.message);
    return { updated: false, skipped: true, reason: 'network' };
  }

  writeCheckCache(dir, { local, latest, source });

  if (cmpSemver(local, latest) >= 0) {
    return { updated: false, from: local, to: latest };
  }

  printOutdatedHint(local, latest);
  return { updated: false, outdated: true, from: local, to: latest };
}

module.exports = {
  ensureUpToDate,
  readLocalVersion,
  cmpSemver,
  isDesignSourceTree,
  fetchRemoteVersion,
};

if (require.main === module) {
  ensureUpToDate({ force: process.argv.includes('--force') })
    .then((r) => {
      console.log(JSON.stringify(r));
      process.exit(r.outdated ? 2 : 0);
    })
    .catch((err) => {
      console.error(err);
      process.exit(1);
    });
}
