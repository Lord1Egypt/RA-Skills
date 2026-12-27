'use strict';

const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');

const TTL = 24 * 60 * 60 * 1000;
const VERIFY_URL = 'https://go.okki.ai/api/v1/auth/verify-email';
const valid = value => typeof value === 'string' && /^ih_[A-Za-z0-9_-]{43}$/.test(value);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');

function privateEntry(file, directory) {
  const stat = fs.lstatSync(file);
  if (directory ? !stat.isDirectory() : !stat.isFile() || stat.nlink !== 1) return false;
  return typeof process.getuid !== 'function' ||
    (stat.uid === process.getuid() && (stat.mode & 0o777) === (directory ? 0o700 : 0o600));
}

function location(root, create) {
  const home = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
  if (!path.isAbsolute(home)) throw new Error('Invalid config home');
  const config = path.join(home, 'okki-go');
  const dir = path.join(config, 'registration-handoffs');
  const real = fs.realpathSync(root);
  const base = path.dirname(path.dirname(real));
  const configPath = fs.realpathSync(config);
  if (!fs.lstatSync(config).isDirectory() || configPath === base || configPath.startsWith(base + path.sep)) {
    throw new Error('Invalid config directory');
  }
  if (create && !fs.existsSync(dir)) fs.mkdirSync(dir, { mode: 0o700 });
  if (!privateEntry(dir, true)) throw new Error('Insecure directory');
  return path.join(dir, digest(real));
}

// Bind to this install generation as well as the canonical directory. A failed
// cleanup must not silently activate an older ticket after a reinstall.
function generation(root) {
  return digest(fs.readFileSync(path.join(root, '.okki-go-manifest.json')));
}

function read(file) {
  if (!fs.existsSync(file) || !privateEntry(file, false)) return null;
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return null; }
}

function save(root, ticket) {
  let temp;
  try {
    const file = location(root, valid(ticket));
    if (!valid(ticket)) {
      fs.rmSync(file, { force: true });
      return;
    }
    const previous = read(file);
    const now = Date.now();
    const expires = previous?.ticket === ticket ? previous.expires : now + TTL;
    if (!Number.isSafeInteger(expires) || expires <= now || expires > now + TTL) {
      fs.rmSync(file, { force: true });
      return;
    }
    temp = `${file}.${crypto.randomBytes(16).toString('hex')}`;
    fs.writeFileSync(temp, JSON.stringify({ ticket, expires, generation: generation(root) }),
      { flag: 'wx', mode: 0o600 });
    fs.renameSync(temp, file);
  } catch {
    // Attribution is optional. Never report a ticket or block installation.
    if (temp) try { fs.unlinkSync(temp); } catch { /* best effort */ }
  }
}

function verificationTicket(root, url) {
  if (url !== VERIFY_URL) return '';
  try {
    const file = location(root, false);
    const record = read(file);
    const now = Date.now();
    if (record && valid(record.ticket) && Number.isSafeInteger(record.expires) &&
        record.expires > now && record.expires <= now + TTL && record.generation === generation(root)) {
      return record.ticket;
    }
    if (record) fs.unlinkSync(file);
  } catch { /* missing or inaccessible */ }
  return '';
}

module.exports = { save, verificationTicket };
