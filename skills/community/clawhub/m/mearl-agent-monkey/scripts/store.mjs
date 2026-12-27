import { createHash, randomUUID } from 'node:crypto';
import {
  existsSync,
  mkdirSync,
  openSync,
  closeSync,
  readFileSync,
  readdirSync,
  renameSync,
  rmSync,
  statSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import { homedir } from 'node:os';
import { dirname, isAbsolute, join, resolve } from 'node:path';
import {
  computePendingPermissions,
  determineTargetWorld,
  explainScriptMatch,
  extractRequiredPermissions,
  isValidMatchPattern,
  parseUserScriptMetadata,
  validateUserScript,
} from './userscript.mjs';

const MAX_LOGS = 500;
const MAX_SCRIPT_BYTES = 512 * 1024;
const MAX_STORAGE_BYTES = 2 * 1024 * 1024;
const MAX_DEP_BYTES = 2 * 1024 * 1024;
const TRANSFER_TTL_MS = 10 * 60 * 1000;

export function getStoreDir() {
  const custom = process.env.MEARL_AGENT_MONKEY_DIR?.trim();
  return custom ? resolve(custom) : join(homedir(), '.mearl', 'agent-monkey');
}

function ensureDir(dir) {
  mkdirSync(dir, { recursive: true });
}

function writeFileAtomic(filePath, content) {
  ensureDir(dirname(filePath));
  const tmp = `${filePath}.${process.pid}.${randomUUID().slice(0, 8)}.tmp`;
  writeFileSync(tmp, content, 'utf8');
  renameSync(tmp, filePath);
}

function readJson(filePath, fallback) {
  try {
    return JSON.parse(readFileSync(filePath, 'utf8'));
  } catch {
    return fallback;
  }
}

function isPidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

function withWriteLock(dir, fn) {
  ensureDir(dir);
  const lockFile = join(dir, 'write.lock');
  const deadline = Date.now() + 5000;
  while (true) {
    try {
      const fd = openSync(lockFile, 'wx');
      try {
        writeFileSync(fd, JSON.stringify({ pid: process.pid, time: Date.now() }));
      } finally {
        closeSync(fd);
      }
      break;
    } catch (error) {
      if (error?.code !== 'EEXIST') throw error;
      const existing = readJson(lockFile, null);
      if (existing && !isPidAlive(existing.pid)) {
        try {
          unlinkSync(lockFile);
          continue;
        } catch {
          // retry
        }
      }
      if (Date.now() >= deadline) throw new Error('STORE_LOCKED: Timed out waiting for store lock');
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 25);
    }
  }
  try {
    return fn();
  } finally {
    try {
      unlinkSync(lockFile);
    } catch {
      // ignore
    }
  }
}

function defaultManifest() {
  return {
    version: 1,
    globalEnabled: true,
    scripts: [],
  };
}

function readManifest(dir) {
  const data = readJson(join(dir, 'manifest.json'), null);
  if (!data || typeof data !== 'object' || !Array.isArray(data.scripts)) return defaultManifest();
  return {
    version: 1,
    globalEnabled: data.globalEnabled !== false,
    scripts: data.scripts,
  };
}

function writeManifest(dir, manifest) {
  writeFileAtomic(join(dir, 'manifest.json'), JSON.stringify(manifest, null, 2));
}

function scriptCodePath(dir, id) {
  return join(dir, 'scripts', `${id}.user.js`);
}

function scriptStoragePath(dir, id) {
  return join(dir, 'storage', `${id}.json`);
}

function depCachePath(dir, url) {
  const hash = createHash('sha256').update(url).digest('hex').slice(0, 32);
  return join(dir, 'cache', `${hash}.dat`);
}

function logsPath(dir) {
  return join(dir, 'logs.json');
}

function readScriptCode(dir, id) {
  try {
    return readFileSync(scriptCodePath(dir, id), 'utf8');
  } catch {
    return '';
  }
}

function assertAllowedFields(input, allowed) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) return;
  for (const key of Object.keys(input)) {
    if (!allowed.includes(key)) throw new Error(`INVALID_INPUT: Unknown field "${key}"`);
  }
}

function assertValidId(id) {
  if (typeof id !== 'string' || !/^[a-zA-Z0-9._-]{1,64}$/.test(id)) {
    throw new Error('INVALID_ID: Script ID must be 1-64 alphanumeric, dot, underscore or hyphen characters');
  }
}

