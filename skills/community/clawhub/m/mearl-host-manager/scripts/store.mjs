import { randomUUID } from 'node:crypto';
import { mkdir, readdir, readFile, rename, unlink, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';

const SCHEMA_VERSION = 1;
const MAX_BACKUPS = 10;

export function resolveStoreDir() {
  return process.env.MEARL_HOSTS_DIR || join(homedir(), '.mearl', 'hosts');
}

function storeFilePath(dir = resolveStoreDir()) {
  return join(dir, 'profiles.json');
}

function backupsDirPath(dir = resolveStoreDir()) {
  return join(dir, 'backups');
}

function normalizeProfile(raw) {
  const now = new Date().toISOString();
  const type = raw?.type === 'remote' ? 'remote' : 'local';
  return {
    id: typeof raw?.id === 'string' && raw.id.trim() ? raw.id.trim() : randomUUID(),
    name: typeof raw?.name === 'string' && raw.name.trim() ? raw.name.trim() : 'Untitled',
    type,
    enabled: Boolean(raw?.enabled),
    content: typeof raw?.content === 'string' ? raw.content : '',
    url: type === 'remote' && typeof raw?.url === 'string' ? raw.url.trim() : '',
    lastSyncedAt: typeof raw?.lastSyncedAt === 'string' ? raw.lastSyncedAt : null,
    lastSyncError: typeof raw?.lastSyncError === 'string' ? raw.lastSyncError : null,
    createdAt: typeof raw?.createdAt === 'string' ? raw.createdAt : now,
    updatedAt: typeof raw?.updatedAt === 'string' ? raw.updatedAt : now,
  };
}

export async function readStore(dir = resolveStoreDir()) {
  try {
    const raw = await readFile(storeFilePath(dir), 'utf-8');
    const parsed = JSON.parse(raw);
    const profiles = Array.isArray(parsed?.profiles) ? parsed.profiles.map(normalizeProfile) : [];
    return {
      schemaVersion: SCHEMA_VERSION,
      updatedAt: typeof parsed?.updatedAt === 'string' ? parsed.updatedAt : null,
      profiles,
    };
  } catch (error) {
    if (error?.code === 'ENOENT') {
      return { schemaVersion: SCHEMA_VERSION, updatedAt: null, profiles: [] };
    }
    throw error;
  }
}

export async function writeStore(store, dir = resolveStoreDir()) {
  await mkdir(dir, { recursive: true });
  const next = {
    schemaVersion: SCHEMA_VERSION,
    updatedAt: new Date().toISOString(),
    profiles: (store.profiles ?? []).map(normalizeProfile),
  };
  const filePath = storeFilePath(dir);
  const tempPath = `${filePath}.${randomUUID()}.tmp`;
  await writeFile(tempPath, `${JSON.stringify(next, null, 2)}\n`, { encoding: 'utf-8', flag: 'wx' });
  await rename(tempPath, filePath);
  return next;
}

export function findProfile(profiles, target) {
  const key = String(target ?? '').trim();
  if (!key) return null;
  const byId = profiles.find(profile => profile.id === key);
  if (byId) return byId;
  const matches = profiles.filter(profile => profile.name.toLowerCase() === key.toLowerCase());
  if (matches.length === 1) return matches[0];
  if (matches.length > 1) {
    const error = new Error(`找到多个名为 "${key}" 的 Host 分组，请改用分组 ID 操作。`);
    error.code = 'HOSTS_PROFILE_AMBIGUOUS';
    throw error;
  }
  return null;
}

export async function backupSystemHosts(content, dir = resolveStoreDir()) {
  const backupsDir = backupsDirPath(dir);
  await mkdir(backupsDir, { recursive: true });

  const initialPath = join(backupsDir, 'initial.hosts');
  try {
    await readFile(initialPath, 'utf-8');
  } catch (error) {
    if (error?.code === 'ENOENT') {
      await writeFile(initialPath, content, 'utf-8');
    }
  }

  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const snapshotName = `hosts-${stamp}.hosts`;
  await writeFile(join(backupsDir, snapshotName), content, 'utf-8');

  const files = (await readdir(backupsDir))
    .filter(name => name.startsWith('hosts-') && name.endsWith('.hosts'))
    .sort();
  if (files.length > MAX_BACKUPS) {
    const stale = files.slice(0, files.length - MAX_BACKUPS);
    await Promise.allSettled(stale.map(name => unlink(join(backupsDir, name))));
  }
}

export async function countBackups(dir = resolveStoreDir()) {
  try {
    const files = await readdir(backupsDirPath(dir));
    return files.filter(name => name.endsWith('.hosts')).length;
  } catch (error) {
    if (error?.code === 'ENOENT') return 0;
    throw error;
  }
}
