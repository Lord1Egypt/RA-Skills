'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const FILE_MODE = 0o600;
const STATE_VERSION = '1.0';

function normalizeReplyToEmail(value) {
  const email = String(value || '').trim();
  if (!email || email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    throw new Error('reply-to must be a valid email address.');
  }
  return email;
}

function skillRoot() {
  return path.resolve(__dirname, '..', '..');
}

function configHome(env = process.env) {
  if (env.XDG_CONFIG_HOME) return env.XDG_CONFIG_HOME;
  const home = env.HOME || os.homedir();
  return path.join(home, '.config');
}

function replyToScopeId(options = {}) {
  const root = options.skillRoot || skillRoot();
  // The package install id is machine/account scoped and can be shared by
  // several Agent clients. The installed skill root is the Agent-local scope:
  // upgrades keep the same path, while separate clients install to different
  // roots and therefore cannot overwrite each other's preference.
  const scopeSource = fs.realpathSync(root);
  return crypto.createHash('sha256').update(scopeSource).digest('hex').slice(0, 24);
}

function replyToStatePath(options = {}) {
  const home = options.configHome || configHome(options.env || process.env);
  return path.join(home, 'okki-go', 'agents', replyToScopeId(options), 'reply-to.json');
}

function loadReplyToPreference(options = {}) {
  const file = replyToStatePath(options);
  if (!fs.existsSync(file)) {
    return { email: null, path: file, recovered: false };
  }

  try {
    const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
    const email = normalizeReplyToEmail(parsed.reply_to_email);
    ensureMode(file);
    return { email, path: file, recovered: false };
  } catch (_) {
    const backup = `${file}.corrupt.${Date.now()}`;
    fs.renameSync(file, backup);
    return { email: null, path: file, recovered: true, backup_path: backup };
  }
}

function saveReplyToPreference(value, options = {}) {
  const email = normalizeReplyToEmail(value);
  const file = replyToStatePath(options);
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  const temp = `${file}.tmp-${process.pid}-${Date.now()}`;
  const state = {
    version: STATE_VERSION,
    reply_to_email: email,
    updated_at: new Date().toISOString()
  };
  try {
    fs.writeFileSync(temp, `${JSON.stringify(state, null, 2)}\n`, { mode: FILE_MODE });
    fs.renameSync(temp, file);
    fs.chmodSync(file, FILE_MODE);
  } catch (error) {
    try { fs.unlinkSync(temp); } catch (_) { /* best effort */ }
    throw error;
  }
  return { email, path: file };
}

function clearReplyToPreference(options = {}) {
  const file = replyToStatePath(options);
  try {
    fs.unlinkSync(file);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  return { path: file };
}

function ensureMode(file) {
  const mode = fs.statSync(file).mode & 0o777;
  if (mode !== FILE_MODE) fs.chmodSync(file, FILE_MODE);
}

module.exports = {
  clearReplyToPreference,
  loadReplyToPreference,
  normalizeReplyToEmail,
  replyToScopeId,
  replyToStatePath,
  saveReplyToPreference
};