function sanitizeOverrides(overrides) {
  if (overrides === undefined) return undefined;
  if (!overrides || typeof overrides !== 'object' || Array.isArray(overrides)) {
    throw new Error('INVALID_INPUT: overrides must be an object');
  }
  assertAllowedFields(overrides, ['matches', 'excludeMatches', 'excludes']);
  const out = {};
  for (const key of ['matches', 'excludeMatches']) {
    if (overrides[key] !== undefined) {
      if (!Array.isArray(overrides[key]) || !overrides[key].every(isValidMatchPattern)) {
        throw new Error(`INVALID_INPUT: overrides.${key} must contain valid match patterns`);
      }
      out[key] = [...new Set(overrides[key].map(s => s.trim()))];
    }
  }
  if (overrides.excludes !== undefined) {
    if (!Array.isArray(overrides.excludes) || !overrides.excludes.every(v => typeof v === 'string')) {
      throw new Error('INVALID_INPUT: overrides.excludes must be an array of strings');
    }
    out.excludes = [...new Set(overrides.excludes.map(s => s.trim()).filter(Boolean))];
  }
  return out;
}

function parseSriFragment(rawUrl) {
  const hashIndex = rawUrl.indexOf('#');
  if (hashIndex === -1) return { cleanUrl: rawUrl, sri: null };
  const cleanUrl = rawUrl.slice(0, hashIndex);
  const fragment = rawUrl.slice(hashIndex + 1);
  const match = fragment.match(/(sha256|sha384|sha512|md5)=([a-fA-F0-9]+|[A-Za-z0-9+/=]+)/);
  if (!match) return { cleanUrl: rawUrl, sri: null };
  return { cleanUrl, sri: { algorithm: match[1].toLowerCase(), expected: match[2] } };
}

function verifySri(buffer, sri) {
  if (!sri) return true;
  const hex = createHash(sri.algorithm).update(buffer).digest('hex');
  if (hex.toLowerCase() === sri.expected.toLowerCase()) return true;
  const b64 = createHash(sri.algorithm).update(buffer).digest('base64');
  return b64 === sri.expected;
}

