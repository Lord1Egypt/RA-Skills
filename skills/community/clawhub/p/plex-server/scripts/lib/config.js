'use strict';
/**
 * Config storage (~/.openclaw/shield/config.json, mode 600) and the runtime token lookup.
 * Nothing is read or written on require; only the paths are computed.
 */
const fs = require('fs');
const path = require('path');
const os = require('os');

const CONFIG_DIR = path.join(os.homedir(), '.openclaw', 'shield');
const CONFIG_FILE = path.join(CONFIG_DIR, 'config.json');
const TOKEN_ENV = 'PLEX_TOKEN';

const TOKEN_HELP = `No Plex token available. Set the ${TOKEN_ENV} environment variable, run this command `
  + 'yourself in a terminal to get a hidden prompt, or pipe the token in with --token-stdin. '
  + 'Never put the token on the command line or in chat.';

const ARG_HAS_TOKEN = 'An argument contains the Plex token. The token is never passed as an argument; '
  + 'nothing was stored or sent.';

function loadConfig() {
  if (fs.existsSync(CONFIG_FILE)) {
    const config = JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8'));
    // Older versions stored base URLs with a trailing slash: drop one, so every caller (and the
    // runtime shape check) sees http(s)://host[:port].
    if (typeof config.plex_url === 'string') config.plex_url = config.plex_url.replace(/\/$/, '');
    return config;
  }
  return { shield_ip: null, adb_port: 5555, plex_token: null, plex_url: null };
}

function saveConfig(config) {
  fs.mkdirSync(CONFIG_DIR, { recursive: true });
  fs.writeFileSync(CONFIG_FILE, JSON.stringify(config, null, 2));
  fs.chmodSync(CONFIG_FILE, 0o600);
}

// Token for normal commands: environment first, then the stored config. A blank or
// whitespace-only value from either source counts as unset, as it does during setup.
function runtimeToken(config) {
  const fromEnv = (process.env[TOKEN_ENV] || '').trim();
  const stored = typeof config.plex_token === 'string' ? config.plex_token.trim() : '';
  return fromEnv || stored || null;
}

module.exports = {
  CONFIG_DIR,
  CONFIG_FILE,
  TOKEN_ENV,
  TOKEN_HELP,
  ARG_HAS_TOKEN,
  loadConfig,
  saveConfig,
  runtimeToken
};
