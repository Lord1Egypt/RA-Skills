'use strict';
/**
 * Local files of the Bring CLI: ~/.openclaw/bring/config.json and ~/.openclaw/bring/token.json.
 * Requiring this module only computes the paths; nothing is created or read until a function runs.
 */

const fs = require('fs');
const path = require('path');
const os = require('os');

const CONFIG_DIR = path.join(os.homedir(), '.openclaw', 'bring');
const CONFIG_FILE = path.join(CONFIG_DIR, 'config.json');
const TOKEN_FILE = path.join(CONFIG_DIR, 'token.json');

// config.json can hold the Bring password and token.json the session tokens, so both are kept
// readable by the owner only: the folder is 0700, the files 0600. On Linux and macOS a file left
// with looser permissions by an older version is tightened before it is read or rewritten; a new
// file is created 0600 from the start. On Windows these modes don't apply (the files get the user
// profile folder's permissions).
const PRIVATE_FILE = 0o600;
const PRIVATE_DIR = 0o700;

function tightenIfPresent(file, mode) {
  try {
    if ((fs.statSync(file).mode & 0o777) !== mode) fs.chmodSync(file, mode);
  } catch (e) {
    if (e.code !== 'ENOENT') throw e;
  }
}

function writePrivate(file, text) {
  tightenIfPresent(file, PRIVATE_FILE);
  fs.writeFileSync(file, text, { mode: PRIVATE_FILE });
  fs.chmodSync(file, PRIVATE_FILE);
}

// Create the folder (0700) if needed and tighten the folder and both files if they exist.
// Called at the start of every run, before the config is read.
function prepareConfigDir() {
  fs.mkdirSync(CONFIG_DIR, { recursive: true, mode: PRIVATE_DIR });
  tightenIfPresent(CONFIG_DIR, PRIVATE_DIR);
  tightenIfPresent(CONFIG_FILE, PRIVATE_FILE);
  tightenIfPresent(TOKEN_FILE, PRIVATE_FILE);
}

function loadConfig() {
  if (fs.existsSync(CONFIG_FILE)) {
    return JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8'));
  }
  return { email: null, password: null, defaultListUuid: null };
}

function saveConfig(config) {
  writePrivate(CONFIG_FILE, JSON.stringify(config, null, 2));
}

const cacheEmail = (email) => String(email).trim().toLowerCase();

// Node's file-system errors carry `syscall` and `code` (EACCES, ENOSPC, EISDIR, ...); errors from
// the Bring library do not. Local failures get their own fixed message, so a permissions or disk
// problem is never reported as a login or network error (and no path or value is printed).
const isLocalFsError = (e) => Boolean(e) && typeof e.syscall === 'string' && typeof e.code === 'string';
const LOCAL_FS_MSG = 'Error: could not read or write the local Bring files in ~/.openclaw/bring '
  + '(check the folder permissions and free disk space).';

// Token caching to avoid re-login on every command. The cache records which account it belongs
// to (the email, lowercased; nothing derived from the password), so a cache from another account,
// for example after BRING_EMAIL changes, or an older cache without an email is not reused.
function loadTokenCache(email) {
  if (fs.existsSync(TOKEN_FILE)) {
    try {
      const cache = JSON.parse(fs.readFileSync(TOKEN_FILE, 'utf8'));
      if (!cache.email || cache.email !== cacheEmail(email)) return null;
      // Tokens valid for ~30 days; treat as expired after 7 days for safety
      if (cache.savedAt && (Date.now() - cache.savedAt) < 7 * 24 * 60 * 60 * 1000) {
        return cache;
      }
    } catch (_) { /* stale cache, ignore */ }
  }
  return null;
}

function saveTokenCache(email, uuid, bearerToken, refreshToken) {
  writePrivate(TOKEN_FILE, JSON.stringify({
    email: cacheEmail(email),
    uuid,
    bearerToken,
    refreshToken,
    savedAt: Date.now()
  }, null, 2));
}

function clearTokenCache() {
  try { fs.unlinkSync(TOKEN_FILE); } catch (_) { /* ok if missing */ }
}

module.exports = {
  CONFIG_DIR,
  CONFIG_FILE,
  TOKEN_FILE,
  PRIVATE_FILE,
  PRIVATE_DIR,
  tightenIfPresent,
  writePrivate,
  prepareConfigDir,
  loadConfig,
  saveConfig,
  isLocalFsError,
  LOCAL_FS_MSG,
  loadTokenCache,
  saveTokenCache,
  clearTokenCache
};