export async function fetchAndCacheDependencies(dir, metadata, options = {}) {
  const refresh = options.refresh === true;
  const requires = [];
  const resources = [];

  for (const rawUrl of metadata.requires ?? []) {
    const { cleanUrl, sri } = parseSriFragment(rawUrl);
    const cacheFile = depCachePath(dir, rawUrl);
    if (!refresh && existsSync(cacheFile)) {
      requires.push({
        url: rawUrl,
        status: 'cached',
        bytes: statSync(cacheFile).size,
        fetchedAt: statSync(cacheFile).mtimeMs,
      });
      continue;
    }
    try {
      const response = await fetch(cleanUrl, { redirect: 'follow' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const buffer = Buffer.from(await response.arrayBuffer());
      if (buffer.length > MAX_DEP_BYTES) throw new Error('Dependency exceeds 2 MiB limit');
      if (!verifySri(buffer, sri)) {
        requires.push({ url: rawUrl, status: 'sri_mismatch', error: 'SRI checksum mismatch' });
        continue;
      }
      writeFileAtomic(cacheFile, buffer.toString('utf8'));
      requires.push({ url: rawUrl, status: 'cached', bytes: buffer.length, fetchedAt: Date.now() });
    } catch (error) {
      requires.push({ url: rawUrl, status: 'failed', error: String(error?.message ?? error) });
    }
  }

  for (const res of metadata.resources ?? []) {
    const { cleanUrl, sri } = parseSriFragment(res.url);
    const cacheFile = depCachePath(dir, res.url);
    if (!refresh && existsSync(cacheFile)) {
      resources.push({
        name: res.name,
        url: res.url,
        status: 'cached',
        bytes: statSync(cacheFile).size,
        fetchedAt: statSync(cacheFile).mtimeMs,
      });
      continue;
    }
    try {
      const response = await fetch(cleanUrl, { redirect: 'follow' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const buffer = Buffer.from(await response.arrayBuffer());
      if (buffer.length > MAX_DEP_BYTES) throw new Error('Resource exceeds 2 MiB limit');
      if (!verifySri(buffer, sri)) {
        resources.push({
          name: res.name,
          url: res.url,
          status: 'sri_mismatch',
          error: 'SRI checksum mismatch',
        });
        continue;
      }
      const contentType = response.headers.get('content-type') || 'text/plain; charset=utf-8';
      writeFileAtomic(
        cacheFile,
        JSON.stringify({ contentType, base64: buffer.toString('base64') }),
      );
      resources.push({
        name: res.name,
        url: res.url,
        status: 'cached',
        bytes: buffer.length,
        fetchedAt: Date.now(),
      });
    } catch (error) {
      resources.push({
        name: res.name,
        url: res.url,
        status: 'failed',
        error: String(error?.message ?? error),
      });
    }
  }

  return { requires, resources };
}

export function readCachedRequire(dir, rawUrl) {
  try {
    return readFileSync(depCachePath(dir, rawUrl), 'utf8');
  } catch {
    return null;
  }
}

export function readCachedResource(dir, rawUrl) {
  const data = readJson(depCachePath(dir, rawUrl), null);
  if (!data || typeof data.base64 !== 'string') return null;
  const contentType = data.contentType || 'text/plain; charset=utf-8';
  return {
    text: Buffer.from(data.base64, 'base64').toString('utf8'),
    dataUrl: `data:${contentType};base64,${data.base64}`,
  };
}

function buildRecordView(dir, entry, options = {}) {
  const code = readScriptCode(dir, entry.id);
  const metadata = parseUserScriptMetadata(code);
  const world = determineTargetWorld(metadata);
  const requiredPermissions = extractRequiredPermissions(metadata);
  const approvedPermissions = entry.approvedPermissions ?? {
    mainWorld: false,
    sensitiveGrants: [],
    connectHosts: [],
  };
  const pendingPermissions = computePendingPermissions(requiredPermissions, approvedPermissions);

  const summary = {
    id: entry.id,
    name: metadata.name || entry.id,
    namespace: metadata.namespace || '',
    version: metadata.version || '0.1.0',
    description: metadata.description || '',
    author: metadata.author || '',
    icon: metadata.icon || '',
    runAt: metadata.runAt,
    world,
    matches: [...metadata.matches, ...(entry.overrides?.matches ?? [])],
    includes: metadata.includes,
    excludes: [...metadata.excludes, ...(entry.overrides?.excludes ?? [])],
    excludeMatches: [...metadata.excludeMatches, ...(entry.overrides?.excludeMatches ?? [])],
    grants: metadata.grants,
    connects: metadata.connects,
    enabled: Boolean(entry.enabled),
    revision: entry.revision,
    sourceUrl: entry.sourceUrl ?? null,
    deletedAt: entry.deletedAt ?? null,
    createdAt: entry.createdAt,
    updatedAt: entry.updatedAt,
    hasPendingPermissions: pendingPermissions.length > 0,
    pendingPermissions,
    approvedPermissions,
    requiredPermissions,
    overrides: entry.overrides ?? {},
    deps: entry.deps ?? { requires: [], resources: [] },
  };

  if (options.includeCode) {
    const lines = code.replace(/\r\n?/g, '\n').split('\n');
    const totalLines = lines.length;
    const byteLength = Buffer.byteLength(code, 'utf8');
    let slice = code;
    let truncated = false;
    if (options.lineOffset !== undefined || options.lineLimit !== undefined) {
      const start = Math.max(0, (Number(options.lineOffset) || 1) - 1);
      const limit = Math.min(2000, Math.max(1, Number(options.lineLimit) || 400));
      slice = lines.slice(start, start + limit).join('\n');
      truncated = start + limit < totalLines;
    } else if (byteLength > 128 * 1024 && !options.fullCode) {
      slice = code.slice(0, 128 * 1024);
      truncated = true;
    }
    return {
      ...summary,
      metadata,
      code: slice,
      totalLines,
      byteLength,
      truncated,
    };
  }

  return summary;
}

function compactSummary(view) {
  return {
    id: view.id,
    name: view.name,
    version: view.version,
    description: view.description,
    runAt: view.runAt,
    world: view.world,
    matches: view.matches,
    grants: view.grants,
    enabled: view.enabled,
    revision: view.revision,
    hasPendingPermissions: view.hasPendingPermissions,
    updatedAt: view.updatedAt,
  };
}

export async function resolveCodeSource(input) {
  const sources = [
    input.code !== undefined ? 'code' : null,
    input.filePath !== undefined ? 'filePath' : null,
    input.url !== undefined ? 'url' : null,
  ].filter(Boolean);
  if (sources.length !== 1) {
    throw new Error('INVALID_INPUT: Provide exactly one of code, filePath, or url');
  }
  if (input.code !== undefined) {
    if (typeof input.code !== 'string') throw new Error('INVALID_INPUT: code must be a string');
    if (Buffer.byteLength(input.code, 'utf8') > MAX_SCRIPT_BYTES) {
      throw new Error('INVALID_INPUT: Script exceeds 512 KiB limit');
    }
    return { code: input.code, sourceUrl: null };
  }
  if (input.filePath !== undefined) {
    if (typeof input.filePath !== 'string' || !isAbsolute(input.filePath)) {
      throw new Error('INVALID_INPUT: filePath must be an absolute path');
    }
    const content = readFileSync(input.filePath, 'utf8');
    if (Buffer.byteLength(content, 'utf8') > MAX_SCRIPT_BYTES) {
      throw new Error('INVALID_INPUT: Script file exceeds 512 KiB limit');
    }
    return { code: content, sourceUrl: null };
  }
  if (typeof input.url !== 'string' || !/^https?:\/\//i.test(input.url)) {
    throw new Error('INVALID_INPUT: url must be an HTTP(S) URL');
  }
  const response = await fetch(input.url, { redirect: 'follow' });
  if (!response.ok) throw new Error(`FETCH_FAILED: HTTP ${response.status} for ${input.url}`);
  const content = await response.text();
  if (Buffer.byteLength(content, 'utf8') > MAX_SCRIPT_BYTES) {
    throw new Error('INVALID_INPUT: Remote script exceeds 512 KiB limit');
  }
  return { code: content, sourceUrl: input.url };
}

export function listScripts(dir, input = {}, options = {}) {
  assertAllowedFields(input, ['query', 'enabled', 'url', 'tabId', 'offset', 'limit', 'includeDeleted']);
  const manifest = readManifest(dir);
  const includeDeleted = options.allowDeleted === true && input.includeDeleted === true;
  let items = manifest.scripts
    .filter(entry => (includeDeleted ? true : !entry.deletedAt))
    .map(entry => buildRecordView(dir, entry));

  if (typeof input.enabled === 'boolean') {
    items = items.filter(item => item.enabled === input.enabled);
  }
  if (typeof input.query === 'string' && input.query.trim()) {
    const q = input.query.trim().toLowerCase();
    items = items.filter(
      item =>
        item.name.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        item.id.toLowerCase().includes(q) ||
        item.matches.some(m => m.toLowerCase().includes(q)),
    );
  }
  if (typeof input.url === 'string' && input.url.trim()) {
    items = items.filter(item =>
      explainScriptMatch(
        {
          matches: item.matches,
          includes: item.includes,
          excludes: item.excludes,
          excludeMatches: item.excludeMatches,
        },
        input.url,
      ).matched,
    );
  }

  items.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  const total = items.length;
  const offset = Math.max(0, Number(input.offset) || 0);
  const limit = Math.min(100, Math.max(1, Number(input.limit) || 20));
  const sliced = items.slice(offset, offset + limit);
  const nextOffset = offset + limit < total ? offset + limit : null;

  return {
    globalEnabled: manifest.globalEnabled,
    scripts: options.full ? sliced : sliced.map(compactSummary),
    total,
    ...(nextOffset !== null ? { nextOffset } : {}),
  };
}

export function getScript(dir, input = {}, options = {}) {
  assertAllowedFields(input, ['id', 'lineOffset', 'lineLimit', 'includeCode']);
  assertValidId(input.id);
  const manifest = readManifest(dir);
  const entry = manifest.scripts.find(item => item.id === input.id && (!item.deletedAt || options.allowDeleted));
  if (!entry) throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
  const storage = readJson(scriptStoragePath(dir, entry.id), {});
  const view = buildRecordView(dir, entry, {
    includeCode: input.includeCode !== false,
    lineOffset: input.lineOffset,
    lineLimit: input.lineLimit,
    fullCode: options.fullCode === true,
  });
  return {
    script: {
      ...view,
      storageKeyCount: Object.keys(storage).length,
    },
  };
}

export async function createScript(dir, input = {}) {
  assertAllowedFields(input, ['id', 'code', 'filePath', 'url', 'enabled', 'dryRun', 'overrides']);
  const { code, sourceUrl } = await resolveCodeSource(input);
  const validation = validateUserScript(code);
  if (!validation.valid) {
    return {
      success: false,
      dryRun: Boolean(input.dryRun),
      validation,
    };
  }

  const overrides = sanitizeOverrides(input.overrides) ?? {};
  const required = validation.requiredPermissions;
  const pendingPermissions = computePendingPermissions(required, {});

  if (input.dryRun === true) {
    return {
      dryRun: true,
      valid: true,
      metadata: validation.metadata,
      world: validation.world,
      requiredPermissions: required,
      pendingPermissions,
      sourceUrl,
      byteLength: Buffer.byteLength(code, 'utf8'),
    };
  }

  const deps = await fetchAndCacheDependencies(dir, validation.metadata, { refresh: false });
  const id = input.id ? String(input.id) : `us_${randomUUID().slice(0, 12)}`;
  assertValidId(id);

  const created = withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    if (manifest.scripts.some(item => item.id === id && !item.deletedAt)) {
      throw new Error(`SCRIPT_EXISTS: Script "${id}" already exists`);
    }
    const now = Date.now();
    const entry = {
      id,
      revision: 1,
      enabled: input.enabled !== false,
      sourceUrl,
      overrides,
      approvedPermissions: { mainWorld: false, sensitiveGrants: [], connectHosts: [] },
      deps,
      deletedAt: null,
      createdAt: now,
      updatedAt: now,
    };
    writeFileAtomic(scriptCodePath(dir, id), code);
    manifest.scripts = manifest.scripts.filter(item => item.id !== id);
    manifest.scripts.push(entry);
    writeManifest(dir, manifest);
    return buildRecordView(dir, entry);
  });

  return { script: created, pendingPermissions: created.pendingPermissions };
}

export async function updateScript(dir, input = {}) {
  assertAllowedFields(input, [
    'id',
    'revision',
    'code',
    'filePath',
    'enabled',
    'overrides',
    'refreshDeps',
  ]);
  assertValidId(input.id);
  if (!Number.isSafeInteger(input.revision) || input.revision < 1) {
    throw new Error('INVALID_INPUT: revision must be a positive integer');
  }

  let newCode;
  if (input.code !== undefined || input.filePath !== undefined) {
    const resolved = await resolveCodeSource({
      ...(input.code !== undefined ? { code: input.code } : {}),
      ...(input.filePath !== undefined ? { filePath: input.filePath } : {}),
    });
    const validation = validateUserScript(resolved.code);
    if (!validation.valid) return { success: false, validation };
    newCode = resolved.code;
  }

  const overrides = sanitizeOverrides(input.overrides);
  let depsUpdate = null;

  const existingPreview = getScript(dir, { id: input.id, includeCode: true }, { fullCode: true }).script;
  if (existingPreview.revision !== input.revision) {
    throw new Error('SCRIPT_CONFLICT: Script changed. Reload before saving.');
  }
  const effectiveCode = newCode ?? existingPreview.code;
  if (newCode !== undefined || input.refreshDeps === true) {
    const meta = parseUserScriptMetadata(effectiveCode);
    depsUpdate = await fetchAndCacheDependencies(dir, meta, { refresh: input.refreshDeps === true });
  }

  const updated = withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const entry = manifest.scripts.find(item => item.id === input.id && !item.deletedAt);
    if (!entry) throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
    if (entry.revision !== input.revision) {
      throw new Error('SCRIPT_CONFLICT: Script changed. Reload before saving.');
    }
    if (newCode !== undefined) writeFileAtomic(scriptCodePath(dir, entry.id), newCode);
    if (typeof input.enabled === 'boolean') entry.enabled = input.enabled;
    if (overrides !== undefined) entry.overrides = overrides;
    if (depsUpdate !== null) entry.deps = depsUpdate;
    entry.revision += 1;
    entry.updatedAt = Date.now();
    writeManifest(dir, manifest);
    return buildRecordView(dir, entry);
  });

  return { script: updated, pendingPermissions: updated.pendingPermissions };
}

