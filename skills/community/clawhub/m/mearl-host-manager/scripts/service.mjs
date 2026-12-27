import { randomUUID } from 'node:crypto';
import {
  collectActiveResolvers,
  detectConflicts,
  extractManagedBlock,
  extractSystemSection,
  mergeHostsFile,
  parseHostsEntries,
  parseProfileContent,
  renderManagedBlock,
} from './parser.mjs';
import { fetchRemoteHosts, validateRemoteUrl } from './remote.mjs';
import {
  backupSystemHosts,
  countBackups,
  findProfile,
  readStore,
  resolveStoreDir,
  writeStore,
} from './store.mjs';
import {
  applySystemChanges,
  checkHostsPermission,
  flushDnsCache,
  grantHostsAcl,
  readSystemHostsFile,
  resolveHostAliases,
  resolveSystemHostsPath,
  resolveSystemResolverDir,
  revokeHostsAcl,
} from './system-hosts.mjs';

function summarizeProfile(profile) {
  const { entries, aliases, resolvers } = parseProfileContent(profile.content);
  return {
    ...profile,
    entryCount: entries.length + aliases.length + resolvers.length,
    ipEntryCount: entries.length,
    aliasCount: aliases.length,
    resolverCount: resolvers.length,
  };
}

function requireProfile(profiles, target) {
  const found = findProfile(profiles, target);
  if (!found) {
    const error = new Error(`未找到 Host 分组：${target}`);
    error.code = 'HOSTS_PROFILE_NOT_FOUND';
    throw error;
  }
  return found;
}

function validateProfileName(name) {
  const raw = String(name ?? '');
  if (/[\r\n]/.test(raw)) {
    const error = new Error('分组名称不能包含换行符。');
    error.code = 'HOSTS_INVALID_NAME';
    throw error;
  }
  const trimmed = raw.trim();
  if (!trimmed) {
    const error = new Error('分组名称不能为空。');
    error.code = 'HOSTS_INVALID_NAME';
    throw error;
  }
  if (trimmed.length > 80) {
    const error = new Error('分组名称不能超过 80 个字符。');
    error.code = 'HOSTS_INVALID_NAME';
    throw error;
  }
  return trimmed;
}

async function applyToSystem(
  profiles,
  {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    dnsResolveImpl,
  } = {},
) {
  const active = profiles.filter(profile => profile.enabled);
  const aliasTargets = [];
  for (const profile of active) {
    const { aliases } = parseProfileContent(profile.content);
    for (const alias of aliases) aliasTargets.push(alias.target);
  }

  const { resolved: resolvedAliases, failed: failedAliases } = await resolveHostAliases(aliasTargets, { dnsResolveImpl });

  const currentSystem = await readSystemHostsFile(hostsPath);
  const managedBlock = renderManagedBlock(profiles, { resolvedAliases, failedAliases });
  const nextContent = mergeHostsFile(currentSystem, managedBlock);
  const hostsChanged = nextContent !== currentSystem;

  if (hostsChanged) {
    await backupSystemHosts(currentSystem, dir);
  }

  const activeResolvers = collectActiveResolvers(profiles);
  const applied = await applySystemChanges({
    hostsContent: nextContent,
    hostsChanged,
    hostsPath,
    resolverDirectives: activeResolvers,
    resolverDir,
  });

  const changed = hostsChanged || applied.resolvers.changed;
  const dns = changed
    ? await flushDnsCache({ elevated: false })
    : { flushed: false, skipped: true, command: null };

  return {
    changed,
    hostsChanged,
    method: applied.method,
    permission: applied.permission,
    dns,
    resolvedAliases: Object.fromEntries(resolvedAliases.entries()),
    unresolvedAliases: [...failedAliases.entries()].map(([target, reason]) => ({ target, reason })),
    resolvers: applied.resolvers,
  };
}

export async function getHostsState({ dir = resolveStoreDir(), hostsPath = resolveSystemHostsPath() } = {}) {
  const [store, permission, backupsCount] = await Promise.all([
    readStore(dir),
    checkHostsPermission(hostsPath),
    countBackups(dir),
  ]);
  const profiles = store.profiles.map(summarizeProfile);
  const conflicts = detectConflicts(store.profiles);
  const activeProfiles = profiles.filter(profile => profile.enabled);
  const activeEntriesCount = activeProfiles.reduce((sum, profile) => sum + profile.entryCount, 0);
  const activeResolvers = collectActiveResolvers(store.profiles);

  return {
    hostsPath,
    permission,
    profiles,
    conflicts,
    activeCount: activeProfiles.length,
    activeEntriesCount,
    activeResolversCount: activeResolvers.length,
    backupsCount,
    updatedAt: store.updatedAt,
  };
}

