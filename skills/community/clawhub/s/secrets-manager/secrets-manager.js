#!/usr/bin/env node
/**
 * Secrets Manager — Local encrypted secret store for OpenClaw agents
 *
 * Storage: AES-256-GCM encryption with a per-install master key.
 *   - secrets.json: { name: { iv, ct, tag, created, updated, rotationDays, lastRotated, rotationCount } }
 *   - .master-key: 32 random bytes, restricted permissions (owner-only)
 *   - If .master-key is lost, all stored secrets become unrecoverable
 *
 * Modes:
 *   --store <name> --stdin            → Store an encrypted value read from a pipe
 *   --get <name>                      → Check availability without displaying a value
 *   --get <name> --raw --confirm-expose → Pipe a value to an approved consumer
 *   --list                            → List secret names (not values)
 *   --delete <name> --confirm         → Delete a secret
 *   --rotate <name> --confirm         → Generate new random value
 *   --rotate --all --confirm          → Rotate all secrets
 *   --audit                           → Check expiration metadata
 *   --audit --expired                 → Only expired
 *   --audit --stale                   → Only expiring soon
 *   --cleanup-tmp                     → Remove recognized legacy injection files
 *   --status                          → Secrets status overview
 *
 * Security model:
 *   - AES-256-GCM authenticated encryption
 *   - Master key auto-generated on first store, restricted permissions (owner-only)
 *   - Per-secret random 12-byte IV
 *   - POSIX state files use restricted permissions; Windows inherits the store directory ACL
 *   - secrets.json includes auth tag → tampering causes decrypt to return null
 *   - Raw CLI output requires explicit confirmation and a non-terminal consumer
 *
 * Permissions: filesystem (memory/secrets/), env (SECRETS_DIR override, SECRETS_MASTER_KEY override)
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const os = require('os');

// ─── CREDENTIAL PATH MANAGEMENT ───────────────────────────────────────────
// These paths are dynamically managed by the skill itself — they are not
// hardcoded secrets. The skill creates, encrypts, and protects these files
// with chmod 0600 on first use. Override via SECRETS_DIR env var.
// All paths resolve relative to the private data directory, not absolute system paths.

const WORKSPACE = (() => {
  if (process.env.SECRETS_DIR) return process.env.SECRETS_DIR;
  let dir = __dirname;
  for (let i = 0; i < 10; i++) {
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})();

let SECRETS_FILE;
let MASTER_KEY_FILE;
let PERMS_FILE;
let TMP_INJECTIONS_FILE;

function setDataDirectory(dir) {
  const root = path.resolve(dir);
  SECRETS_FILE = path.join(root, 'secrets.json');
  MASTER_KEY_FILE = path.join(root, '.master-key');
  PERMS_FILE = path.join(root, 'permissions.json');
  TMP_INJECTIONS_FILE = path.join(root, '.tmp-injections.json');
}
setDataDirectory(process.env.SECRETS_DIR || path.join(WORKSPACE, 'memory', 'secrets'));

// ─── ATOMIC FILE WRITE WITH RESTRICTED PERMISSIONS (Least-Privilege) ──────
// Restricted permissions (0o600) ensure only the file owner can read secrets.
// The process must own its data directory and files on POSIX.

function ensureDir(dir) {
  const parent = path.dirname(dir);
  if (dir === parent) throw new Error('A dedicated secret store directory is required');
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  checkPrivatePath(dir, true);
}

function checkPrivatePath(target, directory = false) {
  const stat = fs.lstatSync(target);
  if (directory ? !stat.isDirectory() : !stat.isFile() || stat.nlink !== 1) {
    throw new Error('Secret store paths must be regular files and directories');
  }
  if (path.relative(target, fs.realpathSync(target))) throw new Error('Secret store cannot use linked paths');
  if (process.getuid) {
    if (stat.uid !== process.getuid()) throw new Error('Secret store must be owned by the current user');
    fs.chmodSync(target, directory ? 0o700 : 0o600);
  }
}

function writeSecure(file, data) {
  ensureDir(path.dirname(file));
  const tmp = file + '.tmp.' + crypto.randomUUID();
  try {
    fs.writeFileSync(tmp, data, { mode: 0o600, flag: 'wx' });
    fs.renameSync(tmp, file);
  } finally {
    fs.rmSync(tmp, { force: true });
  }
}

function writeJSONSecure(file, obj) {
  writeSecure(file, JSON.stringify(obj, null, 2));
}

function loadJSON(file, fallback) {
  try {
    checkPrivatePath(path.dirname(file), true);
    checkPrivatePath(file);
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') return fallback;
    throw error;
  }
}

// ─── TEMP INJECTION FILE TRACKING ─────────────────────────────────────────

/**
 * Legacy versions wrote shell scripts into the system temp directory.
 * Only remove recognizable, owned files in that directory.
 */