export function deleteScript(dir, input = {}) {
  assertAllowedFields(input, ['id', 'revision']);
  assertValidId(input.id);
  if (!Number.isSafeInteger(input.revision) || input.revision < 1) {
    throw new Error('INVALID_INPUT: revision must be a positive integer');
  }
  const deleted = withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const entry = manifest.scripts.find(item => item.id === input.id && !item.deletedAt);
    if (!entry) throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
    if (entry.revision !== input.revision) {
      throw new Error('SCRIPT_CONFLICT: Script changed. Reload before saving.');
    }
    entry.enabled = false;
    entry.deletedAt = Date.now();
    entry.revision += 1;
    entry.updatedAt = Date.now();
    writeManifest(dir, manifest);
    return buildRecordView(dir, entry);
  });
  return { deleted: true, script: compactSummary(deleted) };
}

export function restoreScript(dir, input = {}) {
  assertAllowedFields(input, ['id']);
  assertValidId(input.id);
  const restored = withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const entry = manifest.scripts.find(item => item.id === input.id && Boolean(item.deletedAt));
    if (!entry) throw new Error(`SCRIPT_NOT_FOUND: Deleted script "${input.id}" was not found`);
    entry.deletedAt = null;
    entry.revision += 1;
    entry.updatedAt = Date.now();
    writeManifest(dir, manifest);
    return buildRecordView(dir, entry);
  });
  return { script: restored };
}