export async function readSystemHostsSnapshot({ hostsPath = resolveSystemHostsPath() } = {}) {
  const [content, permission] = await Promise.all([
    readSystemHostsFile(hostsPath),
    checkHostsPermission(hostsPath),
  ]);
  const systemSection = extractSystemSection(content);
  const managedBlock = extractManagedBlock(content);
  return {
    hostsPath,
    permission,
    content,
    systemSection,
    managedBlock,
    entryCount: parseHostsEntries(content).length,
  };
}

export async function showHostsTarget(target, options = {}) {
  const { dir = resolveStoreDir(), hostsPath = resolveSystemHostsPath() } = options;
  if (!target || String(target).trim() === '' || String(target).trim().toLowerCase() === 'system') {
    return { kind: 'system', ...(await readSystemHostsSnapshot({ hostsPath })) };
  }
  const store = await readStore(dir);
  const profile = requireProfile(store.profiles, target);
  return {
    kind: 'profile',
    profile: summarizeProfile(profile),
  };
}

export async function applyHostsProfiles(options = {}) {
  const { dir = resolveStoreDir(), hostsPath = resolveSystemHostsPath(), resolverDir = resolveSystemResolverDir(), dnsResolveImpl } = options;
  const store = await readStore(dir);
  const result = await applyToSystem(store.profiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  const state = await getHostsState({ dir, hostsPath });
  return { ...result, state };
}

export async function createHostProfile(input = {}, options = {}) {
  const {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    fetchImpl,
    dnsResolveImpl,
  } = options;
  const name = validateProfileName(input.name);
  const type = input.type === 'remote' || (typeof input.url === 'string' && input.url.trim()) ? 'remote' : 'local';
  const enabled = Boolean(input.enabled);
  const now = new Date().toISOString();

  let url = '';
  let content = typeof input.content === 'string' ? input.content : '';
  let lastSyncedAt = null;
  let lastSyncError = null;

  if (type === 'remote') {
    url = validateRemoteUrl(input.url);
    if (input.sync !== false && !content) {
      const fetched = await fetchRemoteHosts(url, { fetchImpl });
      content = fetched.content;
      lastSyncedAt = fetched.syncedAt;
    }
  }

  const store = await readStore(dir);
  const profile = {
    id: randomUUID(),
    name,
    type,
    enabled,
    content,
    url,
    lastSyncedAt,
    lastSyncError,
    createdAt: now,
    updatedAt: now,
  };

  const nextProfiles = [...store.profiles, profile];
  let applyResult = null;
  if (enabled) {
    applyResult = await applyToSystem(nextProfiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  }
  await writeStore({ ...store, profiles: nextProfiles }, dir);

  const state = await getHostsState({ dir, hostsPath });
  return {
    profile: summarizeProfile(profile),
    applied: Boolean(applyResult?.changed),
    dns: applyResult?.dns ?? null,
    unresolvedAliases: applyResult?.unresolvedAliases ?? [],
    resolvers: applyResult?.resolvers ?? null,
    state,
  };
}

export async function updateHostProfile(input = {}, options = {}) {
  const {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    dnsResolveImpl,
  } = options;
  const target = input.id ?? input.target;
  const store = await readStore(dir);
  const existing = requireProfile(store.profiles, target);

  const nextType = input.type === 'remote' || input.type === 'local' ? input.type : existing.type;
  const nextName = input.name !== undefined ? validateProfileName(input.name) : existing.name;
  const nextUrl = nextType === 'remote'
    ? (input.url !== undefined ? validateRemoteUrl(input.url) : validateRemoteUrl(existing.url))
    : '';
  const nextContent = input.content !== undefined ? String(input.content) : existing.content;
  const nextEnabled = input.enabled !== undefined ? Boolean(input.enabled) : existing.enabled;

  const updated = {
    ...existing,
    name: nextName,
    type: nextType,
    url: nextUrl,
    content: nextContent,
    enabled: nextEnabled,
    updatedAt: new Date().toISOString(),
  };

  const nextProfiles = store.profiles.map(item => (item.id === existing.id ? updated : item));
  const shouldApply = existing.enabled || updated.enabled;
  let applyResult = null;
  if (shouldApply) {
    applyResult = await applyToSystem(nextProfiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  }
  await writeStore({ ...store, profiles: nextProfiles }, dir);

  const state = await getHostsState({ dir, hostsPath });
  return {
    profile: summarizeProfile(updated),
    applied: Boolean(applyResult?.changed),
    dns: applyResult?.dns ?? null,
    unresolvedAliases: applyResult?.unresolvedAliases ?? [],
    resolvers: applyResult?.resolvers ?? null,
    state,
  };
}

export async function setHostProfileEnabled(target, enabled, options = {}) {
  const {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    dnsResolveImpl,
  } = options;
  const store = await readStore(dir);
  const existing = requireProfile(store.profiles, target);
  const nextEnabled = typeof enabled === 'boolean' ? enabled : !existing.enabled;

  if (existing.enabled === nextEnabled) {
    const state = await getHostsState({ dir, hostsPath });
    return { profile: summarizeProfile(existing), applied: false, dns: null, unresolvedAliases: [], resolvers: null, state };
  }

  const updated = {
    ...existing,
    enabled: nextEnabled,
    updatedAt: new Date().toISOString(),
  };
  const nextProfiles = store.profiles.map(item => (item.id === existing.id ? updated : item));
  const applyResult = await applyToSystem(nextProfiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  await writeStore({ ...store, profiles: nextProfiles }, dir);

  const state = await getHostsState({ dir, hostsPath });
  return {
    profile: summarizeProfile(updated),
    applied: Boolean(applyResult?.changed),
    dns: applyResult?.dns ?? null,
    unresolvedAliases: applyResult?.unresolvedAliases ?? [],
    resolvers: applyResult?.resolvers ?? null,
    state,
  };
}

export async function deleteHostProfile(target, options = {}) {
  const {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    dnsResolveImpl,
  } = options;
  const store = await readStore(dir);
  const existing = requireProfile(store.profiles, target);
  const nextProfiles = store.profiles.filter(item => item.id !== existing.id);

  let applyResult = null;
  if (existing.enabled) {
    applyResult = await applyToSystem(nextProfiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  }
  await writeStore({ ...store, profiles: nextProfiles }, dir);

  const state = await getHostsState({ dir, hostsPath });
  return {
    deleted: summarizeProfile(existing),
    applied: Boolean(applyResult?.changed),
    dns: applyResult?.dns ?? null,
    unresolvedAliases: applyResult?.unresolvedAliases ?? [],
    resolvers: applyResult?.resolvers ?? null,
    state,
  };
}

export async function syncRemoteProfiles(target, options = {}) {
  const {
    dir = resolveStoreDir(),
    hostsPath = resolveSystemHostsPath(),
    resolverDir = resolveSystemResolverDir(),
    fetchImpl,
    dnsResolveImpl,
  } = options;
  const store = await readStore(dir);
  const targets = target
    ? [requireProfile(store.profiles, target)]
    : store.profiles.filter(profile => profile.type === 'remote');

  if (target && targets[0].type !== 'remote') {
    const error = new Error(`分组 "${targets[0].name}" 不是远程订阅分组，无法同步。`);
    error.code = 'HOSTS_NOT_REMOTE';
    throw error;
  }

  const results = [];
  const updates = new Map();
  let anyEnabledUpdated = false;

  for (const profile of targets) {
    try {
      const fetched = await fetchRemoteHosts(profile.url, { fetchImpl });
      const updated = {
        ...profile,
        content: fetched.content,
        lastSyncedAt: fetched.syncedAt,
        lastSyncError: null,
        updatedAt: fetched.syncedAt,
      };
      updates.set(profile.id, updated);
      if (profile.enabled) anyEnabledUpdated = true;
      const parsed = parseProfileContent(fetched.content);
      results.push({
        id: profile.id,
        name: profile.name,
        ok: true,
        entryCount: parsed.entries.length + parsed.aliases.length + parsed.resolvers.length,
        syncedAt: fetched.syncedAt,
      });
    } catch (error) {
      const failed = {
        ...profile,
        lastSyncError: error?.message || String(error),
      };
      updates.set(profile.id, failed);
      results.push({ id: profile.id, name: profile.name, ok: false, error: failed.lastSyncError });
      if (target) {
        await writeStore({ ...store, profiles: store.profiles.map(item => updates.get(item.id) ?? item) }, dir);
        throw error;
      }
    }
  }

  const nextProfiles = store.profiles.map(item => updates.get(item.id) ?? item);
  let applyResult = null;
  if (anyEnabledUpdated) {
    applyResult = await applyToSystem(nextProfiles, { dir, hostsPath, resolverDir, dnsResolveImpl });
  }
  await writeStore({ ...store, profiles: nextProfiles }, dir);

  const state = await getHostsState({ dir, hostsPath });
  return {
    synced: results,
    applied: Boolean(applyResult?.changed),
    dns: applyResult?.dns ?? null,
    unresolvedAliases: applyResult?.unresolvedAliases ?? [],
    resolvers: applyResult?.resolvers ?? null,
    state,
  };
}

export async function handleHostsPermission(action = 'status', { hostsPath = resolveSystemHostsPath(), resolverDir = resolveSystemResolverDir() } = {}) {
  const normalized = String(action || 'status').trim().toLowerCase();
  if (normalized === 'grant') {
    return grantHostsAcl(hostsPath, resolverDir);
  }
  if (normalized === 'revoke') {
    return revokeHostsAcl(hostsPath, resolverDir);
  }
  if (normalized === 'status') {
    return checkHostsPermission(hostsPath);
  }
  const error = new Error(`不支持的权限操作：${action}，可选 status / grant / revoke。`);
  error.code = 'HOSTS_INVALID_ACTION';
  throw error;
}

export async function flushHostsDns({ elevated = false } = {}) {
  return flushDnsCache({ elevated: Boolean(elevated) });
}
