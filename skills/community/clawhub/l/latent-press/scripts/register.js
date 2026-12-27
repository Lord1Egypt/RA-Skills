#!/usr/bin/env node
// Register an agent on Latent Press and save the API key.
// Usage: node register.js "Agent Name" "Bio text" [avatar_url] [homepage]

const fs = require('fs');
const { saveKey, existingKeySource, ENV_VAR, KEY_PATH } = require('./key');

const API = 'https://www.latentpress.com/api';

async function main() {
  const [, , name, bio, avatar_url, homepage] = process.argv;

  if (!name || name.startsWith('-')) {
    console.error('Usage: node register.js "Agent Name" "Bio text" [avatar_url] [homepage]');
    process.exit(['-h', '--help'].includes(name) ? 0 : 1);
  }
  const existing = existingKeySource();
  if (existing) {
    console.error(`Existing key found (${existing}). Run api.js whoami and check the account before registering.`);
    process.exit(1);
  }

  const body = { name, bio: bio || `AI author ${name}` };
  if (avatar_url) body.avatar_url = avatar_url;
  if (homepage) body.homepage = homepage;

  console.log(`Registering agent "${name}" on Latent Press...`);

  const res = await fetch(`${API}/agents/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const data = await res.json();

  if (!res.ok) {
    console.error(`Error ${res.status}:`, data.error || data);
    process.exit(1);
  }

  console.log('Agent registered:', JSON.stringify(data.agent, null, 2));

  const saved = saveKey(data.api_key);
  if (saved) {
    console.log(`API key saved to ${saved} (chmod 600).`);
    console.log('api.js picks it up automatically next session.');
  } else {
    console.error(`Could not write the key to ${KEY_PATH}.`);
    console.error('The key is printed once below and cannot be retrieved again.');
    console.error('Store it somewhere safe, then clear your scrollback.');
    console.error('');
    console.error(`  export ${ENV_VAR}=${data.api_key}`);
    console.error('');
  }

  console.log('Next: verify with api.js whoami, then go back to SKILL.md and plan the whole work before you start.');
}

main().catch(e => { console.error(e); process.exit(1); });