export function purgeScript(dir, input = {}) {
  assertAllowedFields(input, ['id']);
  assertValidId(input.id);
  return withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const before = manifest.scripts.length;
    manifest.scripts = manifest.scripts.filter(item => item.id !== input.id);
    if (manifest.scripts.length === before) {
      throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
    }
    rmSync(scriptCodePath(dir, input.id), { force: true });
    rmSync(scriptStoragePath(dir, input.id), { force: true });
    writeManifest(dir, manifest);
    return { purged: true, id: input.id };
  });
}

export function emptyTrash(dir) {
  return withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const removed = manifest.scripts.filter(item => Boolean(item.deletedAt));
    for (const item of removed) {
      rmSync(scriptCodePath(dir, item.id), { force: true });
      rmSync(scriptStoragePath(dir, item.id), { force: true });
    }
    manifest.scripts = manifest.scripts.filter(item => !item.deletedAt);
    writeManifest(dir, manifest);
    return { purgedCount: removed.length };
  });
}

export function setGlobalEnabled(dir, enabled) {
  if (typeof enabled !== 'boolean') throw new Error('INVALID_INPUT: enabled must be boolean');
  return withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    manifest.globalEnabled = enabled;
    writeManifest(dir, manifest);
    return { globalEnabled: manifest.globalEnabled };
  });
}

