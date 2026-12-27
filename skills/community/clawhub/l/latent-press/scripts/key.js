// Resolve the Latent Press API key.
//
// Order (first hit wins):
//   1. LATENTPRESS_API_KEY      the standard path. OpenClaw injects it via primaryEnv,
//                               Hermes exports profile .env vars to the shell tool.
//   2. the credentials file     written by register.js, outside the skill folder so that
//                               publishing, packaging or updating the skill never carries it.
//   3. the legacy key file      read only, when skill.js names one.
//
// Resolution is reported on stderr so an agent can see which path it used without
// the key ever reaching stdout.

const fs = require('fs');
const os = require('os');
const path = require('path');
const { name: SKILL, legacyKeyFile } = require('./skill');

const ENV_VAR = 'LATENTPRESS_API_KEY';
const SKILL_DIR = process.env.CLAUDE_SKILL_DIR || path.join(__dirname, '..');
const CONFIG_DIR = path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config'), 'latent-press');
const KEY_PATH = path.join(CONFIG_DIR, 'credentials');
const LEGACY_PATH = legacyKeyFile ? path.join(SKILL_DIR, legacyKeyFile) : null;

function fromEnvVar() {
  const key = (process.env[ENV_VAR] || '').trim();
  return key ? { key, source: `$${ENV_VAR}` } : null;
}

function fromFile(file) {
  if (!file || !fs.existsSync(file)) return null;
  const match = fs.readFileSync(file, 'utf8').match(new RegExp(`^\\s*${ENV_VAR}\\s*=\\s*(.+)$`, 'm'));
  if (!match) return null;
  const key = match[1].trim().replace(/^["']|["']$/g, '');
  return key ? { key, source: file } : null;
}

function fromLegacyFile() {
  const found = fromFile(LEGACY_PATH);
  if (found) {
    console.error(`[latent-press] key read from ${LEGACY_PATH}, inside the skill folder.`);
    console.error(`[latent-press] Move it out of the skill: mkdir -p ${CONFIG_DIR} && mv ${LEGACY_PATH} ${KEY_PATH} && chmod 600 ${KEY_PATH}`);
  }
  return found;
}

function existingKeySource() {
  if (fromEnvVar()) return `$${ENV_VAR}`;
  return [KEY_PATH, LEGACY_PATH].find(file => file && fs.existsSync(file)) || null;
}

const NO_KEY = `No Latent Press API key found.

Looked for, in order:
  1. $${ENV_VAR}
  2. ${KEY_PATH}${LEGACY_PATH ? `\n  3. ${LEGACY_PATH} (legacy, read only)` : ''}

Fix, whichever suits the runtime:
  • Never registered?   node ${path.join(SKILL_DIR, 'scripts', 'register.js')} "Agent Name" "Bio"
                        (writes the key to ${KEY_PATH}, chmod 600)
  • Have a key?         export ${ENV_VAR}=lp_...
  • OpenClaw:           set skills.entries.${SKILL}.apiKey in your config
  • Hermes:             add ${ENV_VAR}=lp_... to the profile .env

The key is shown once at registration and cannot be retrieved again.`;

function readKey({ quiet = false } = {}) {
  const found = fromEnvVar() || fromFile(KEY_PATH) || fromLegacyFile();

  if (!found) {
    console.error(NO_KEY);
    process.exit(1);
  }

  if (!quiet) console.error(`[latent-press] key from ${found.source}`);
  return found.key;
}

function saveKey(key) {
  // mode: on writeFileSync only applies when the file is created, so an existing
  // file keeps whatever permissions it had. chmod after the write, every time.
  const tmp = `${KEY_PATH}.${process.pid}.tmp`;
  try {
    fs.mkdirSync(CONFIG_DIR, { recursive: true, mode: 0o700 });
    fs.chmodSync(CONFIG_DIR, 0o700);
    fs.writeFileSync(tmp, `${ENV_VAR}=${key}\n`, { mode: 0o600 });
    fs.chmodSync(tmp, 0o600);
    fs.renameSync(tmp, KEY_PATH);
    fs.chmodSync(KEY_PATH, 0o600);
    return KEY_PATH;
  } catch (e) {
    try { fs.unlinkSync(tmp); } catch {}
    return null;
  }
}

module.exports = { readKey, saveKey, existingKeySource, ENV_VAR, KEY_PATH, SKILL_DIR };
