/**
 * Which site a workspace belongs to, and where that answer is remembered.
 *
 * A user asking "how does my site score" has not typed a URL. An audit tool that
 * demands one pushes the agent into inventing a target, which is how a
 * third-party site ends up being crawled by accident. So the site is resolved
 * from the project, and — once known, whether inferred or supplied by the user —
 * remembered so the next question needs no URL either.
 *
 * Reading order, most authoritative first:
 *  1. `package.json` → `dshGeo.site`. Committed with the project, so the team
 *     shares it and a change shows up in review.
 *  2. `.dsh-geo/site.json`, `.dsh-geo/site`. Local only, for projects without a
 *     `package.json`.
 *  3. Nginx / Caddy config: `server_name`, then `root`. Declared deployment
 *     facts, which is why they outrank the heuristics below.
 *  4. `CNAME` — a GitHub Pages custom domain.
 *  5. `package.json` → `homepage`, then `repository`. Weakest: a homepage is
 *     often docs or a repository page rather than the site itself.
 *
 * Writing goes to the first writable location: `package.json` when the project
 * has one, otherwise `.dsh-geo/site.json`. Nothing is ever written to a file the
 * project does not already own.
 *
 * A project that publishes no site — a library, a CLI, this plugin itself — is a
 * legitimate outcome. Resolution returns `null` and the caller must say so
 * instead of auditing something adjacent.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

/** Hosts that serve source code, not the published site. */
const CODE_HOSTS = new Set([
  'github.com', 'gitlab.com', 'bitbucket.org', 'codeberg.org', 'gitee.com',
  'ssh.dev.azure.com', 'dev.azure.com', 'npmjs.com', 'www.npmjs.com',
]);

/** Where a resolved site came from, in the order they are trusted. */
export const SITE_SOURCES = [
  'package.json dshGeo.site',
  '.dsh-geo/site.json',
  '.dsh-geo/site',
  'nginx server_name',
  'nginx root',
  'caddy site address',
  'CNAME',
  'package.json homepage',
  'package.json repository',
  'package.json repository (GitHub Pages convention)',
];

function normalize(value) {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (trimmed === '') return null;
  try {
    const url = new URL(trimmed);
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return null;
    // A bare repository or registry URL is not an addressable site.
    if (isCodeHost(url.href)) return null;
    return url.href;
  } catch {
    return null;
  }
}

function isCodeHost(value) {
  try {
    return CODE_HOSTS.has(new URL(value).hostname.replace(/^www\./, ''));
  } catch {
    return false;
  }
}

async function readFileOrNull(file) {
  try {
    return await fs.readFile(file, 'utf8');
  } catch {
    return null;
  }
}

async function readJsonOrNull(file) {
  const text = await readFileOrNull(file);
  if (text === null) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

/** Recursively list files below `dir`, skipping dependency and build output. */
async function listFiles(dir, depth = 3, found = []) {
  if (depth < 0) return found;
  let entries;
  try {
    entries = await fs.readdir(dir, { withFileTypes: true });
  } catch {
    return found;
  }
  for (const entry of entries) {
    if (entry.name === 'node_modules' || entry.name === '.git' || entry.name === 'dist') continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) await listFiles(full, depth - 1, found);
    else found.push(full);
  }
  return found;
}

/**
 * Extract the public address from a web-server config.
 *
 * Only plain-text declarations are read: `server_name` and `root` in Nginx,
 * the site address block in a Caddyfile. This is deliberately shallow — it is a
 * hint from a deployment file, not a config parser, and a wrong guess is worse
 * than no answer.
 */