export function updatePermissions(dir, input = {}) {
  assertAllowedFields(input, ['id', 'mainWorld', 'sensitiveGrants', 'connectHosts']);
  assertValidId(input.id);
  const updated = withWriteLock(dir, () => {
    const manifest = readManifest(dir);
    const entry = manifest.scripts.find(item => item.id === input.id && !item.deletedAt);
    if (!entry) throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
    const current = entry.approvedPermissions ?? {
      mainWorld: false,
      sensitiveGrants: [],
      connectHosts: [],
    };
    if (typeof input.mainWorld === 'boolean') current.mainWorld = input.mainWorld;
    if (Array.isArray(input.sensitiveGrants)) {
      current.sensitiveGrants = [...new Set(input.sensitiveGrants.map(String))];
    }
    if (Array.isArray(input.connectHosts)) {
      current.connectHosts = [...new Set(input.connectHosts.map(h => String(h).trim().toLowerCase()).filter(Boolean))];
    }
    entry.approvedPermissions = current;
    entry.revision += 1;
    entry.updatedAt = Date.now();
    writeManifest(dir, manifest);
    return buildRecordView(dir, entry);
  });
  return { script: updated };
}

export function readScriptStorageMap(dir, id) {
  return readJson(scriptStoragePath(dir, id), {});
}

export function handleScriptStorage(dir, input = {}) {
  assertAllowedFields(input, ['id', 'action', 'key', 'value']);
  assertValidId(input.id);
  const action = input.action || 'list';
  if (!['list', 'get', 'set', 'delete', 'clear'].includes(action)) {
    throw new Error('INVALID_INPUT: action must be list, get, set, delete, or clear');
  }
  const manifest = readManifest(dir);
  if (!manifest.scripts.some(item => item.id === input.id && !item.deletedAt)) {
    throw new Error(`SCRIPT_NOT_FOUND: Script "${input.id}" was not found`);
  }

  const file = scriptStoragePath(dir, input.id);
  if (action === 'list') {
    const map = readJson(file, {});
    const entries = Object.entries(map).map(([key, value]) => {
      const serialized = JSON.stringify(value);
      return {
        key,
        type: value === null ? 'null' : Array.isArray(value) ? 'array' : typeof value,
        byteLength: Buffer.byteLength(serialized ?? 'null', 'utf8'),
        preview: (serialized ?? 'null').slice(0, 120),
      };
    });
    return { id: input.id, entries, total: entries.length };
  }
  if (action === 'get') {
    if (typeof input.key !== 'string' || !input.key) throw new Error('INVALID_INPUT: key is required');
    const map = readJson(file, {});
    const found = Object.hasOwn(map, input.key);
    const value = found ? map[input.key] : null;
    const serialized = JSON.stringify(value);
    const truncated = serialized !== undefined && serialized.length > 32 * 1024;
    return {
      id: input.id,
      key: input.key,
      found,
      value: truncated ? serialized.slice(0, 32 * 1024) : value,
      truncated,
    };
  }
  return withWriteLock(dir, () => {
    const map = readJson(file, {});
    if (action === 'set') {
      if (typeof input.key !== 'string' || !input.key) throw new Error('INVALID_INPUT: key is required');
      map[input.key] = input.value === undefined ? null : input.value;
      const serialized = JSON.stringify(map);
      if (Buffer.byteLength(serialized, 'utf8') > MAX_STORAGE_BYTES) {
        throw new Error('STORAGE_LIMIT_EXCEEDED: Script storage exceeds 2 MiB');
      }
      writeFileAtomic(file, serialized);
      return { id: input.id, key: input.key, saved: true };
    }
    if (action === 'delete') {
      if (typeof input.key !== 'string' || !input.key) throw new Error('INVALID_INPUT: key is required');
      const existed = Object.hasOwn(map, input.key);
      delete map[input.key];
      writeFileAtomic(file, JSON.stringify(map));
      return { id: input.id, key: input.key, deleted: existed };
    }
    writeFileAtomic(file, '{}');
    return { id: input.id, cleared: true };
  });
}

export function appendLog(dir, entry) {
  return withWriteLock(dir, () => {
    const logs = readJson(logsPath(dir), []);
    const list = Array.isArray(logs) ? logs : [];
    list.push({
      id: randomUUID().slice(0, 12),
      timestamp: Date.now(),
      level: entry.level || 'info',
      source: entry.source || 'script',
      scriptId: entry.scriptId || null,
      tabId: entry.tabId ?? null,
      runId: entry.runId || null,
      url: entry.url || null,
      world: entry.world || null,
      message: String(entry.message ?? '').slice(0, 4000),
      ...(entry.error ? { error: entry.error } : {}),
    });
    const trimmed = list.length > MAX_LOGS ? list.slice(-MAX_LOGS) : list;
    writeFileAtomic(logsPath(dir), JSON.stringify(trimmed));
    return trimmed[trimmed.length - 1];
  });
}

