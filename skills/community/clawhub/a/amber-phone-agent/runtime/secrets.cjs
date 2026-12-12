// Credential values stay in trusted process memory; references alone are saved on disk.
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const SECRET_NAMES = Object.freeze(['TWILIO_AUTH_TOKEN', 'OPENAI_API_KEY', 'OPENAI_WEBHOOK_SECRET', 'VOICE_WEBHOOK_SECRET', 'TELNYX_API_KEY', 'OPENCLAW_GATEWAY_TOKEN', 'BRIDGE_API_TOKEN']);
const cache = new Map();
function command(executable, args, input) {
  const env = {};
  for (const name of ['PATH', 'HOME', 'USER', 'LOGNAME', 'TMPDIR', 'LANG', 'SSH_AUTH_SOCK']) if (process.env[name]) env[name] = process.env[name];
  if (executable === 'op') for (const [name, value] of Object.entries(process.env)) if (name.startsWith('OP_')) env[name] = value;
  const result = spawnSync(executable, args, { env, input, encoding: 'utf8', timeout: 30000, maxBuffer: 1024 * 1024, windowsHide: true });
  // Provider output/errors may contain credentials. Never propagate them.
  if (result.error || result.status !== 0) throw new Error('Amber vault operation failed; unlock/authenticate the configured vault and retry.');
  return result.stdout.replace(/\r?\n$/, '');
}
function settings(runtimeDir) {
  const dotenv = require('dotenv');
  const envPath = path.join(runtimeDir, '.env');
  const local = fs.existsSync(envPath) ? dotenv.parse(fs.readFileSync(envPath)) : {};
  const config = { ...local, ...process.env };
  const explicit = config.AMBER_SECRETS_FILE;
  const file = path.resolve(runtimeDir, explicit || 'secrets.json');
  if (!fs.existsSync(file)) {
    if (explicit) throw new Error('Amber vault reference file is missing. No plaintext fallback is allowed.');
    return { config, local, vault: null };
  }
  let vault;
  try {
    const st = fs.lstatSync(file);
    if (!st.isFile() || st.isSymbolicLink()) throw new Error();
    vault = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (vault.version !== 1 || !vault.items || typeof vault.items !== 'object' || Array.isArray(vault.items)) throw new Error();
    for (const name of Object.keys(vault.items)) if (!SECRET_NAMES.includes(name)) throw new Error();
  } catch { throw new Error('Invalid Amber vault reference file.'); }
  // Reject ambiguous plaintext credentials rather than silently using stale values.
  if (SECRET_NAMES.some(name => local[name] || process.env[name])) throw new Error('Remove plaintext secret settings before using Amber vault references.');
  if (!vault.items.BRIDGE_API_TOKEN) throw new Error('Amber vault references require a stable BRIDGE_API_TOKEN.');
  return { config, local, vault };
}
function resolveReference(ref) {
  if (!ref || typeof ref !== 'object') throw new Error('Invalid Amber secret reference.');
  let value;
  if (ref.provider === '1password' && typeof ref.reference === 'string' && /^op:\/\/[^\r\n]+$/.test(ref.reference)) {
    value = command('op', ['read', '--no-newline', ref.reference]);
  } else if (ref.provider === 'keychain' && typeof ref.service === 'string' && typeof ref.account === 'string' && ref.service && ref.account) {
    if (process.platform !== 'darwin') throw new Error('Amber Keychain secrets require macOS.');
    value = command('/usr/bin/security', ['find-generic-password', '-s', ref.service, '-a', ref.account, '-w']);
  } else throw new Error('Unsupported Amber secret reference.');
  if (!value || /[\r\n\0]/.test(value)) throw new Error('Amber vault returned an empty or invalid credential.');
  return value;
}
function loadConfig(runtimeDir) {
  if (cache.has(runtimeDir)) return cache.get(runtimeDir);
  const { config, vault } = settings(runtimeDir);
  if (vault) for (const [name, ref] of Object.entries(vault.items)) {
    let resolved;
    Object.defineProperty(config, name, { enumerable: true, configurable: false, get() {
      if (resolved === undefined) resolved = resolveReference(ref);
      return resolved;
    }});
  }
  cache.set(runtimeDir, config);
  return config;
}
function bridgeCredential(runtimeDir) {
  const { config, vault } = settings(runtimeDir);
  if (vault) return resolveReference(vault.items.BRIDGE_API_TOKEN);
  return config.BRIDGE_API_TOKEN || null;
}
module.exports = { SECRET_NAMES, command, settings, resolveReference, loadConfig, bridgeCredential };