function removeLegacyInjection(file) {
  if (typeof file !== 'string' ||
      !/^secrets-inject-\d+-\d+\.sh$/.test(path.basename(file)) ||
      path.relative(path.resolve(os.tmpdir()), path.dirname(path.resolve(file)))) {
    throw new Error('Not a recognized legacy injection path');
  }
  if (!fs.existsSync(file)) return false;
  const stat = fs.lstatSync(file);
  if (!stat.isFile() || (process.getuid && stat.uid !== process.getuid())) {
    throw new Error('Not an owned legacy injection file');
  }
  fs.unlinkSync(file);
  return true;
}

/**
 * Remove tracked temp files. Returns { removed, missing, errors }.
 * Safe to call repeatedly — already-removed files are silently skipped.
 */
function cleanupTmpInjections({ silent = false } = {}) {
  const registry = loadJSON(TMP_INJECTIONS_FILE, { files: [] });
  const remaining = [];
  const removed = [];
  const missing = [];
  const errors = [];

  for (const entry of registry.files) {
    try {
      if (removeLegacyInjection(entry.path)) {
        removed.push(entry.path);
      } else {
        missing.push(entry.path);
      }
    } catch (e) {
      errors.push({ path: entry.path, error: e.message });
      remaining.push(entry);
    }
  }

  // Persist the cleaned-up registry (only entries we couldn't remove stay)
  writeJSONSecure(TMP_INJECTIONS_FILE, { files: remaining });

  if (!silent) {
    if (removed.length > 0) console.log(`[secrets-manager] Removed ${removed.length} temp injection file(s)`);
    if (missing.length > 0) console.log(`[secrets-manager] ${missing.length} temp file(s) already gone`);
    if (errors.length > 0) console.log(`[secrets-manager] ${errors.length} cleanup error(s)`);
  }

  return { removed, missing, errors };
}

/**
 * Cleanup temp files for a specific secret (called from rotate/delete).
 * Removes all tracked temp files that include the given secret name.
 */
function cleanupTmpForSecret(secretName) {
  const registry = loadJSON(TMP_INJECTIONS_FILE, { files: [] });
  const remaining = [];
  const removed = [];

  for (const entry of registry.files) {
    if (entry.secrets && entry.secrets.includes(secretName)) {
      try {
        removeLegacyInjection(entry.path);
        removed.push(entry.path);
      } catch (e) {
        remaining.push(entry); // keep on error
      }
    } else {
      remaining.push(entry);
    }
  }

  writeJSONSecure(TMP_INJECTIONS_FILE, { files: remaining });
  return removed;
}

// ─── MASTER KEY MANAGEMENT ────────────────────────────────────────────────

function getMasterKey() {
  // 1. Check env var override
  if (process.env.SECRETS_MASTER_KEY) {
    if (!/^[a-f0-9]{64}$/i.test(process.env.SECRETS_MASTER_KEY)) throw new Error('Invalid master key');
    return Buffer.from(process.env.SECRETS_MASTER_KEY, 'hex');
  }
  
  // 2. Load from .master-key
  if (fs.existsSync(MASTER_KEY_FILE)) {
    checkPrivatePath(path.dirname(MASTER_KEY_FILE), true);
    checkPrivatePath(MASTER_KEY_FILE);
    const stored = fs.readFileSync(MASTER_KEY_FILE, 'utf8').trim();
    if (!/^[a-f0-9]{64}$/i.test(stored)) throw new Error('Invalid master key file');
    return Buffer.from(stored, 'hex');
  }
  
  // 3. Generate new master key (first-run)
  const newKey = crypto.randomBytes(32);
  if (fs.existsSync(SECRETS_FILE)) throw new Error('Existing store is missing its master key');
  ensureDir(path.dirname(MASTER_KEY_FILE));
  try {
    fs.writeFileSync(MASTER_KEY_FILE, newKey.toString('hex'), { mode: 0o600, flag: 'wx' });
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
    return getMasterKey();
  }
  return newKey;
}

// ─── ENCRYPTION (AES-256-GCM) ─────────────────────────────────────────────