export function queryLogs(dir, input = {}) {
  assertAllowedFields(input, ['id', 'tabId', 'runId', 'level', 'limit']);
  const logs = readJson(logsPath(dir), []);
  let list = Array.isArray(logs) ? logs : [];
  if (input.id) list = list.filter(item => item.scriptId === input.id);
  if (input.tabId !== undefined) list = list.filter(item => item.tabId === Number(input.tabId));
  if (input.runId) list = list.filter(item => item.runId === input.runId);
  if (input.level && input.level !== 'all') list = list.filter(item => item.level === input.level);
  const limit = Math.min(200, Math.max(1, Number(input.limit) || 50));
  const slice = list.slice(-limit);
  let bytes = 0;
  const bounded = [];
  let truncated = list.length > limit;
  for (let i = slice.length - 1; i >= 0; i--) {
    const size = Buffer.byteLength(JSON.stringify(slice[i]), 'utf8');
    if (bounded.length > 0 && bytes + size > 65536) {
      truncated = true;
      break;
    }
    bounded.unshift(slice[i]);
    bytes += size;
  }
  return { logs: bounded, total: list.length, truncated };
}

export function getActiveScriptsForSync(dir) {
  const manifest = readManifest(dir);
  if (!manifest.globalEnabled) return [];
  return manifest.scripts
    .filter(entry => !entry.deletedAt && entry.enabled)
    .map(entry => ({
      ...buildRecordView(dir, entry, { includeCode: true, fullCode: true }),
      storage: readScriptStorageMap(dir, entry.id),
    }))
    .filter(script => !script.hasPendingPermissions);
}

export async function checkScriptUpdate(dir, id) {
  assertValidId(id);
  const { script } = getScript(dir, { id, includeCode: true }, { fullCode: true });
  const updateUrl = script.metadata?.downloadURL || script.metadata?.updateURL || script.sourceUrl;
  if (!updateUrl) {
    return { id, hasUpdate: false, reason: 'No @updateURL, @downloadURL, or sourceUrl' };
  }
  const response = await fetch(updateUrl, { redirect: 'follow' });
  if (!response.ok) throw new Error(`UPDATE_FETCH_FAILED: HTTP ${response.status}`);
  const remoteCode = await response.text();
  const remoteValidation = validateUserScript(remoteCode);
  if (!remoteValidation.valid) {
    throw new Error('UPDATE_INVALID: Remote script failed validation');
  }
  const hasUpdate =
    remoteValidation.metadata.version !== script.version || remoteCode.trim() !== script.code.trim();
  const newPending = computePendingPermissions(
    remoteValidation.requiredPermissions,
    script.approvedPermissions,
  );
  return {
    id,
    hasUpdate,
    currentVersion: script.version,
    remoteVersion: remoteValidation.metadata.version,
    permissionEscalation: newPending.length > script.pendingPermissions.length,
    newPendingPermissions: newPending,
    remoteCode,
  };
}

function cleanupTransfers(dir) {
  const transferDir = join(dir, 'transfers');
  if (!existsSync(transferDir)) return;
  const now = Date.now();
  for (const name of readdirSync(transferDir)) {
    const p = join(transferDir, name);
    try {
      if (now - statSync(p).mtimeMs > TRANSFER_TTL_MS) rmSync(p, { recursive: true, force: true });
    } catch {
      // ignore
    }
  }
}

export function beginExportBundle(dir, input = {}) {
  cleanupTransfers(dir);
  const manifest = readManifest(dir);
  const ids = Array.isArray(input.ids) && input.ids.length ? new Set(input.ids) : null;
  const scripts = manifest.scripts
    .filter(entry => !entry.deletedAt && (!ids || ids.has(entry.id)))
    .map(entry => {
      const code = readScriptCode(dir, entry.id);
      const meta = parseUserScriptMetadata(code);
      return {
        id: entry.id,
        name: meta.name || entry.id,
        enabled: entry.enabled,
        source: Buffer.from(code, 'utf8').toString('base64'),
        sourceUrl: entry.sourceUrl ?? null,
        overrides: entry.overrides ?? {},
        storage: input.withStorage === false ? {} : readScriptStorageMap(dir, entry.id),
      };
    });
  const payload = Buffer.from(
    JSON.stringify({ format: 'agent-monkey-backup-v1', createdAt: Date.now(), scripts }, null, 2),
    'utf8',
  );
  const transferId = randomUUID();
  const transferFile = join(dir, 'transfers', `${transferId}.bin`);
  ensureDir(dirname(transferFile));
  writeFileSync(transferFile, payload);
  const chunkSize = 144 * 1024;
  return {
    transferId,
    bytes: payload.length,
    chunks: Math.max(1, Math.ceil(payload.length / chunkSize)),
    scriptCount: scripts.length,
  };
}