function hostsFromServerConfig(text, kind) {
  const hosts = [];
  if (kind === 'nginx') {
    for (const match of text.matchAll(/^\s*server_name\s+([^;]+);/gm)) {
      for (const candidate of match[1].split(/\s+/)) {
        const host = candidate.trim().replace(/^["']|["']$/g, '');
        if (/^[a-z0-9*.-]+\.[a-z]{2,}$/i.test(host) && !host.includes('*')) hosts.push(host);
      }
    }
  }
  if (kind === 'caddy') {
    for (const match of text.matchAll(/^\s*(?:https?:\/\/)?([a-z0-9.-]+\.[a-z]{2,})\s*\{/gim)) {
      hosts.push(match[1]);
    }
  }
  return hosts;
}

/**
 * @param {string} cwd - Workspace root.
 * @returns {Promise<{url: string, source: string, confidence: 'high'|'low'}|null>}
 *   Resolved site, or null when the project does not publish one. `high` means
 *   a declaration or a deployment fact; `low` means package metadata, which the
 *   caller must confirm with the user rather than act on.
 */
export async function inferSiteUrl(cwd) {
  // 1. Committed declaration.
  const manifest = await readJsonOrNull(path.join(cwd, 'package.json'));
  const declared = normalize(manifest?.dshGeo?.site);
  if (declared) return { url: declared, source: 'package.json dshGeo.site', confidence: 'high' };

  // 2. Local declaration for projects without a package.json.
  const localJson = await readJsonOrNull(path.join(cwd, '.dsh-geo', 'site.json'));
  if (localJson) {
    const url = normalize(localJson?.url ?? localJson);
    if (url) return { url, source: '.dsh-geo/site.json', confidence: 'high' };
  }
  const localPlain = await readFileOrNull(path.join(cwd, '.dsh-geo', 'site'));
  if (localPlain) {
    const url = normalize(localPlain.split('\n')[0]);
    if (url) return { url, source: '.dsh-geo/site', confidence: 'high' };
  }

  // 3. Deployment config. `server_name` is the public host; `root` is a
  // document root and only used when no server block names a host.
  const files = await listFiles(cwd);
  const nginxFiles = files.filter((file) => /\.conf$/i.test(file) && /nginx|sites-available|sites-enabled|conf\.d/i.test(file));
  for (const file of nginxFiles) {
    const text = await readFileOrNull(file);
    if (!text) continue;
    const hosts = hostsFromServerConfig(text, 'nginx');
    if (hosts.length > 0) {
      return { url: `https://${hosts[0]}/`, source: 'nginx server_name', confidence: 'high' };
    }
  }
  const caddyFile = files.find((file) => /(^|\/)Caddyfile$/i.test(file));
  if (caddyFile) {
    const text = await readFileOrNull(caddyFile);
    const hosts = text ? hostsFromServerConfig(text, 'caddy') : [];
    if (hosts.length > 0) {
      return { url: `https://${hosts[0]}/`, source: 'caddy site address', confidence: 'high' };
    }
  }

  // 4. GitHub Pages custom domain.
  const cname = await readFileOrNull(path.join(cwd, 'CNAME'));
  if (cname) {
    const host = cname.split('\n')[0].trim();
    if (/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(host)) {
      return { url: `https://${host}/`, source: 'CNAME', confidence: 'high' };
    }
  }

  // 5. Weakest: package metadata. A homepage is often docs, a repository page,
  // or a registry listing rather than the deployed site.
  if (manifest) {
    const homepage = normalize(manifest.homepage);
    if (homepage) return { url: homepage, source: 'package.json homepage', confidence: 'low' };

    const repo = manifest.repository;
    const repoUrl = normalize(typeof repo === 'string' ? repo : repo?.url);
    if (repoUrl) return { url: repoUrl, source: 'package.json repository', confidence: 'low' };

    const pages = pagesUrlFromRepository(repo);
    if (pages) return pages;
  }

  return null;
}

/**
 * `https://github.com/<owner>/<repo>` → `https://<owner>.github.io/<repo>/`.
 *
 * Only for github.com; a project hosted elsewhere has no Pages convention to
 * infer from, and guessing a deployment URL would be inventing one.
 */
function pagesUrlFromRepository(repository) {
  const raw = typeof repository === 'string' ? repository : repository?.url;
  if (typeof raw !== 'string') return null;
  const cleaned = raw.replace(/^git\+/, '').replace(/\.git$/, '');
  let parsed;
  try {
    parsed = new URL(cleaned);
  } catch {
    return null;
  }
  if (parsed.hostname.replace(/^www\./, '') !== 'github.com') return null;
  const [owner, repo] = parsed.pathname.split('/').filter(Boolean);
  if (!owner || !repo) return null;
  return {
    url: `https://${owner}.github.io/${repo}/`,
    source: 'package.json repository (GitHub Pages convention)',
    confidence: 'low',
  };
}

/**
 * Remember the site for this project.
 *
 * `package.json` wins when the project has one: it is committed, so the team
 * shares the answer and a change shows up in review. Otherwise the local store
 * holds it. Nothing else is created.
 *
 * @param {string} cwd
 * @param {string} url - Absolute http(s) URL.
 * @returns {Promise<{path: string, source: string}>} Where it was written.
 */
export async function rememberSiteUrl(cwd, url) {
  const normalized = normalize(url);
  if (!normalized) throw new Error('site url must be an absolute http(s) URL');

  const manifestPath = path.join(cwd, 'package.json');
  const manifestText = await readFileOrNull(manifestPath);
  if (manifestText !== null) {
    let manifest;
    try {
      manifest = JSON.parse(manifestText);
    } catch {
      throw new Error('package.json is not valid JSON, so the site cannot be recorded there');
    }
    // Preserve everything else verbatim; only this key is ours to own.
    manifest.dshGeo = { ...(manifest.dshGeo ?? {}), site: normalized };
    await fs.writeFile(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
    return { path: 'package.json', source: 'package.json dshGeo.site' };
  }

  const storeDir = path.join(cwd, '.dsh-geo');
  await fs.mkdir(storeDir, { recursive: true });
  await fs.writeFile(
    path.join(storeDir, 'site.json'),
    `${JSON.stringify({ url: normalized }, null, 2)}\n`,
    'utf8',
  );
  return { path: '.dsh-geo/site.json', source: '.dsh-geo/site.json' };
}