function encrypt(plaintext) {
  const key = getMasterKey();
  const iv = crypto.randomBytes(12); // 96-bit IV for GCM
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const ct = Buffer.concat([cipher.update(plaintext, 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();
  return {
    iv: iv.toString('base64'),
    ct: ct.toString('base64'),
    tag: tag.toString('base64')
  };
}

function decrypt(enc) {
  if (!enc || !enc.iv || !enc.ct || !enc.tag) return null;
  try {
    const key = getMasterKey();
    const iv = Buffer.from(enc.iv, 'base64');
    const ct = Buffer.from(enc.ct, 'base64');
    const tag = Buffer.from(enc.tag, 'base64');
    const decipher = crypto.createDecipheriv('aes-256-gcm', key, iv);
    decipher.setAuthTag(tag);
    return Buffer.concat([decipher.update(ct), decipher.final()]).toString('utf8');
  } catch (e) {
    // GCM auth tag mismatch → returns null
    return null;
  }
}

// ─── HELPERS ───────────────────────────────────────────────────────────────

function getToday() {
  return new Date().toISOString().split('T')[0];
}

function generateRandomValue(bytes = 32) {
  return crypto.randomBytes(bytes).toString('hex');
}

function maskValue(value) {
  if (!value) return '****';
  if (value.length <= 6) return '****';
  return value.substring(0, 3) + '****' + value.substring(value.length - 2);
}

// ─── STORE ─────────────────────────────────────────────────────────────────

function storeSecret(name, value) {
  if (!/^[\w.-]{1,128}$/.test(name ?? '') || name === '__proto__' || !value) {
    console.error('Usage: secrets-manager.js --store <name> --stdin');
    return null;
  }
  const secrets = loadJSON(SECRETS_FILE, {});
  const enc = encrypt(value);
  
  secrets[name] = {
    iv: enc.iv,
    ct: enc.ct,
    tag: enc.tag,
    created: secrets[name]?.created || getToday(),
    updated: getToday(),
    rotationDays: 90,
    lastRotated: getToday(),
    rotationCount: secrets[name]?.rotationCount || 0,
    retired: secrets[name]?.retired || null
  };
  
  writeJSONSecure(SECRETS_FILE, secrets);
  console.log(`[secrets-manager] Stored: ${name}`);
  return true;
}

// ─── GET ───────────────────────────────────────────────────────────────────

function getSecret(name, raw = false) {
  if (!name) {
    console.log('Usage: secrets-manager.js --get <name>');
    return null;
  }
  const secrets = loadJSON(SECRETS_FILE, {});
  if (!Object.hasOwn(secrets, name)) {
    console.log(`[secrets-manager] Secret not found: ${name}`);
    return null;
  }
  
  const value = decrypt(secrets[name]);
  if (value === null) {
    console.log(`[secrets-manager] Failed to decrypt: ${name} (tampered or wrong master key)`);
    return null;
  }
  
  if (raw) {
    process.stdout.write(value);
  } else {
    console.log(`[secrets-manager] ${name}: available`);
  }
  return value;
}

// ─── LIST ──────────────────────────────────────────────────────────────────

function listSecrets() {
  const secrets = loadJSON(SECRETS_FILE, {});
  const entries = Object.entries(secrets);
  
  if (entries.length === 0) {
    console.log('[secrets-manager] No secrets stored.');
    return;
  }
  
  console.log(`[secrets-manager] Stored secrets (${entries.length}):\n`);
  console.log(`${'Name'.padEnd(25)} ${'Updated'.padEnd(12)} ${'Expires'.padEnd(12)} ${'Age'.padEnd(8)}`);
  console.log('-'.repeat(60));
  
  for (const [name, secret] of entries) {
    const updated = secret.updated || secret.created;
    const age = Math.floor((Date.now() - new Date(updated).getTime()) / (1000 * 60 * 60 * 24));
    const expires = new Date(new Date(updated).getTime() + (secret.rotationDays || 90) * 86400000).toISOString().split('T')[0];
    const ageStr = age > 0 ? `${age}d` : 'today';
    
    console.log(`${name.padEnd(25)} ${updated.padEnd(12)} ${expires.padEnd(12)} ${ageStr.padEnd(8)}`);
  }
}

// ─── DELETE ────────────────────────────────────────────────────────────────

function deleteSecret(name, { confirm = false } = {}) {
  if (confirm !== true || !name) throw new Error('Use --delete <name> --confirm after approval');
  const secrets = loadJSON(SECRETS_FILE, {});
  if (Object.hasOwn(secrets, name)) {
    delete secrets[name];
    writeJSONSecure(SECRETS_FILE, secrets);
    // Clean up any temp injection files that contained this secret
    const cleaned = cleanupTmpForSecret(name);
    if (cleaned.length > 0) {
      console.log(`[secrets-manager] Cleaned up ${cleaned.length} temp injection file(s) for ${name}`);
    }
    console.log(`[secrets-manager] Deleted: ${name}`);
  } else {
    console.log(`[secrets-manager] Not found: ${name}`);
  }
}

// ─── ROTATE ────────────────────────────────────────────────────────────────

function rotateSecret(name, { confirm = false } = {}) {
  if (confirm !== true || !name) throw new Error('Use --rotate <name> --confirm after approval');
  const secrets = loadJSON(SECRETS_FILE, {});
  if (!Object.hasOwn(secrets, name)) {
    console.log(`[secrets-manager] Not found: ${name}`);
    return;
  }
  replaceSecretValue(secrets[name]);
  writeJSONSecure(SECRETS_FILE, secrets);
  finishRotation(name);
}

function replaceSecretValue(entry) {
  // Archive old (encrypted) value
  const { retired, ...oldEntry } = entry;
  const today = getToday();
  Object.assign(entry, encrypt(generateRandomValue()), {
    retired: { ...oldEntry, retiredAt: today },
    lastRotated: today,
    updated: today,
    rotationCount: (entry.rotationCount || 0) + 1
  });
}

function finishRotation(name) {
  // Clean up any temp injection files that contained the old value of this secret
  const cleaned = cleanupTmpForSecret(name);
  if (cleaned.length > 0) {
    console.log(`[secrets-manager] Cleaned up ${cleaned.length} temp injection file(s) containing the old value of ${name}`);
  }
  console.log(`[secrets-manager] ✅ Rotated: ${name} (new value generated — not printed for security)`);
  console.log(`[secrets-manager]   Previous encrypted value archived. Rotate again to discard archive.`);
}

function rotateAllSecrets({ confirm = false } = {}) {
  if (confirm !== true) throw new Error('Use --rotate --all --confirm after approval');
  const secrets = loadJSON(SECRETS_FILE, {});
  const entries = Object.entries(secrets);
  if (entries.length === 0) {
    console.log('[secrets-manager] No secrets to rotate.');
    return;
  }
  
  console.log(`[secrets-manager] Rotating ${entries.length} secrets...\n`);
  for (const [, entry] of entries) replaceSecretValue(entry);
  writeJSONSecure(SECRETS_FILE, secrets);
  for (const [name] of entries) finishRotation(name);
  console.log(`\n[secrets-manager] Rotated ${entries.length}/${entries.length} secrets.`);
}

// ─── AUDIT ─────────────────────────────────────────────────────────────────

function auditSecrets(filter = null) {
  const secrets = loadJSON(SECRETS_FILE, {});
  const findings = { expired: [], expiring: [] };
  
  for (const [name, secret] of Object.entries(secrets)) {
    const age = Math.floor((Date.now() - new Date(secret.updated).getTime()) / (1000 * 60 * 60 * 24));
    const rotationDays = secret.rotationDays || 90;
    
    if (age > rotationDays) {
      findings.expired.push({ name, days: age - rotationDays });
    } else if (age > rotationDays * 0.7) {
      findings.expiring.push({ name, daysLeft: rotationDays - age });
    }
    
  }
  
  console.log('[secrets-manager] Audit results:\n');
  let hasIssues = false;
  
  if (filter !== 'stale' && findings.expired.length > 0) {
    hasIssues = true;
    console.log(`  🔴 Expired (${findings.expired.length}):`);
    for (const f of findings.expired) {
      console.log(`    🔴 ${f.name}: expired ${f.days} days ago`);
    }
  }
  if (filter !== 'expired' && findings.expiring.length > 0) {
    hasIssues = true;
    console.log(`\n  🟡 Expiring soon (${findings.expiring.length}):`);
    for (const f of findings.expiring) {
      console.log(`    🟡 ${f.name}: expires in ${f.daysLeft} days`);
    }
  }
  if (!hasIssues) {
    console.log('  ✅ No issues found.');
  }
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  const secrets = loadJSON(SECRETS_FILE, {});
  const perms = loadJSON(PERMS_FILE, {});
  const masterKeyExists = fs.existsSync(MASTER_KEY_FILE);
  
  console.log('[secrets-manager] Status:\n');
  console.log(`  Encryption: AES-256-GCM (authenticated)`);
  console.log(`  Master key: ${masterKeyExists ? '✅ present (' + MASTER_KEY_FILE + ')' : '❌ MISSING'}`);
  console.log(`  Total secrets: ${Object.keys(secrets).length}`);
  console.log(`  Permissions rules: ${Object.keys(perms).length}`);
  
  if (Object.keys(secrets).length > 0) {
    const expired = Object.entries(secrets).filter(([_, s]) => {
      const age = Math.floor((Date.now() - new Date(s.updated).getTime()) / (1000 * 60 * 60 * 24));
      return age > (s.rotationDays || 90);
    });
    console.log(`  Expired: ${expired.length}`);
  }
}

// ─── CLI ───────────────────────────────────────────────────────────────────

function parseCLI() {
  const args = process.argv.slice(2);
  const result = {
    mode: 'status',
    positional: [],
    flags: {
      raw: false,
      stdin: false,
      confirmExpose: false,
      confirm: false
    }
  };
  
  const modes = new Map([
    ['--store', 'store'], ['--get', 'get'], ['--list', 'list'], ['--delete', 'delete'],
    ['--rotate', 'rotate'], ['--audit', 'audit'], ['--inject', 'inject'],
    ['--inject-stdout', 'inject'], ['--cleanup-tmp', 'cleanup'], ['--status', 'status']
  ]);
  let command;
  // Skip directory operands when locating the command.
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--dir') { i++; continue; }
    if (!modes.has(arg)) continue;
    const next = modes.get(arg);
    if (command && command !== next) throw new Error('Select exactly one secrets-manager operation');
    command = next;
  }
  if (command) result.mode = command;
  
  // Pass 2: collect flags + positionals (don't reset mode)
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--raw') result.flags.raw = true;
    else if (arg === '--stdin') result.flags.stdin = true;
    else if (arg === '--confirm-expose') result.flags.confirmExpose = true;
    else if (arg === '--confirm') result.flags.confirm = true;
    else if (arg === '--all' && result.mode === 'rotate') result.mode = 'rotate-all';
    else if (arg === '--expired' && result.mode === 'audit') result.mode = 'audit-expired';
    else if (arg === '--stale' && result.mode === 'audit') result.mode = 'audit-stale';
    else if (arg === '--dir') {
      if (!args[i + 1] || args[i + 1].startsWith('--')) throw new Error('--dir requires a directory');
      setDataDirectory(args[++i]);
    }
    else if (!arg.startsWith('--')) result.positional.push(arg);
    else if (!modes.has(arg)) throw new Error(`Unsupported option for the selected operation: ${arg}`);
  }
  
  return result;
}

function runCLI() {
  const parsed = parseCLI();
  const { mode, positional, flags } = parsed;
  
  switch (mode) {
    case 'store': {
      const name = positional[0];
      if (positional.length !== 1 || !flags.stdin || process.stdin.isTTY) {
        console.error('Usage: pipe a secret to secrets-manager.js --store <name> --stdin');
        process.exitCode = 1;
        break;
      }
      if (!storeSecret(name, fs.readFileSync(0, 'utf8'))) process.exitCode = 1;
      break;
    }
    case 'get': {
      const name = positional[0];
      if (!name) {
        console.log('Usage: secrets-manager.js --get <name> [--raw]');
      } else if (flags.raw && (!flags.confirmExpose || process.stdout.isTTY)) {
        console.error('Raw output requires --confirm-expose and a pipe to an approved consumer');
        process.exitCode = 1;
      } else if (getSecret(name, flags.raw) === null) {
        process.exitCode = 1;
      }
      break;
    }
    case 'list':
      listSecrets();
      break;
    case 'delete':
      if (positional.length !== 1) throw new Error('Specify exactly one secret to delete');
      deleteSecret(positional[0], flags);
      break;
    case 'rotate':
      if (positional.length !== 1) throw new Error('Specify exactly one secret to rotate');
      rotateSecret(positional[0], flags);
      break;
    case 'rotate-all':
      if (positional.length !== 0) throw new Error('--all cannot be combined with a secret name');
      rotateAllSecrets(flags);
      break;
    case 'audit':
      auditSecrets();
      break;
    case 'audit-expired':
      auditSecrets('expired');
      break;
    case 'audit-stale':
      auditSecrets('stale');
      break;
    case 'inject':
      console.error('Shell injection has been removed. Use a consumer that accepts the secret over stdin.');
      process.exitCode = 1;
      break;
    case 'cleanup':
      if (cleanupTmpInjections().errors.length) process.exitCode = 1;
      break;
    default:
      showStatus();
      break;
  }
}

// ─── MODULE EXPORTS (for testing) ─────────────────────────────────────────

module.exports = {
  storeSecret,
  getSecret,
  listSecrets,
  deleteSecret,
  rotateSecret,
  rotateAllSecrets,
  auditSecrets,
  showStatus,
  encrypt,
  decrypt,
  getMasterKey,
  maskValue
};

// Run CLI when invoked directly (not when required as module)
if (require.main === module) {
  try { runCLI(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
