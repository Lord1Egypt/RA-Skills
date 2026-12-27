import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

export const ALLOWED_COOKIE_BROWSERS = [
  'chrome',
  'edge',
  'brave',
  'arc',
  'firefox',
  'safari',
  'chromium',
  'vivaldi',
  'opera',
];

const MAX_HISTORY_ITEMS = 30;

export function pluginDataDir() {
  return process.env.MEARL_VIDEO_DATA_DIR
    ? resolve(process.env.MEARL_VIDEO_DATA_DIR)
    : join(homedir(), '.mearl', 'plugins', 'video');
}

export function managedBinDir() {
  return join(pluginDataDir(), 'bin');
}

export function defaultDownloadDir() {
  const downloads = join(homedir(), 'Downloads');
  return existsSync(downloads) ? downloads : homedir();
}

function stateFilePath() {
  return join(pluginDataDir(), 'state.json');
}

function defaultState() {
  return {
    settings: {
      outputDir: defaultDownloadDir(),
      cookieBrowser: 'none',
      subtitles: false,
    },
    history: [],
  };
}

export function normalizeCookieBrowser(value) {
  if (!value || typeof value !== 'string') return 'none';
  const lower = value.trim().toLowerCase();
  if (lower === 'auto' || lower === 'none') return 'none';
  return ALLOWED_COOKIE_BROWSERS.includes(lower) ? lower : 'none';
}

export function readState() {
  const file = stateFilePath();
  if (!existsSync(file)) return defaultState();
  try {
    const parsed = JSON.parse(readFileSync(file, 'utf8'));
    const fallback = defaultState();
    const rawSettings = parsed && typeof parsed.settings === 'object' ? parsed.settings : {};
    const outputDir =
      typeof rawSettings.outputDir === 'string' && rawSettings.outputDir.trim()
        ? resolve(rawSettings.outputDir.trim())
        : fallback.settings.outputDir;
    const history = Array.isArray(parsed?.history)
      ? parsed.history
          .filter(item => item && typeof item.id === 'string' && typeof item.filePath === 'string')
          .slice(0, MAX_HISTORY_ITEMS)
      : [];
    return {
      settings: {
        outputDir,
        cookieBrowser: normalizeCookieBrowser(rawSettings.cookieBrowser),
        subtitles: Boolean(rawSettings.subtitles),
      },
      history,
    };
  } catch {
    return defaultState();
  }
}

export function writeState(state) {
  const dir = pluginDataDir();
  mkdirSync(dir, { recursive: true });
  const file = stateFilePath();
  const tmp = `${file}.${process.pid}.${Math.random().toString(36).slice(2, 8)}.tmp`;
  writeFileSync(tmp, JSON.stringify(state, null, 2), 'utf8');
  renameSync(tmp, file);
  return state;
}

export function updateSettings(patch) {
  const state = readState();
  const next = { ...state.settings };
  if (typeof patch?.outputDir === 'string' && patch.outputDir.trim()) {
    next.outputDir = resolve(patch.outputDir.trim());
  }
  if (patch?.cookieBrowser !== undefined) {
    next.cookieBrowser = normalizeCookieBrowser(patch.cookieBrowser);
  }
  if (patch?.subtitles !== undefined) {
    next.subtitles = Boolean(patch.subtitles);
  }
  writeState({ ...state, settings: next });
  return next;
}

export function appendHistory(entry) {
  const state = readState();
  const deduped = state.history.filter(item => item.filePath !== entry.filePath);
  const nextHistory = [entry, ...deduped].slice(0, MAX_HISTORY_ITEMS);
  writeState({ ...state, history: nextHistory });
  return nextHistory;
}

export function removeHistory(id) {
  const state = readState();
  const nextHistory = state.history.filter(item => item.id !== id);
  writeState({ ...state, history: nextHistory });
  return nextHistory;
}