export function readExportChunk(dir, input = {}) {
  if (typeof input.transferId !== 'string' || !/^[a-f0-9-]{36}$/i.test(input.transferId)) {
    throw new Error('INVALID_TRANSFER: Invalid transferId');
  }
  const transferFile = join(dir, 'transfers', `${input.transferId}.bin`);
  if (!existsSync(transferFile)) throw new Error('TRANSFER_NOT_FOUND: Export transfer expired');
  const payload = readFileSync(transferFile);
  const chunkSize = 144 * 1024;
  const chunks = Math.max(1, Math.ceil(payload.length / chunkSize));
  const index = Number(input.index) || 0;
  if (!Number.isSafeInteger(index) || index < 0 || index >= chunks) {
    throw new Error('INVALID_CHUNK: Chunk index out of bounds');
  }
  const slice = payload.subarray(index * chunkSize, (index + 1) * chunkSize);
  const done = index === chunks - 1;
  if (done) rmSync(transferFile, { force: true });
  return { transferId: input.transferId, index, chunks, data: slice.toString('base64'), done };
}

export function beginImportBundle(dir, input = {}) {
  cleanupTransfers(dir);
  const bytes = Number(input.bytes);
  if (!Number.isSafeInteger(bytes) || bytes < 1 || bytes > 16 * 1024 * 1024) {
    throw new Error('INVALID_INPUT: Import payload size must be between 1 byte and 16 MiB');
  }
  const transferId = randomUUID();
  const metaFile = join(dir, 'transfers', `${transferId}.json`);
  writeFileAtomic(
    metaFile,
    JSON.stringify({ bytes, chunks: [], received: 0, format: input.format || 'auto' }),
  );
  return { transferId };
}

export async function appendImportChunk(dir, input = {}) {
  if (typeof input.transferId !== 'string' || !/^[a-f0-9-]{36}$/i.test(input.transferId)) {
    throw new Error('INVALID_TRANSFER: Invalid transferId');
  }
  const metaFile = join(dir, 'transfers', `${input.transferId}.json`);
  const state = readJson(metaFile, null);
  if (!state) throw new Error('TRANSFER_NOT_FOUND: Import transfer expired');
  const chunk = Buffer.from(String(input.data || ''), 'base64');
  if (state.received + chunk.length > state.bytes) {
    throw new Error('INVALID_CHUNK: Chunk exceeds declared import size');
  }
  state.chunks.push(chunk.toString('base64'));
  state.received += chunk.length;
  if (!input.done) {
    writeFileAtomic(metaFile, JSON.stringify(state));
    return { transferId: input.transferId, received: state.received, done: false };
  }
  rmSync(metaFile, { force: true });
  const fullText = Buffer.concat(state.chunks.map(c => Buffer.from(c, 'base64'))).toString('utf8');
  return importScriptsFromText(dir, fullText);
}

export function cancelImportBundle(dir, input = {}) {
  if (typeof input.transferId === 'string' && /^[a-f0-9-]{36}$/i.test(input.transferId)) {
    rmSync(join(dir, 'transfers', `${input.transferId}.json`), { force: true });
  }
  return { cancelled: true };
}

export async function importScriptsFromText(dir, text) {
  const trimmed = text.trim();
  if (trimmed.startsWith('// ==UserScript==') || trimmed.includes('==UserScript==')) {
    const created = await createScript(dir, { code: text, enabled: false });
    if (created.success === false) throw new Error('IMPORT_INVALID: UserScript failed validation');
    return { imported: [created.script.id], skipped: [], total: 1 };
  }
  let parsed;
  try {
    parsed = JSON.parse(trimmed);
  } catch {
    throw new Error('IMPORT_INVALID: Expected a .user.js file or Tampermonkey/Agent-Monkey JSON backup');
  }
  const list = Array.isArray(parsed?.scripts) ? parsed.scripts : [];
  const imported = [];
  const skipped = [];
  for (const item of list) {
    const rawSource = typeof item?.source === 'string' ? item.source : '';
    const code = rawSource.includes('==UserScript==')
      ? rawSource
      : Buffer.from(rawSource, 'base64').toString('utf8');
    if (!code.trim()) {
      skipped.push(item?.name || 'unnamed');
      continue;
    }
    const created = await createScript(dir, {
      code,
      enabled: false,
      overrides: item?.overrides,
    });
    if (created.success === false) {
      skipped.push(item?.name || 'invalid');
      continue;
    }
    if (item?.storage && typeof item.storage === 'object' && !Array.isArray(item.storage)) {
      const storageData = item.storage.data && typeof item.storage.data === 'object'
        ? item.storage.data
        : item.storage;
      writeFileAtomic(scriptStoragePath(dir, created.script.id), JSON.stringify(storageData));
    }
    imported.push(created.script.id);
  }
  return { imported, skipped, total: list.length };
}
