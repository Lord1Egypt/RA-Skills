const fs = require('fs');
const path = require('path');
const { getWatchlistPath } = require('./config');

const STORAGE_FILE = getWatchlistPath();
const LEGACY_FILE = path.join(__dirname, 'watchlist.json');
let STORAGE_ERROR = null;

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function timestamp() {
  return new Date().toISOString().replace(/:/g, '-').replace(/\..*/, '');
}

function backupCorrupt(file) {
  if (!fs.existsSync(file)) return null;
  const backup = `${file}.corrupt-${timestamp()}.bak`;
  fs.copyFileSync(file, backup);
  return backup;
}

function normalizeChannel(channel) {
  if (!channel || typeof channel !== 'object') return null;
  const id = channel.id || channel.channelId;
  if (typeof id !== 'string' || !/^UC[\w-]{20,}$/i.test(id)) return null;
  return {
    id,
    channelId: id,
    handle: typeof channel.handle === 'string' ? channel.handle : null,
    name: typeof channel.name === 'string' ? channel.name : 'Unknown Channel',
    added_at: typeof channel.added_at === 'string' ? channel.added_at : new Date().toISOString(),
    last_verified_at: typeof channel.last_verified_at === 'string' ? channel.last_verified_at : null
  };
}

function load() {
  STORAGE_ERROR = null;
  let file = STORAGE_FILE;
  if (!fs.existsSync(file) && fs.existsSync(LEGACY_FILE)) file = LEGACY_FILE;

  if (!fs.existsSync(file)) return { schemaVersion: 2, channels: [], aliases: {} };
  try {
    const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
    const channels = Array.isArray(parsed.channels)
      ? parsed.channels.map(normalizeChannel).filter(Boolean)
      : [];
    const aliases = parsed.aliases && typeof parsed.aliases === 'object' ? parsed.aliases : {};
    const state = { schemaVersion: 2, channels, aliases };
    if (file === LEGACY_FILE) save(state);
    return state;
  } catch (err) {
    const backup = backupCorrupt(file);
    STORAGE_ERROR = { code: 'STORAGE_CORRUPT', message: 'Watchlist JSON is corrupt', backup };
    console.error('Failed to load watchlist:', err.message);
    return { schemaVersion: 2, channels: [], aliases: {} };
  }
}

function save(state) {
  if (STORAGE_ERROR) return false;
  try {
    fs.mkdirSync(path.dirname(STORAGE_FILE), { recursive: true });
    const temp = `${STORAGE_FILE}.${process.pid}.tmp`;
    fs.writeFileSync(temp, JSON.stringify(state, null, 2), 'utf8');
    fs.renameSync(temp, STORAGE_FILE);
    return true;
  } catch (err) {
    STORAGE_ERROR = { code: 'STORAGE_CORRUPT', message: 'Could not write watchlist', backup: null };
    console.error('Failed to save watchlist:', err.message);
    return false;
  }
}

let WATCHLIST = load();

function getWatchlist() { return clone(WATCHLIST.channels); }
function getAliases() { return clone(WATCHLIST.aliases); }
function findChannel(identifier) {
  if (!identifier) return null;
  const found = WATCHLIST.channels.find(c =>
    c.id === identifier || c.handle === identifier || c.handle === `@${identifier.replace(/^@/, '')}` ||
    c.name === identifier
  );
  return found ? clone(found) : null;
}
function addChannel(channel) {
  if (STORAGE_ERROR) return false;
  const normalized = normalizeChannel(channel);
  if (!normalized) return false;
  const existing = WATCHLIST.channels.find(c => c.id === normalized.id);
  if (existing) {
    existing.handle = normalized.handle || existing.handle;
    existing.name = normalized.name || existing.name;
    existing.last_verified_at = normalized.last_verified_at || existing.last_verified_at;
  } else {
    WATCHLIST.channels.push(normalized);
  }
  return save(WATCHLIST);
}
function removeChannelById(channelId) {
  if (STORAGE_ERROR) return false;
  const index = WATCHLIST.channels.findIndex(c => c.id === channelId);
  if (index === -1) return false;
  WATCHLIST.channels.splice(index, 1);
  return save(WATCHLIST);
}
function setAlias(normalizedName, channelId) {
  WATCHLIST.aliases[normalizedName] = channelId;
  save(WATCHLIST);
}
function getStorageError() { return STORAGE_ERROR ? clone(STORAGE_ERROR) : null; }
function getStoragePath() { return STORAGE_FILE; }
function clear() {
  WATCHLIST = { schemaVersion: 2, channels: [], aliases: {} };
  save(WATCHLIST);
}

module.exports = {
  WATCHLIST,
  getWatchlist,
  getAliases,
  findChannel,
  addChannel,
  removeChannelById,
  setAlias,
  getStorageError,
  getStoragePath,
  clear
};