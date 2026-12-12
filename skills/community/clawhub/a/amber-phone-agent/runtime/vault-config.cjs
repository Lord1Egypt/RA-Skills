const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const secrets = require('./secrets.cjs');
function createReferences(values, backend, vaultName) {
  const entries = Object.entries(values).filter(([name, value]) => secrets.SECRET_NAMES.includes(name) && value);
  if (!entries.some(([name]) => name === 'BRIDGE_API_TOKEN')) throw new Error('Missing bridge credential for vault migration.');
  let items = {};
  if (backend === 'keychain') {
    if (process.platform !== 'darwin') throw new Error('Keychain storage requires macOS.');
    const service = `Amber.${crypto.randomUUID()}`;
    for (const [account, value] of entries) {
      secrets.command('/usr/bin/swift', [path.join(__dirname, 'keychain-write.swift')], JSON.stringify({ service, account, value }));
      items[account] = { provider: 'keychain', service, account };
    }
  } else if (backend === '1password') {
    if (!vaultName || /[\r\n]/.test(vaultName)) throw new Error('Specify the target 1Password vault name or ID.');
    const template = { title: `Amber ${crypto.randomUUID()}`, category: 'API_CREDENTIAL', fields: entries.map(([name, value]) => ({ id: name, label: name, type: 'CONCEALED', value })) };
    let created;
    try { created = JSON.parse(secrets.command('op', ['item', 'create', '--vault', vaultName, '--format=json'], JSON.stringify(template))); }
    catch { throw new Error('Could not create Amber vault item. Authenticate 1Password CLI and verify vault access.'); }
    if (!/^[a-z0-9]+$/i.test(created.id || '') || !/^[a-z0-9]+$/i.test(created.vault?.id || '')) throw new Error('Invalid 1Password item response.');
    for (const [name] of entries) items[name] = { provider: '1password', reference: `op://${created.vault.id}/${created.id}/${name}` };
  } else throw new Error('Choose keychain or 1password storage.');
  for (const [name, ref] of Object.entries(items)) if (secrets.resolveReference(ref) !== values[name]) throw new Error('Amber vault verification failed; original configuration is unchanged.');
  return { version: 1, items };
}
function persist(runtimeDir, nonsecretText, references) {
  // Persist durable nonsecret recovery references before atomically activating them.
  const filename = `secrets-${crypto.randomUUID()}.json`;
  const envPath = path.join(runtimeDir, '.env');
  const envText = nonsecretText.split(/\r?\n/).filter(line => !/^\s*(?:export\s+)?AMBER_SECRETS_FILE\s*=/.test(line)).join('\n');
  const temp = path.join(runtimeDir, `.vault-config-${crypto.randomUUID()}`);
  fs.writeFileSync(temp, `${envText}\nAMBER_SECRETS_FILE=${filename}\n`, { mode: 0o600, flag: 'wx' });
  fs.writeFileSync(path.join(runtimeDir, filename), JSON.stringify(references, null, 2) + '\n', { mode: 0o600, flag: 'wx' });
  fs.renameSync(temp, envPath);
}
module.exports = { createReferences, persist };
