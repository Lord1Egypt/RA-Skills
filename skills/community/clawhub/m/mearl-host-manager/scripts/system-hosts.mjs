import { execFile } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { lookup, resolve4, resolve6 } from 'node:dns/promises';
import { constants } from 'node:fs';
import { access, mkdir, readdir, readFile, rename, unlink, writeFile } from 'node:fs/promises';
import { tmpdir, userInfo } from 'node:os';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { isValidDomain, isValidIp, renderResolverFile, RESOLVER_MANAGED_PREFIX } from './parser.mjs';

const execFileAsync = promisify(execFile);

const SAFE_USERNAME_RE = /^[a-zA-Z0-9._-]+$/;
const RESOLVER_DIR_ACL_PERMS = 'list,add_file,search,delete,add_subdirectory,delete_child,readattr,writeattr,readextattr,writeextattr,readsecurity,file_inherit,directory_inherit';

export function resolveSystemHostsPath() {
  if (process.env.MEARL_HOSTS_FILE) return process.env.MEARL_HOSTS_FILE;
  return process.platform === 'win32'
    ? 'C:\\Windows\\System32\\drivers\\etc\\hosts'
    : '/etc/hosts';
}

export function resolveSystemResolverDir() {
  if (process.env.MEARL_RESOLVER_DIR) return process.env.MEARL_RESOLVER_DIR;
  return '/etc/resolver';
}

function shellQuote(value) {
  return `'${String(value).replace(/'/g, "'\\''")}'`;
}

