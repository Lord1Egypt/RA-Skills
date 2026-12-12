#!/usr/bin/env node
// Explicit local migration only. Does not call telephony/model APIs or restart services.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import secrets from './secrets.cjs';
import vaultConfig from './vault-config.cjs';
import bridge from './bridge-credential.cjs';
const runtimeDir = path.dirname(fileURLToPath(import.meta.url));
try {
  const backend = process.argv[2];
  if (!['keychain', '1password'].includes(backend)) throw new Error('Usage: node migrate-secrets.js keychain | 1password VAULT');
  const { config, local, vault } = secrets.settings(runtimeDir);
  if (vault) throw new Error('Vault references already configured. No migration performed.');
  // Do not erase inherited environment values or imply they were removed from their source.
  if (secrets.SECRET_NAMES.some(name => process.env[name])) throw new Error('Unset exported Amber secret variables before migrating runtime/.env.');
  const envPath = path.join(runtimeDir, '.env');
  const st = fs.lstatSync(envPath);
  if (!st.isFile() || st.isSymbolicLink() || (process.getuid && st.uid !== process.getuid())) throw new Error('Migration requires an owned regular runtime/.env file.');
  const values = Object.fromEntries(secrets.SECRET_NAMES.filter(name => config[name]).map(name => [name, config[name]]));
  values.BRIDGE_API_TOKEN = bridge.resolveBridgeCredential(runtimeDir);
  // Preserve dotenv assignment syntax, including multiline/quoted values. Serializing
  // with JSON.stringify is NOT a lossless dotenv serializer.
  const dotenv = (await import('dotenv')).default;
  const originalText = fs.readFileSync(envPath, 'utf8').replace(/\r\n?/g, '\n');
  const assignment = /(?:^|^)\s*(?:export\s+)?([\w.-]+)(?:\s*=\s*?|:\s+?)(\s*'(?:\\'|[^'])*'|\s*"(?:\\"|[^"])*"|\s*`(?:\\`|[^`])*`|[^#\r\n]+)?\s*(?:#.*)?(?:$|$)/mg;
  const excluded = new Set([...secrets.SECRET_NAMES, 'AMBER_BRIDGE_TOKEN_FILE', 'AMBER_SECRETS_FILE']);
  const expected = Object.fromEntries(Object.entries(local).filter(([name]) => !excluded.has(name)));
  const text = '# Amber non-secret configuration (vault migration)\n' +
    [...originalText.matchAll(assignment)].filter(match => !excluded.has(match[1])).map(match => match[0]).join('\n');
  const parsed = dotenv.parse(text);
  if (Object.keys(parsed).length !== Object.keys(expected).length || Object.entries(expected).some(([key, value]) => parsed[key] !== value)) {
    throw new Error('Cannot preserve non-secret dotenv settings exactly; original configuration is unchanged.');
  }
  // Explicit credentials bypass the legacy token file entirely. Only capture a
  // generated-file source that was actually consumed, never an unrelated path.
  let tokenSource;
  if (!config.BRIDGE_API_TOKEN) {
    const tokenPath = path.resolve(runtimeDir, config.AMBER_BRIDGE_TOKEN_FILE || 'data/bridge-api-token');
    const tokenStat = fs.lstatSync(tokenPath);
    const contents = fs.readFileSync(tokenPath, 'utf8');
    if (tokenStat.isFile() && !tokenStat.isSymbolicLink() && !(tokenStat.mode & 0o077) &&
        (!process.getuid || tokenStat.uid === process.getuid()) &&
        /^[a-f0-9]{64}\n?$/.test(contents) && contents.trim() === values.BRIDGE_API_TOKEN) {
      tokenSource = { tokenPath, tokenStat, contents };
    }
  }
  const references = vaultConfig.createReferences(values, backend, process.argv[3]);
  vaultConfig.persist(runtimeDir, text, references);
  if (tokenSource) {
    const { tokenPath, tokenStat, contents } = tokenSource;
    const current = fs.lstatSync(tokenPath);
    if (current.isFile() && !current.isSymbolicLink() && current.ino === tokenStat.ino && current.dev === tokenStat.dev &&
        !(current.mode & 0o077) && (!process.getuid || current.uid === process.getuid()) && fs.readFileSync(tokenPath, 'utf8') === contents) fs.unlinkSync(tokenPath);
    else throw new Error('Vault configured; changed legacy token source requires manual cleanup.');
  }
  console.log('Amber secrets verified in vault; .env now contains non-secret settings and references. Restart Amber and bundled clients together.');
  console.log('Older backups/snapshots and exported environment values are not erased. Rotate previously exposed credentials.');
} catch (error) {
  // All underlying vault failures are redacted by the shared resolver.
  console.error(error.message);
  process.exitCode = 1;
}