function escapeAppleScriptString(value) {
  const text = String(value);
  if (/[\r\n\0]/.test(text)) {
    const error = new Error('管理员命令包含非法控制字符。');
    error.code = 'HOSTS_INVALID_COMMAND';
    throw error;
  }
  return text.replace(/\\/g, '\\\\').replace(/"/g, '\\"');
}

function getCurrentUsername() {
  const name = userInfo().username;
  if (!SAFE_USERNAME_RE.test(name)) {
    const error = new Error(`无法识别当前系统用户名：${name}`);
    error.code = 'HOSTS_INVALID_USERNAME';
    throw error;
  }
  return name;
}

async function runAppleScriptAdmin(shellCommand) {
  const script = `do shell script "${escapeAppleScriptString(shellCommand)}" with administrator privileges`;
  try {
    return await execFileAsync('osascript', ['-e', script], { timeout: 60000 });
  } catch (error) {
    const stderr = String(error?.stderr ?? error?.message ?? '');
    if (stderr.includes('-128') || /user canceled/i.test(stderr)) {
      const cancelled = new Error('已取消管理员授权，未修改系统 hosts 文件。');
      cancelled.code = 'HOSTS_AUTH_CANCELLED';
      throw cancelled;
    }
    const wrapped = new Error(`管理员授权执行失败：${stderr.trim() || error.message}`);
    wrapped.code = 'HOSTS_ELEVATION_FAILED';
    throw wrapped;
  }
}

async function detectMacOsAcl(targetPath, username, permissionPattern = 'write') {
  if (process.platform !== 'darwin') return false;
  try {
    const { stdout } = await execFileAsync('ls', ['-lde', targetPath], { timeout: 5000 });
    const escapedUser = username.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const pattern = new RegExp(`user:${escapedUser}\\s+allow\\s+.*${permissionPattern}`, 'i');
    return pattern.test(stdout);
  } catch {
    return false;
  }
}

export async function checkHostsPermission(hostsPath = resolveSystemHostsPath()) {
  const platform = process.platform;
  let writable = false;
  try {
    await access(hostsPath, constants.W_OK);
    writable = true;
  } catch {
    writable = false;
  }

  let hasAcl = false;
  const canGrantAcl = platform === 'darwin' && !process.env.MEARL_HOSTS_FILE;
  if (canGrantAcl) {
    try {
      hasAcl = await detectMacOsAcl(hostsPath, getCurrentUsername(), 'write');
    } catch {
      hasAcl = false;
    }
  }

  const method = writable ? (hasAcl ? 'acl' : 'direct') : 'elevated';
  return {
    hostsPath,
    platform,
    writable,
    hasAcl,
    canGrantAcl,
    method,
  };
}

export async function readSystemHostsFile(hostsPath = resolveSystemHostsPath()) {
  try {
    return await readFile(hostsPath, 'utf-8');
  } catch (error) {
    if (error?.code === 'ENOENT') return '';
    throw error;
  }
}

export async function grantHostsAcl(hostsPath = resolveSystemHostsPath(), resolverDir = resolveSystemResolverDir()) {
  if (process.platform !== 'darwin') {
    const error = new Error('免密 ACL 授权仅支持 macOS；其他系统请使用系统管理员权限。');
    error.code = 'HOSTS_ACL_UNSUPPORTED';
    throw error;
  }
  const username = getCurrentUsername();
  const commands = [];
  if (!(await detectMacOsAcl(hostsPath, username, 'write'))) {
    const rule = `user:${username} allow write`;
    commands.push(`chmod +a ${shellQuote(rule)} ${shellQuote(hostsPath)}`);
  }
  if (!process.env.MEARL_RESOLVER_DIR && !(await detectMacOsAcl(resolverDir, username, 'add_file'))) {
    const dirRule = `user:${username} allow ${RESOLVER_DIR_ACL_PERMS}`;
    commands.push(`mkdir -p ${shellQuote(resolverDir)} && chmod +a ${shellQuote(dirRule)} ${shellQuote(resolverDir)}`);
  }
  if (commands.length > 0) {
    await runAppleScriptAdmin(commands.join(' && '));
  }
  return checkHostsPermission(hostsPath);
}

export async function revokeHostsAcl(hostsPath = resolveSystemHostsPath(), resolverDir = resolveSystemResolverDir()) {
  if (process.platform !== 'darwin') {
    const error = new Error('免密 ACL 撤销仅支持 macOS。');
    error.code = 'HOSTS_ACL_UNSUPPORTED';
    throw error;
  }
  const username = getCurrentUsername();
  const commands = [];
  if (await detectMacOsAcl(hostsPath, username, 'write')) {
    const rule = `user:${username} allow write`;
    commands.push(`chmod -a ${shellQuote(rule)} ${shellQuote(hostsPath)}`);
  }
  if (!process.env.MEARL_RESOLVER_DIR && (await detectMacOsAcl(resolverDir, username, 'add_file'))) {
    const dirRule = `user:${username} allow ${RESOLVER_DIR_ACL_PERMS}`;
    commands.push(`chmod -a ${shellQuote(dirRule)} ${shellQuote(resolverDir)} || true`);
  }
  if (commands.length > 0) {
    await runAppleScriptAdmin(commands.join(' && '));
  }
  return checkHostsPermission(hostsPath);
}

export async function resolveHostAliases(targets, { dnsResolveImpl } = {}) {
  const uniqueTargets = [...new Set(targets.filter(t => t && !isValidIp(t)))];
  const resolved = new Map();
  const failed = new Map();

  const resolveOne = dnsResolveImpl ?? (async hostname => {
    try {
      const ipv4 = await resolve4(hostname);
      if (ipv4.length > 0) return ipv4[0];
    } catch {
      // Fallback to IPv6 / OS lookup.
    }
    try {
      const ipv6 = await resolve6(hostname);
      if (ipv6.length > 0) return ipv6[0];
    } catch {
      // Fallback to OS lookup.
    }
    const result = await lookup(hostname);
    return result.address;
  });

  await Promise.all(uniqueTargets.map(async target => {
    try {
      const ip = await resolveOne(target);
      if (ip && isValidIp(ip)) {
        resolved.set(target, ip);
      } else {
        failed.set(target, 'No IP address returned');
      }
    } catch (error) {
      failed.set(target, error?.code || error?.message || 'DNS lookup failed');
    }
  }));

  return { resolved, failed };
}

async function planResolverSync(directives = [], resolverDir = resolveSystemResolverDir()) {
  const supportsResolver = process.platform === 'darwin' || Boolean(process.env.MEARL_RESOLVER_DIR);
  if (!supportsResolver) {
    return {
      supported: false,
      dirExists: false,
      directWritable: false,
      toWrite: [],
      toRemove: [],
      skippedManual: [],
    };
  }

  let existingFiles = [];
  let dirExists = true;
  try {
    existingFiles = await readdir(resolverDir);
  } catch (error) {
    if (error?.code === 'ENOENT') {
      dirExists = false;
      existingFiles = [];
    } else {
      throw error;
    }
  }

  // Case-insensitive tracking (macOS default APFS is case-insensitive) and conservative protection of unreadable files.
  const existingManaged = new Map();
  const existingManualLower = new Set();
  for (const name of existingFiles) {
    if (!isValidDomain(name)) continue;
    const lower = name.toLowerCase();
    try {
      const text = await readFile(join(resolverDir, name), 'utf-8');
      if (text.startsWith(RESOLVER_MANAGED_PREFIX)) {
        existingManaged.set(lower, { actualName: name, content: text });
      } else {
        existingManualLower.add(lower);
      }
    } catch {
      existingManualLower.add(lower);
    }
  }

  const desired = new Map();
  const skippedManual = [];
  for (const directive of directives) {
    if (!isValidDomain(directive.domain)) continue;
    const lower = directive.domain.toLowerCase();
    if (existingManualLower.has(lower)) {
      skippedManual.push(lower);
      continue;
    }
    desired.set(lower, renderResolverFile(directive));
  }

  const toWrite = [];
  for (const [domain, content] of desired.entries()) {
    if (existingManaged.get(domain)?.content !== content) {
      toWrite.push({ domain, content });
    }
  }

  const toRemove = [];
  for (const [domain, info] of existingManaged.entries()) {
    if (!desired.has(domain)) {
      toRemove.push({ domain, actualName: info.actualName });
    }
  }

  let directWritable = false;
  if (dirExists) {
    try {
      await access(resolverDir, constants.W_OK);
      directWritable = true;
    } catch {
      directWritable = false;
    }
  } else if (process.env.MEARL_RESOLVER_DIR) {
    directWritable = true;
  }

  return {
    supported: true,
    dirExists,
    directWritable,
    toWrite,
    toRemove,
    skippedManual,
  };
}

/**
 * Applies hosts file and /etc/resolver changes together. When both require macOS
 * elevation, batches them into a single osascript prompt so the user is only
 * prompted once and partial writes cannot leave state out of sync.
 */
export async function applySystemChanges({
  hostsContent,
  hostsChanged,
  hostsPath = resolveSystemHostsPath(),
  resolverDirectives = [],
  resolverDir = resolveSystemResolverDir(),
}) {
  const permission = await checkHostsPermission(hostsPath);
  const resolverPlan = await planResolverSync(resolverDirectives, resolverDir);

  const resolverHasChanges = resolverPlan.toWrite.length > 0 || resolverPlan.toRemove.length > 0;
  const hostsNeedsElevation = Boolean(hostsChanged) && !permission.writable;
  const resolverNeedsElevation = resolverHasChanges && !resolverPlan.directWritable;

  const tempFiles = [];
  const adminCommands = [];

  try {
    if (hostsNeedsElevation || resolverNeedsElevation) {
      if (process.platform !== 'darwin') {
        const target = hostsNeedsElevation ? hostsPath : resolverDir;
        const error = new Error(
          `当前无权限写入 ${target}。请使用管理员权限运行，或在 macOS 上开启免密授权。`,
        );
        error.code = 'HOSTS_PERMISSION_DENIED';
        throw error;
      }

      if (hostsNeedsElevation) {
        const tmp = join(tmpdir(), `mearl-hosts-${randomUUID()}.tmp`);
        await writeFile(tmp, hostsContent, { encoding: 'utf-8', mode: 0o600, flag: 'wx' });
        tempFiles.push(tmp);
        adminCommands.push(`cp ${shellQuote(tmp)} ${shellQuote(hostsPath)} && chmod 644 ${shellQuote(hostsPath)}`);
      }

      if (resolverNeedsElevation) {
        adminCommands.push(`mkdir -p ${shellQuote(resolverDir)}`);
        for (const item of resolverPlan.toWrite) {
          const tmp = join(tmpdir(), `mearl-resolver-${randomUUID()}.tmp`);
          await writeFile(tmp, item.content, { encoding: 'utf-8', mode: 0o600, flag: 'wx' });
          tempFiles.push(tmp);
          const dest = join(resolverDir, item.domain);
          adminCommands.push(`cp ${shellQuote(tmp)} ${shellQuote(dest)} && chmod 644 ${shellQuote(dest)}`);
        }
        for (const item of resolverPlan.toRemove) {
          adminCommands.push(`rm -f ${shellQuote(join(resolverDir, item.actualName))}`);
        }
      }

      await runAppleScriptAdmin(adminCommands.join(' && '));
    }

    if (hostsChanged && !hostsNeedsElevation) {
      await writeFile(hostsPath, hostsContent, 'utf-8');
    }

    if (resolverHasChanges && !resolverNeedsElevation) {
      if (!resolverPlan.dirExists) {
        await mkdir(resolverDir, { recursive: true });
      }
      // Write via temp file + rename so directory ACL (add_file + delete_child) can replace
      // previously root-owned 0644 managed resolver files without hitting EACCES.
      for (const item of resolverPlan.toWrite) {
        const dest = join(resolverDir, item.domain);
        const tmp = join(resolverDir, `.mearl-tmp-${randomUUID()}`);
        await writeFile(tmp, item.content, { encoding: 'utf-8', mode: 0o644, flag: 'wx' });
        try {
          await rename(tmp, dest);
        } catch (error) {
          await unlink(tmp).catch(() => {});
          throw error;
        }
      }
      for (const item of resolverPlan.toRemove) {
        await unlink(join(resolverDir, item.actualName)).catch(() => {});
      }
    }
  } finally {
    await Promise.allSettled(tempFiles.map(tmp => unlink(tmp)));
  }

  const finalPermission = hostsNeedsElevation ? await checkHostsPermission(hostsPath) : permission;
  return {
    method: hostsChanged ? (hostsNeedsElevation ? 'elevated' : permission.method) : null,
    permission: finalPermission,
    resolvers: {
      supported: resolverPlan.supported,
      written: resolverPlan.toWrite.map(item => item.domain),
      removed: resolverPlan.toRemove.map(item => item.domain),
      skippedManual: resolverPlan.skippedManual,
      changed: resolverHasChanges,
    },
  };
}

export async function flushDnsCache({ elevated = false } = {}) {
  if (process.env.MEARL_HOSTS_SKIP_DNS_FLUSH === '1') {
    return { flushed: false, skipped: true, command: null };
  }
  if (process.platform === 'darwin') {
    if (elevated) {
      await runAppleScriptAdmin('dscacheutil -flushcache && killall -HUP mDNSResponder');
      return { flushed: true, command: 'dscacheutil -flushcache && killall -HUP mDNSResponder' };
    }
    try {
      await execFileAsync('dscacheutil', ['-flushcache'], { timeout: 5000 });
      return { flushed: true, command: 'dscacheutil -flushcache' };
    } catch {
      return { flushed: false, command: 'dscacheutil -flushcache' };
    }
  }
  if (process.platform === 'win32') {
    try {
      await execFileAsync('ipconfig', ['/flushdns'], { timeout: 5000 });
      return { flushed: true, command: 'ipconfig /flushdns' };
    } catch {
      return { flushed: false, command: 'ipconfig /flushdns' };
    }
  }
  for (const [cmd, args] of [
    ['resolvectl', ['flush-caches']],
    ['systemd-resolve', ['--flush-caches']],
  ]) {
    try {
      await execFileAsync(cmd, args, { timeout: 5000 });
      return { flushed: true, command: `${cmd} ${args.join(' ')}` };
    } catch {
      // Try next resolver command.
    }
  }
  return { flushed: false, command: null };
}
