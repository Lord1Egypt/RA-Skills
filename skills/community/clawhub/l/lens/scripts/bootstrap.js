import fs from 'fs';
import os from 'os';
import path from 'path';
import { execFileSync } from 'child_process';
import { createRequire } from 'module';
import { fileURLToPath, pathToFileURL } from 'url';

const __filename = fs.realpathSync(fileURLToPath(import.meta.url));
const __dirname = path.dirname(__filename);
const requireModule = createRequire(import.meta.url);

export const SKILL_DIR = path.resolve(__dirname, '..');
export const HOME_DIR = process.env.HOME || os.homedir();
export const LENS_DIR = path.join(HOME_DIR, '.lens');
export const DEFAULT_SOURCES = ['antigravity', 'claude', 'codex', 'openclaw'];
export const VALID_RUNNERS = ['antigravity', 'claude', 'codex', 'openclaw', 'none'];
export const VALID_PHASES = ['onboarding', 'stabilizing', 'habitual'];
export const CANONICAL_LENS_FILES = [
  'AXIOM.yaml',
  'ETHOS.yaml',
  'MODUS.yaml',
  'README.md',
  '.gitignore'
];
export const CANONICAL_GITIGNORE_LINES = [
  '*',
  '!.gitignore',
  '!AXIOM.yaml',
  '!ETHOS.yaml',
  '!MODUS.yaml',
  '!README.md'
];

const CONFLICT_MARKER_REGEX = /^(?:<{7}|={7}|>{7})(?: |$)/m;

let cachedSqlite = undefined;
let cachedTemplatePendingCount = undefined;

export function loadSqlite() {
  if (cachedSqlite !== undefined) return cachedSqlite;
  try {
    cachedSqlite = requireModule('node:sqlite');
  } catch (e) {
    cachedSqlite = null;
  }
  return cachedSqlite;
}

export function checkAccess(err) {
  if (err && (err.code === 'EPERM' || err.code === 'EACCES')) {
    console.error(`LENS_ACCESS_DENIED: Permission denied accessing ${err.path || LENS_DIR}. Grant scoped access to ~/.lens through your platform's permission mechanism and retry.`);
    process.exit(1);
  }
}

export function statIfAccessible(targetPath) {
  try {
    return fs.statSync(targetPath);
  } catch (err) {
    checkAccess(err);
    return null;
  }
}

export function isDirOrSymlinkDir(parentDir, dirent) {
  if (!dirent) return false;
  if (dirent.isDirectory()) return true;
  if (dirent.isSymbolicLink()) {
    const stats = statIfAccessible(path.join(parentDir, dirent.name));
    return Boolean(stats && stats.isDirectory());
  }
  return false;
}

export function hasGitConflictMarkers(filePath) {
  try {
    if (!fs.existsSync(filePath)) return false;
    const raw = fs.readFileSync(filePath, 'utf8');
    return CONFLICT_MARKER_REGEX.test(raw);
  } catch (e) {
    return false;
  }
}

export function expandHomePath(rawPath, homeDir = HOME_DIR) {
  if (typeof rawPath !== 'string') return '';
  const trimmed = rawPath.trim();
  if (!trimmed) return '';
  if (trimmed === '~') return homeDir || trimmed;
  if (trimmed.startsWith('~/') || trimmed.startsWith('~\\')) {
    return homeDir ? path.join(homeDir, trimmed.slice(2)) : trimmed;
  }
  return trimmed;
}

function formatShellPath(targetPath) {
  return /\s/.test(targetPath) ? JSON.stringify(targetPath) : targetPath;
}

function skipJson5Trivia(src, startIdx) {
  let idx = startIdx;
  while (idx < src.length) {
    const ch = src[idx];
    const next = src[idx + 1];
    if (ch === ' ' || ch === '\t' || ch === '\r' || ch === '\n' || ch === '\uFEFF') {
      idx++;
      continue;
    }
    if (ch === '/' && next === '/') {
      idx += 2;
      while (idx < src.length && src[idx] !== '\n' && src[idx] !== '\r') idx++;
      continue;
    }
    if (ch === '/' && next === '*') {
      idx += 2;
      while (idx < src.length && !(src[idx] === '*' && src[idx + 1] === '/')) idx++;
      if (idx < src.length) idx += 2;
      continue;
    }
    break;
  }
  return idx;
}

export function parseJsonLoose(raw) {
  if (typeof raw !== 'string') return null;
  const cleaned = raw.replace(/^\uFEFF/, '').trim();
  if (!cleaned) return null;
  try {
    return JSON.parse(cleaned);
  } catch (fastErr) {}

  const tokens = [];
  const stack = [];
  let expectingKey = false;
  let i = 0;

  while (i < cleaned.length) {
    i = skipJson5Trivia(cleaned, i);
    if (i >= cleaned.length) break;

    const ch = cleaned[i];

    if (ch === '"' || ch === "'") {
      const quote = ch;
      let out = '"';
      i++;
      while (i < cleaned.length) {
        const c = cleaned[i];
        if (c === '\\') {
          const next = cleaned[i + 1];
          if (next === undefined) {
            i++;
            break;
          }
          if (next === '\r' && cleaned[i + 2] === '\n') {
            i += 3;
            continue;
          }
          if (next === '\n' || next === '\r') {
            i += 2;
            continue;
          }
          if (next === "'") {
            out += "'";
            i += 2;
            continue;
          }
          if (next === '"') {
            out += '\\"';
            i += 2;
            continue;
          }
          if (next === 'v') {
            out += '\\u000b';
            i += 2;
            continue;
          }
          if (next === '0' && !/[0-9]/.test(cleaned[i + 2] || '')) {
            out += '\\u0000';
            i += 2;
            continue;
          }
          if (next === 'x' && /^[0-9a-fA-F]{2}$/.test(cleaned.slice(i + 2, i + 4))) {
            out += `\\u00${cleaned.slice(i + 2, i + 4)}`;
            i += 4;
            continue;
          }
          if ('\\/bfnrt'.includes(next)) {
            out += `\\${next}`;
            i += 2;
            continue;
          }
          if (next === 'u' && /^[0-9a-fA-F]{4}$/.test(cleaned.slice(i + 2, i + 6))) {
            out += `\\u${cleaned.slice(i + 2, i + 6)}`;
            i += 6;
            continue;
          }
          out += next === '"' ? '\\"' : next;
          i += 2;
          continue;
        }
        if (c === quote) {
          i++;
          break;
        }
        if (c === '"' && quote === "'") {
          out += '\\"';
          i++;
          continue;
        }
        const code = c.charCodeAt(0);
        if (code < 0x20) {
          if (c === '\n') out += '\\n';
          else if (c === '\r') out += '\\r';
          else if (c === '\t') out += '\\t';
          else out += `\\u${code.toString(16).padStart(4, '0')}`;
          i++;
          continue;
        }
        out += c;
        i++;
      }
      out += '"';
      tokens.push(out);
      expectingKey = false;
      continue;
    }

    if (ch === '{') {
      tokens.push('{');
      stack.push('{');
      expectingKey = true;
      i++;
      continue;
    }

    if (ch === '[') {
      tokens.push('[');
      stack.push('[');
      expectingKey = false;
      i++;
      continue;
    }

    if (ch === '}' || ch === ']') {
      if (tokens[tokens.length - 1] === ',') tokens.pop();
      stack.pop();
      tokens.push(ch);
      expectingKey = false;
      i++;
      continue;
    }

    if (ch === ',') {
      tokens.push(',');
      expectingKey = stack[stack.length - 1] === '{';
      i++;
      continue;
    }

    if (ch === ':') {
      tokens.push(':');
      expectingKey = false;
      i++;
      continue;
    }

    let end = i;
    while (
      end < cleaned.length &&
      !' \t\r\n{}[],:"\'/'.includes(cleaned[end])
    ) {
      end++;
    }
    if (end === i) {
      return JSON.parse(cleaned);
    }

    const word = cleaned.slice(i, end);
    const lookahead = skipJson5Trivia(cleaned, end);
    if (expectingKey && cleaned[lookahead] === ':') {
      tokens.push(JSON.stringify(word));
    } else if (/^[+-]?0[xX][0-9a-fA-F]+$/.test(word)) {
      const sign = word.startsWith('-') ? -1 : 1;
      const hexDigits = word.replace(/^[+-]?0[xX]/, '');
      tokens.push(String(sign * parseInt(hexDigits, 16)));
    } else if (/^[+-]?\.\d+(?:[eE][+-]?\d+)?$/.test(word)) {
      const sign = word.startsWith('-') ? '-' : '';
      tokens.push(`${sign}0${word.replace(/^[+-]/, '')}`);
    } else if (/^[+-]?\d+\.(?:[eE][+-]?\d+)?$/.test(word)) {
      const normalized = word.replace(/^\+/, '').replace(/\.([eE]|$)/, '.0$1');
      tokens.push(normalized);
    } else if (/^\+\d/.test(word)) {
      tokens.push(word.slice(1));
    } else if (word === 'Infinity' || word === '+Infinity' || word === '-Infinity' || word === 'NaN') {
      tokens.push('null');
    } else {
      tokens.push(word);
    }
    expectingKey = false;
    i = end;
  }

  return JSON.parse(tokens.join(''));
}

export function resolveOpenClawPaths(homeDir = HOME_DIR) {
  const profile = process.env.OPENCLAW_PROFILE ? process.env.OPENCLAW_PROFILE.trim() : '';
  const defaultDirName = profile && profile !== 'default' ? `.openclaw-${profile}` : '.openclaw';
  let baseDir = homeDir ? path.join(homeDir, defaultDirName) : '';

  if (process.env.OPENCLAW_HOME && process.env.OPENCLAW_HOME.trim()) {
    const rawHome = expandHomePath(process.env.OPENCLAW_HOME, homeDir);
    const nested = path.join(rawHome, defaultDirName);
    baseDir = path.basename(rawHome).startsWith('.openclaw') || !statIfAccessible(nested) ? rawHome : nested;
  }

  const stateDir = process.env.OPENCLAW_STATE_DIR && process.env.OPENCLAW_STATE_DIR.trim()
    ? expandHomePath(process.env.OPENCLAW_STATE_DIR, homeDir)
    : baseDir;

  const configCandidates = [];
  if (process.env.OPENCLAW_CONFIG_PATH && process.env.OPENCLAW_CONFIG_PATH.trim()) {
    configCandidates.push(expandHomePath(process.env.OPENCLAW_CONFIG_PATH, homeDir));
  }
  if (stateDir) configCandidates.push(path.join(stateDir, 'openclaw.json'));
  if (baseDir && baseDir !== stateDir) configCandidates.push(path.join(baseDir, 'openclaw.json'));

  const configPath = configCandidates.find(p => Boolean(statIfAccessible(p))) || configCandidates[0] || '';
  return { baseDir, stateDir, configPath };
}

export function resolveClaudeDir(homeDir = HOME_DIR) {
  if (process.env.CLAUDE_CONFIG_DIR && process.env.CLAUDE_CONFIG_DIR.trim()) {
    return expandHomePath(process.env.CLAUDE_CONFIG_DIR, homeDir);
  }
  return homeDir ? path.join(homeDir, '.claude') : '';
}

export function resolveCodexDir(homeDir = HOME_DIR) {
  if (process.env.CODEX_HOME && process.env.CODEX_HOME.trim()) {
    return expandHomePath(process.env.CODEX_HOME, homeDir);
  }
  return homeDir ? path.join(homeDir, '.codex') : '';
}

const packagePath = path.join(SKILL_DIR, 'package.json');
const LENS_VERSION = JSON.parse(fs.readFileSync(packagePath, 'utf8')).version;
const isMain = Boolean(
  process.argv[1] &&
  fs.existsSync(process.argv[1]) &&
  fs.realpathSync(path.resolve(process.argv[1])) === __filename
);

export function readOpenClawConfig(homeDir = HOME_DIR) {
  try {
    const { configPath } = resolveOpenClawPaths(homeDir);
    if (configPath && statIfAccessible(configPath)) {
      return parseJsonLoose(fs.readFileSync(configPath, 'utf8'));
    }
  } catch (e) {
    checkAccess(e);
  }
  return null;
}

function extractJobsFromValue(val, outJobs, seenKeys) {
  if (!val) return;
  if (typeof val === 'string') {
    const trimmed = val.trim();
    if (!trimmed || (!trimmed.startsWith('{') && !trimmed.startsWith('['))) return;
    try {
      extractJobsFromValue(parseJsonLoose(trimmed), outJobs, seenKeys);
    } catch (e) {}
    return;
  }
  if (Array.isArray(val)) {
    for (const item of val) extractJobsFromValue(item, outJobs, seenKeys);
    return;
  }
  if (typeof val === 'object') {
    if (Array.isArray(val.jobs)) {
      extractJobsFromValue(val.jobs, outJobs, seenKeys);
      return;
    }
    const looksLikeJob = Boolean(
      (typeof val.name === 'string' || typeof val.id === 'string' || typeof val.jobId === 'string') &&
      (val.payload || val.schedule || val.message || val.text)
    );
    if (looksLikeJob) {
      const key = `${val.id || val.jobId || ''}::${val.name || ''}`;
      if (!seenKeys.has(key)) {
        seenKeys.add(key);
        outJobs.push(val);
      }
    }
  }
}

function parseCronColumn(raw, fallbackKey) {
  if (typeof raw !== 'string') {
    return raw && typeof raw === 'object' ? raw : undefined;
  }
  const trimmed = raw.trim();
  if (!trimmed) return undefined;
  try {
    const parsed = parseJsonLoose(trimmed);
    return parsed && typeof parsed === 'object' ? parsed : { [fallbackKey]: trimmed };
  } catch (e) {
    return { [fallbackKey]: trimmed };
  }
}

export function readOpenClawCronJobs(homeDir = HOME_DIR, openclawConfig = null) {
  const jobs = [];
  const seenKeys = new Set();
  const allJobs = [];
  const allSeenKeys = new Set();
  let envAuthoritative = false;

  const addActiveAndAll = val => {
    extractJobsFromValue(val, jobs, seenKeys);
    extractJobsFromValue(val, allJobs, allSeenKeys);
  };

  if (process.env.OPENCLAW_CRON_LIST && process.env.OPENCLAW_CRON_LIST.trim()) {
    try {
      const parsed = parseJsonLoose(process.env.OPENCLAW_CRON_LIST);
      addActiveAndAll(parsed);
      envAuthoritative = true;
    } catch (e) {}
  }

  const cfg = openclawConfig || readOpenClawConfig(homeDir);
  if (cfg) {
    addActiveAndAll(cfg.cron?.jobs || cfg.jobs);
  }

  const { baseDir, stateDir } = resolveOpenClawPaths(homeDir);
  const jsonStores = new Set();
  if (stateDir) jsonStores.add(path.join(stateDir, 'cron', 'jobs.json'));
  if (baseDir) jsonStores.add(path.join(baseDir, 'cron', 'jobs.json'));
  if (typeof cfg?.cron?.store === 'string' && cfg.cron.store.trim()) {
    jsonStores.add(expandHomePath(cfg.cron.store, homeDir));
  }

  let hasJsonStore = false;
  for (const storePath of jsonStores) {
    if (!storePath || !statIfAccessible(storePath)) continue;
    try {
      const parsed = parseJsonLoose(fs.readFileSync(storePath, 'utf8'));
      addActiveAndAll(parsed);
      hasJsonStore = true;
    } catch (e) {
      checkAccess(e);
    }
  }

  const sqliteCandidates = new Set();
  if (stateDir) {
    sqliteCandidates.add(path.join(stateDir, 'state', 'openclaw.sqlite'));
    sqliteCandidates.add(path.join(stateDir, 'openclaw.sqlite'));
  }
  if (baseDir) {
    sqliteCandidates.add(path.join(baseDir, 'state', 'openclaw.sqlite'));
    sqliteCandidates.add(path.join(baseDir, 'openclaw.sqlite'));
  }

  let hasSqliteStore = false;
  let hasCronJobsTable = false;

  for (const dbPath of sqliteCandidates) {
    if (!dbPath || !statIfAccessible(dbPath)) continue;
    hasSqliteStore = true;
    const sqlite = loadSqlite();
    if (!sqlite) break;
    try {
      const db = new sqlite.DatabaseSync(dbPath, { readOnly: true, timeout: 5000 });
      try {
        const tables = db.prepare(
          "SELECT name FROM sqlite_master WHERE type = 'table' AND (name LIKE '%cron%' OR name LIKE '%state%' OR name LIKE '%kv%' OR name LIKE '%singleton%')"
        ).all();
        for (const t of tables) {
          if (!t?.name || !/^[A-Za-z0-9_]+$/.test(t.name)) continue;
          const isCronTable = /cron/i.test(t.name);
          const isHistoryTable = /(?:run|history|log|event|quarantine)s?$/i.test(t.name);
          if (t.name === 'cron_jobs') hasCronJobsTable = true;

          const cols = db.prepare(`PRAGMA table_info(${t.name})`).all();
          const textCols = cols
            .filter(c => c?.name && /^[A-Za-z0-9_]+$/.test(c.name) && !/blob/i.test(String(c.type || '')))
            .map(c => c.name);
          if (textCols.length === 0) continue;

          const rows = isCronTable && !isHistoryTable
            ? db.prepare(`SELECT ${textCols.join(', ')} FROM ${t.name}`).all()
            : db.prepare(`SELECT ${textCols.join(', ')} FROM ${t.name} LIMIT 200`).all();

          const targetJobs = isHistoryTable ? allJobs : jobs;
          const targetSeen = isHistoryTable ? allSeenKeys : seenKeys;

          for (const row of rows) {
            if (!row || typeof row !== 'object') continue;
            const rowEnabled = row.enabled === undefined || row.enabled === null
              ? true
              : Boolean(row.enabled !== 0 && row.enabled !== false && row.enabled !== '0' && row.enabled !== 'false');

            if (typeof row.job_json === 'string' && row.job_json.trim()) {
              try {
                const parsedJob = parseJsonLoose(row.job_json);
                if (parsedJob && typeof parsedJob === 'object') {
                  const merged = {
                    ...parsedJob,
                    id: parsedJob.id || parsedJob.jobId || row.job_id || row.id,
                    name: parsedJob.name || row.name,
                    enabled: rowEnabled && parsedJob.enabled !== false
                  };
                  extractJobsFromValue(merged, targetJobs, targetSeen);
                  extractJobsFromValue(merged, allJobs, allSeenKeys);
                }
              } catch (e) {}
            } else if (isCronTable && (row.name || row.job_id || row.id) && (row.schedule || row.schedule_json || row.payload || row.payload_json)) {
              const merged = {
                id: row.id || row.job_id,
                name: row.name,
                enabled: rowEnabled,
                schedule: parseCronColumn(row.schedule ?? row.schedule_json, 'expr'),
                payload: parseCronColumn(row.payload ?? row.payload_json, 'text')
              };
              extractJobsFromValue(merged, targetJobs, targetSeen);
              extractJobsFromValue(merged, allJobs, allSeenKeys);
            }

            for (const [colName, val] of Object.entries(row)) {
              if (colName === 'job_json') continue;
              if (typeof val === 'string' && (val.includes('agentTurn') || val.includes('systemEvent') || val.includes('lens-'))) {
                extractJobsFromValue(val, targetJobs, targetSeen);
                extractJobsFromValue(val, allJobs, allSeenKeys);
              }
            }
          }
        }
      } finally {
        db.close();
      }
    } catch (e) {
      checkAccess(e);
    }
  }

  const hasLensJob = jobs.some(j => j?.name === 'lens-distillation' || j?.name === 'lens-interview');
  const authoritative = envAuthoritative || hasCronJobsTable || hasLensJob || (hasJsonStore && !hasSqliteStore);
  return { authoritative, jobs, allJobs };
}

export function normalizeOffset(offset) {
  if (typeof offset === 'number' && Number.isInteger(offset) && offset >= 0 && offset <= 23) {
    return offset;
  }
  return 0;
}

export function getDistillationCronExpr(offset = 0) {
  const hour = (3 + normalizeOffset(offset)) % 24;
  return `0 ${hour} * * *`;
}

function formatHourLabel(hour24) {
  const h = ((hour24 % 24) + 24) % 24;
  const suffix = h >= 12 ? 'PM' : 'AM';
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:00 ${suffix}`;
}

function getInterviewCronExpr(phase) {
  if (phase === 'stabilizing') return '30 11 * * *';
  if (phase === 'habitual') return '30 11 * * 3';
  return '30 11,17 * * *';
}

function detectDefaultRunner(openclawConfig = null) {
  const { baseDir, stateDir } = resolveOpenClawPaths(HOME_DIR);
  const claudeDir = resolveClaudeDir(HOME_DIR);
  const codexDir = resolveCodexDir(HOME_DIR);
  if (
    process.env.OPENCLAW_CRON_LIST ||
    process.env.OPENCLAW_HOME ||
    process.env.OPENCLAW_STATE_DIR ||
    process.env.OPENCLAW_CONFIG_PATH ||
    process.env.OPENCLAW_PROFILE
  ) {
    return 'openclaw';
  }
  if (process.env.ANTIGRAVITY_CLI_ALIAS || process.env.ANTIGRAVITY_AGENT) return 'antigravity';
  if (openclawConfig || (baseDir && statIfAccessible(baseDir)) || (stateDir && statIfAccessible(stateDir))) {
    return 'openclaw';
  }
  if (
    HOME_DIR &&
    (statIfAccessible(path.join(HOME_DIR, '.gemini/config')) || statIfAccessible(path.join(HOME_DIR, '.gemini/antigravity')))
  ) {
    return 'antigravity';
  }
  if (process.env.CLAUDECODE || process.env.CLAUDE_CODE_ENTRYPOINT) return 'claude';
  if (process.env.CODEX_SANDBOX || process.env.CODEX_THREAD_ID) return 'codex';
  if (claudeDir && statIfAccessible(claudeDir)) return 'claude';
  if (codexDir && statIfAccessible(codexDir)) return 'codex';
  return 'none';
}

function normalizeModel(model, priorVersion = '') {
  if (typeof model !== 'string' || !model.trim()) return 'default';
  const trimmed = model.trim();
  if (priorVersion && !priorVersion.startsWith('2.') && trimmed === 'google/gemini-3.1-pro-preview') {
    return 'default';
  }
  return trimmed;
}

function normalizeSources(sources) {
  if (!Array.isArray(sources)) return [...DEFAULT_SOURCES];
  const valid = [];
  for (const item of sources) {
    if (typeof item !== 'string') continue;
    const clean = item.trim().toLowerCase();
    if (DEFAULT_SOURCES.includes(clean) && !valid.includes(clean)) {
      valid.push(clean);
    }
  }
  return valid.sort();
}

function buildCanonicalScope(existing, defaultRunner, initialState) {
  const today = new Date().toISOString().split('T')[0];
  if (!existing || typeof existing !== 'object') {
    return {
      meta: {
        version: LENS_VERSION,
        installed: today,
        anonymize: false,
        push: false
      },
      interview: {
        phase: initialState.phase,
        questions: initialState.questions,
        runner: defaultRunner,
        model: 'default'
      },
      distillation: {
        runner: defaultRunner,
        model: 'default',
        offset: 0,
        sources: [...DEFAULT_SOURCES]
      }
    };
  }

  const priorVersion = String(existing.meta?.version || '');
  const installed = typeof existing.meta?.installed === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(existing.meta.installed.trim())
    ? existing.meta.installed.trim()
    : today;

  let phase = VALID_PHASES.includes(existing.interview?.phase)
    ? existing.interview.phase
    : initialState.phase;
  let questions = existing.interview?.questions;

  if (phase === 'habitual') {
    questions = true;
  } else if (typeof questions === 'number' && Number.isFinite(questions)) {
    const rounded = Math.trunc(questions);
    if (rounded <= 0) {
      if (phase === 'onboarding') {
        phase = 'stabilizing';
        questions = 22;
      } else {
        phase = 'habitual';
        questions = true;
      }
    } else {
      questions = rounded;
    }
  } else {
    questions = phase === 'onboarding' ? 15 : 22;
  }

  return {
    meta: {
      version: LENS_VERSION,
      installed,
      anonymize: Boolean(existing.meta?.anonymize),
      push: typeof existing.meta?.push === 'boolean' ? existing.meta.push : false
    },
    interview: {
      phase,
      questions,
      runner: VALID_RUNNERS.includes(existing.interview?.runner) ? existing.interview.runner : defaultRunner,
      model: normalizeModel(existing.interview?.model, priorVersion)
    },
    distillation: {
      runner: VALID_RUNNERS.includes(existing.distillation?.runner) ? existing.distillation.runner : defaultRunner,
      model: normalizeModel(existing.distillation?.model, priorVersion),
      offset: normalizeOffset(existing.distillation?.offset),
      sources: normalizeSources(existing.distillation?.sources)
    }
  };
}

function resolvePayloadModel(model) {
  return !model || model === 'default' ? undefined : model;
}

export function writeFileIfChanged(filePath, content) {
  if (fs.existsSync(filePath)) {
    try {
      if (fs.readFileSync(filePath, 'utf8') === content) return;
    } catch (e) {}
  }
  fs.writeFileSync(filePath, content, 'utf8');
}

export function ensureLensGitignore(lensDir = LENS_DIR) {
  if (!fs.existsSync(lensDir)) return;

  const gitignorePath = path.join(lensDir, '.gitignore');
  const existing = fs.existsSync(gitignorePath) ? fs.readFileSync(gitignorePath, 'utf8') : '';
  const customUnignores = existing
    .split(/\r?\n/)
    .map(l => l.trim())
    .filter(l => l.startsWith('!') && !CANONICAL_GITIGNORE_LINES.includes(l));

  const nextContent = [...CANONICAL_GITIGNORE_LINES, ...customUnignores].join('\n') + '\n';
  writeFileIfChanged(gitignorePath, nextContent);
}

let cachedGitIdentityArgs = undefined;

function getGitIdentityArgs() {
  if (cachedGitIdentityArgs !== undefined) return cachedGitIdentityArgs;
  const args = [];
  for (const [key, fallback] of [['user.name', 'LENS'], ['user.email', 'lens@localhost']]) {
    let configured = false;
    try {
      configured = Boolean(
        execFileSync('git', ['config', key], {
          cwd: LENS_DIR,
          encoding: 'utf8',
          stdio: ['ignore', 'pipe', 'ignore'],
          timeout: 3000
        }).trim()
      );
    } catch (e) {}
    if (!configured) args.push('-c', `${key}=${fallback}`);
  }
  cachedGitIdentityArgs = args;
  return cachedGitIdentityArgs;
}

export function runLensGit(args, options = {}) {
  const nonInteractiveArgs = ['-c', 'credential.interactive=never', '-c', 'core.askPass='];
  const needsIdentity = args[0] === 'commit' || args[0] === 'rebase' || args[0] === 'merge';
  const fullArgs = [
    ...nonInteractiveArgs,
    ...(needsIdentity ? getGitIdentityArgs() : []),
    ...args
  ];
  return execFileSync('git', fullArgs, {
    cwd: LENS_DIR,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'ignore'],
    timeout: 15000,
    ...options
  });
}

export function getLensAttachedBranch() {
  try {
    const ref = runLensGit(['symbolic-ref', '-q', '--short', 'HEAD'], { timeout: 3000 }).trim();
    return ref || null;
  } catch (e) {
    return null;
  }
}

export function getLensPrimaryRemote() {
  try {
    const remotes = runLensGit(['remote'], { timeout: 3000 })
      .split(/\r?\n/)
      .map(r => r.trim())
      .filter(Boolean);
    if (remotes.includes('origin')) return 'origin';
    return remotes[0] || null;
  } catch (e) {
    return null;
  }
}

export function getLensUpstreamSha() {
  try {
    return runLensGit(['rev-parse', '@{u}'], { timeout: 5000 }).trim() || null;
  } catch (e) {
    return null;
  }
}

export function hasLensHeadCommit() {
  try {
    return Boolean(runLensGit(['rev-parse', '--verify', 'HEAD'], { timeout: 3000 }).trim());
  } catch (e) {
    return false;
  }
}

export function ensureLensUpstreamAttached(savedScopeRaw = null) {
  if (getLensUpstreamSha()) return true;
  const localBranch = getLensAttachedBranch();
  if (!localBranch) return false;
  const remote = getLensPrimaryRemote();
  if (!remote) return false;

  try {
    runLensGit(['fetch', '--quiet', remote], { stdio: 'ignore', timeout: 15000 });
  } catch (fetchErr) {
    return false;
  }

  let remoteBranch = '';
  try {
    const symHead = runLensGit(['symbolic-ref', '-q', '--short', `refs/remotes/${remote}/HEAD`], { timeout: 3000 }).trim();
    if (symHead.startsWith(`${remote}/`)) {
      remoteBranch = symHead.slice(remote.length + 1);
    }
  } catch (e) {}

  if (!remoteBranch) {
    const candidates = [localBranch, 'main', 'master'];
    for (const cand of candidates) {
      try {
        const sha = runLensGit(['rev-parse', '--verify', `refs/remotes/${remote}/${cand}`], { timeout: 3000 }).trim();
        if (sha) {
          remoteBranch = cand;
          break;
        }
      } catch (e) {}
    }
  }

  if (!remoteBranch) return false;

  try {
    if (!hasLensHeadCommit()) {
      const templatesDir = path.join(__dirname, 'templates');
      const customizedNodes = new Map();
      for (const nodeName of ['AXIOM.yaml', 'ETHOS.yaml', 'MODUS.yaml']) {
        const nodePath = path.join(LENS_DIR, nodeName);
        const tplPath = path.join(templatesDir, nodeName);
        if (fs.existsSync(nodePath) && fs.existsSync(tplPath) && !hasGitConflictMarkers(nodePath)) {
          const curRaw = fs.readFileSync(nodePath, 'utf8');
          const tplRaw = fs.readFileSync(tplPath, 'utf8');
          if (curRaw !== tplRaw) {
            customizedNodes.set(nodePath, curRaw);
          }
        }
      }

      runLensGit(['checkout', '-f', '-B', remoteBranch, '--track', `${remote}/${remoteBranch}`], {
        stdio: 'ignore',
        timeout: 10000
      });

      for (const [nodePath, curRaw] of customizedNodes.entries()) {
        writeFileIfChanged(nodePath, curRaw);
      }
      if (savedScopeRaw) {
        writeFileIfChanged(path.join(LENS_DIR, 'SCOPE.json'), savedScopeRaw);
      }
      ensureLensGitignore();
      return Boolean(getLensUpstreamSha());
    }

    if (localBranch !== remoteBranch) {
      let hasTargetLocal = false;
      try {
        hasTargetLocal = Boolean(runLensGit(['rev-parse', '--verify', `refs/heads/${remoteBranch}`], { timeout: 3000 }).trim());
      } catch (e) {}
      if (!hasTargetLocal) {
        runLensGit(['branch', '-M', remoteBranch], { stdio: 'ignore', timeout: 5000 });
      }
    }

    runLensGit(['branch', `--set-upstream-to=${remote}/${remoteBranch}`], {
      stdio: 'ignore',
      timeout: 5000
    });
    return Boolean(getLensUpstreamSha());
  } catch (e) {
    return false;
  }
}

export function commitDirtyCanonicalFiles() {
  ensureLensGitignore();

  if (hasLensHeadCommit()) {
    try {
      runLensGit(['reset', '-q', 'HEAD'], { stdio: 'ignore', timeout: 5000 });
    } catch (resetErr) {}
  }

  const trackedLocal = runLensGit(['ls-files', '-i', '-c', '--exclude-from=.gitignore'], { timeout: 5000 })
    .split(/\r?\n/)
    .map(s => s.trim())
    .filter(Boolean);

  if (trackedLocal.length > 0) {
    runLensGit(['rm', '--cached', '--ignore-unmatch', '--', ...trackedLocal], {
      stdio: 'ignore',
      timeout: 5000
    });
  }

  const safeExistingFiles = CANONICAL_LENS_FILES.filter(f => {
    const fp = path.join(LENS_DIR, f);
    return fs.existsSync(fp) && !hasGitConflictMarkers(fp);
  });

  if (safeExistingFiles.length > 0) {
    runLensGit(['add', '--', ...safeExistingFiles], { stdio: 'ignore', timeout: 5000 });
  }

  const stagedStatus = runLensGit(['diff', '--cached', '--name-status'], {
    timeout: 5000
  }).trim();

  if (!stagedStatus) return false;

  const modifiedNodes = [];
  if (/AXIOM\.ya?ml/i.test(stagedStatus)) modifiedNodes.push('AXIOM');
  if (/ETHOS\.ya?ml/i.test(stagedStatus)) modifiedNodes.push('ETHOS');
  if (/MODUS\.ya?ml/i.test(stagedStatus)) modifiedNodes.push('MODUS');

  let commitMsg = 'Distill LENS identity.';
  if (modifiedNodes.length > 0) {
    commitMsg = `Distill ${modifiedNodes.join(', ')}.`;
  }

  runLensGit(['commit', '-m', commitMsg], { stdio: 'ignore', timeout: 5000 });
  return true;
}

export function rebaseOntoUpstream(upstreamSha) {
  try {
    runLensGit(['rebase', upstreamSha], { stdio: 'ignore', timeout: 15000 });
    return true;
  } catch (rebaseErr) {
    let conflictedFiles = [];
    try {
      conflictedFiles = runLensGit(['diff', '--name-only', '--diff-filter=U'], { timeout: 3000 })
        .split(/\r?\n/)
        .map(f => f.trim())
        .filter(Boolean);
    } catch (diffErr) {}

    try {
      runLensGit(['rebase', '--abort'], { stdio: 'ignore', timeout: 5000 });
    } catch (abortErr) {}

    let localSha = '';
    try {
      localSha = runLensGit(['rev-parse', '--short', 'HEAD'], { timeout: 3000 }).trim();
    } catch (headErr) {}

    const shortUpstream = typeof upstreamSha === 'string' && upstreamSha ? upstreamSha.slice(0, 7) : 'upstream';
    const refsDetail = localSha ? ` (local ${localSha} vs upstream ${shortUpstream})` : ` (upstream ${shortUpstream})`;
    const filesDetail = conflictedFiles.length > 0 ? ` in ${conflictedFiles.join(', ')}` : '';
    console.error(
      `LENS_GIT_CONFLICT: Aborted rebase${refsDetail} to preserve conflicting identity changes${filesDetail}. Resolve conflicts in ${LENS_DIR} before remote sync resumes.`
    );
    return false;
  }
}

export function syncLensRepoBeforeRead(scope) {
  if (!scope?.meta?.push) return;
  const gitDir = path.join(LENS_DIR, '.git');
  if (!fs.existsSync(gitDir)) return;
  if (!getLensAttachedBranch()) return;

  const scopePath = path.join(LENS_DIR, 'SCOPE.json');
  const savedScopeRaw = fs.existsSync(scopePath) ? fs.readFileSync(scopePath, 'utf8') : null;

  try {
    if (!getLensUpstreamSha()) {
      ensureLensUpstreamAttached(savedScopeRaw);
    }
    const remote = getLensPrimaryRemote();
    if (!getLensUpstreamSha()) return;

    if (remote) {
      runLensGit(['fetch', '--quiet', remote], { stdio: 'ignore', timeout: 15000 });
    } else {
      runLensGit(['fetch', '--quiet'], { stdio: 'ignore', timeout: 15000 });
    }

    const upstreamSha = getLensUpstreamSha();
    if (!upstreamSha) return;

    commitDirtyCanonicalFiles();

    const headSha = hasLensHeadCommit()
      ? runLensGit(['rev-parse', 'HEAD'], { timeout: 5000 }).trim()
      : '';
    if (!headSha || upstreamSha === headSha) {
      ensureLensGitignore();
      return;
    }

    rebaseOntoUpstream(upstreamSha);
  } catch (e) {
    checkAccess(e);
  } finally {
    if (savedScopeRaw) {
      try {
        writeFileIfChanged(scopePath, savedScopeRaw);
      } catch (restoreErr) {}
    }
    try {
      ensureLensGitignore();
    } catch (ignoreErr) {}
  }
}

function getTemplateBaselinePendingCount() {
  if (cachedTemplatePendingCount !== undefined) return cachedTemplatePendingCount;
  let total = 0;
  const templatesDir = path.join(__dirname, 'templates');
  for (const name of ['AXIOM.yaml', 'ETHOS.yaml', 'MODUS.yaml']) {
    try {
      const raw = fs.readFileSync(path.join(templatesDir, name), 'utf8');
      const matches = raw.match(/\[Pending Input\]/g);
      total += matches ? matches.length : 0;
    } catch (e) {}
  }
  cachedTemplatePendingCount = total || 57;
  return cachedTemplatePendingCount;
}

function inferInitialInterviewState(axiomPath, ethosPath, modusPath) {
  const paths = [axiomPath, ethosPath, modusPath];
  const existingPaths = paths.filter(p => fs.existsSync(p));
  if (existingPaths.length === 0) {
    return { phase: 'onboarding', questions: 15, hasCalibratedData: false };
  }

  const baselinePending = getTemplateBaselinePendingCount();
  let pendingCount = 0;
  let totalContentLines = 0;

  for (const p of existingPaths) {
    try {
      const raw = fs.readFileSync(p, 'utf8');
      const matches = raw.match(/\[Pending Input\]/g);
      pendingCount += matches ? matches.length : 0;
      const lines = raw
        .split(/\r?\n/)
        .map(l => l.trim())
        .filter(l => l && !l.startsWith('title:') && !l.startsWith('description:') && !l.endsWith(':'));
      totalContentLines += lines.length;
    } catch (e) {}
  }

  const calibratedLines = Math.max(0, totalContentLines - pendingCount - existingPaths.length);
  if (calibratedLines === 0 || pendingCount >= baselinePending) {
    return { phase: 'onboarding', questions: 15, hasCalibratedData: false };
  }
  if (pendingCount > 22) {
    return {
      phase: 'onboarding',
      questions: Math.max(1, Math.min(15, pendingCount - 22)),
      hasCalibratedData: true
    };
  }
  if (pendingCount > 5) {
    return {
      phase: 'stabilizing',
      questions: Math.max(1, Math.min(22, pendingCount)),
      hasCalibratedData: true
    };
  }
  return { phase: 'habitual', questions: true, hasCalibratedData: true };
}

function ensureSkillLink(linkPath, reboot = false) {
  try {
    let stat = null;
    try {
      stat = fs.lstatSync(linkPath);
    } catch (e) {}

    if (stat) {
      if (stat.isSymbolicLink()) {
        let resolvedTarget = null;
        try {
          resolvedTarget = fs.realpathSync(linkPath);
        } catch (e) {}
        if (resolvedTarget === SKILL_DIR) {
          return linkPath;
        }
        const rawTarget = path.resolve(path.dirname(linkPath), fs.readlinkSync(linkPath));
        const isBrokenOrLensTarget = !resolvedTarget || path.basename(rawTarget) === 'lens';
        if (reboot && !isBrokenOrLensTarget) {
          return null;
        }
        fs.unlinkSync(linkPath);
      } else {
        try {
          if (fs.realpathSync(linkPath) === SKILL_DIR) return linkPath;
        } catch (e) {}
        return null;
      }
    }

    fs.mkdirSync(path.dirname(linkPath), { recursive: true });
    fs.symlinkSync(SKILL_DIR, linkPath, process.platform === 'win32' ? 'junction' : 'dir');
    return linkPath;
  } catch (e) {
    return null;
  }
}

function syncSkillLinks(reboot = false, openclawConfig = null) {
  const linked = [];
  if (!HOME_DIR) return linked;

  const geminiDir = path.join(HOME_DIR, '.gemini');
  if (statIfAccessible(geminiDir)) {
    const agyConfigDir = path.join(geminiDir, 'config');
    const agyDir = path.join(geminiDir, 'antigravity');
    const agyCliDir = path.join(geminiDir, 'antigravity-cli');
    if (statIfAccessible(agyConfigDir) || statIfAccessible(agyDir) || statIfAccessible(agyCliDir)) {
      const skillsJsonPath = path.join(agyConfigDir, 'skills.json');
      let coveredBySkillsJson = false;
      if (statIfAccessible(skillsJsonPath)) {
        try {
          const raw = fs.readFileSync(skillsJsonPath, 'utf8');
          const escapedSkillDir = SKILL_DIR.replace(/\\/g, '\\\\');
          if (raw.includes(SKILL_DIR) || raw.includes(escapedSkillDir)) {
            coveredBySkillsJson = true;
            linked.push(skillsJsonPath);
          }
        } catch (e) {}
      }
      if (!coveredBySkillsJson) {
        const agyLink = ensureSkillLink(path.join(agyConfigDir, 'skills', 'lens'), reboot);
        if (agyLink) linked.push(agyLink);
      }
    }
  }

  const claudeDir = resolveClaudeDir(HOME_DIR);
  if (claudeDir && statIfAccessible(claudeDir)) {
    const claudeLink = ensureSkillLink(path.join(claudeDir, 'skills', 'lens'), reboot);
    if (claudeLink) linked.push(claudeLink);
  }

  const codexDir = resolveCodexDir(HOME_DIR);
  if (codexDir && statIfAccessible(codexDir)) {
    const codexLink = ensureSkillLink(path.join(codexDir, 'skills', 'lens'), reboot);
    if (codexLink) linked.push(codexLink);
  }

  const { baseDir, stateDir } = resolveOpenClawPaths(HOME_DIR);
  const hasOpenClaw = Boolean(
    openclawConfig ||
    (baseDir && statIfAccessible(baseDir)) ||
    (stateDir && statIfAccessible(stateDir))
  );
  if (hasOpenClaw) {
    const workspaces = new Set();
    if (process.env.OPENCLAW_WORKSPACE_DIR && process.env.OPENCLAW_WORKSPACE_DIR.trim()) {
      workspaces.add(expandHomePath(process.env.OPENCLAW_WORKSPACE_DIR, HOME_DIR));
    }
    const rawWs = openclawConfig?.agents?.defaults?.workspace;
    if (typeof rawWs === 'string' && rawWs.trim()) {
      workspaces.add(expandHomePath(rawWs, HOME_DIR));
    }
    if (Array.isArray(openclawConfig?.agents?.list)) {
      for (const agent of openclawConfig.agents.list) {
        if (typeof agent?.workspace === 'string' && agent.workspace.trim()) {
          workspaces.add(expandHomePath(agent.workspace, HOME_DIR));
        }
      }
    }
    if (workspaces.size === 0 && baseDir) {
      const defaultWs = path.join(baseDir, 'workspace');
      if (statIfAccessible(defaultWs)) workspaces.add(defaultWs);
    }

    let linkedWorkspace = false;
    for (const ws of workspaces) {
      if (ws && statIfAccessible(ws)) {
        const wsLink = ensureSkillLink(path.join(ws, 'skills', 'lens'), reboot);
        if (wsLink) {
          linked.push(wsLink);
          linkedWorkspace = true;
        }
      }
    }

    const managedRoot = stateDir && statIfAccessible(stateDir) ? stateDir : baseDir;
    if (!linkedWorkspace && managedRoot && statIfAccessible(managedRoot)) {
      const globalLink = ensureSkillLink(path.join(managedRoot, 'skills', 'lens'), reboot);
      if (globalLink) linked.push(globalLink);
    }
  }

  return linked;
}

function buildPrompts() {
  const distScript = formatShellPath(path.join(__dirname, 'distillation.js'));
  const intScript = formatShellPath(path.join(__dirname, 'interview.js'));
  const distillationPrompt = `Run \`node ${distScript}\`. If the output is 'TRACE_EMPTY', reply with ONLY: NO_REPLY and stop. If the output includes 'DISTILLATION_READY', read \`${path.join(SKILL_DIR, 'prompts/distillation.md')}\` and follow it strictly.`;
  const interviewPrompt = `Run \`node ${intScript}\`. If the output includes 'INTERVIEW_READY', read \`${path.join(SKILL_DIR, 'prompts/interview.md')}\` and follow it strictly. Generate a single question for the human and stop.`;
  return { distillationPrompt, interviewPrompt };
}

function buildAntigravitySidecarDefinitions(timezone, distillationExpr, interviewExpr, distillationPrompt, interviewPrompt, scope) {
  const lensWorkspaceUri = pathToFileURL(LENS_DIR).href;
  const distillationScript = formatShellPath(path.join(__dirname, 'distillation.js'));
  const interviewScript = formatShellPath(path.join(__dirname, 'interview.js'));
  const bootstrapScript = formatShellPath(path.join(__dirname, 'bootstrap.js'));
  const distModel = resolvePayloadModel(scope.distillation?.model);
  const intModel = resolvePayloadModel(scope.interview?.model);
  const distHour = (3 + normalizeOffset(scope.distillation?.offset)) % 24;
  const distTimeLabel = formatHourLabel(distHour);

  return [
    {
      id: 'lens-distillation',
      enabled: scope.distillation?.runner === 'antigravity',
      config: {
        builtin: 'schedule',
        args: [
          `CRON_TZ=${timezone} ${distillationExpr}`,
          'agentapi',
          'new-conversation',
          ...(distModel ? [`--model=${distModel}`] : []),
          '--',
          distillationPrompt
        ],
        restart_policy: 'always',
        display_name: 'LENS Nightly Distillation',
        description: `Every night at ${distTimeLabel} (${timezone}), harvests recent user messages across your AI tools into ~/.lens/TRACE.txt and distills enduring insights into ~/.lens/AXIOM.yaml, ETHOS.yaml, and MODUS.yaml.`,
        agent_permissions: {
          workspace_uris: [lensWorkspaceUri],
          access_grants: [
            `command(node ${distillationScript})`,
            `command(node ${distillationScript} --commit)`,
            `command(node ${bootstrapScript})`,
            `read_file(${LENS_DIR})`,
            `write_file(${LENS_DIR})`,
            `read_file(${SKILL_DIR})`
          ]
        }
      }
    },
    {
      id: 'lens-interview',
      enabled: scope.interview?.runner === 'antigravity',
      config: {
        builtin: 'schedule',
        args: [
          `CRON_TZ=${timezone} ${interviewExpr}`,
          'agentapi',
          'new-conversation',
          ...(intModel ? [`--model=${intModel}`] : []),
          '--',
          interviewPrompt
        ],
        restart_policy: 'always',
        display_name: 'LENS Calibration Interview',
        description: `Runs on schedule (${interviewExpr} ${timezone}) to ask a single scenario or trade-off calibration question that sharpens your ~/.lens/ Trinity Nodes.`,
        agent_permissions: {
          workspace_uris: [lensWorkspaceUri],
          access_grants: [
            `command(node ${interviewScript})`,
            `command(node ${distillationScript})`,
            `command(node ${distillationScript} --commit)`,
            `command(node ${bootstrapScript})`,
            `read_file(${LENS_DIR})`,
            `write_file(${LENS_DIR})`,
            `read_file(${SKILL_DIR})`
          ]
        }
      }
    }
  ];
}

function sidecarMatchesExpected(existingObj, expectedConfig) {
  if (!existingObj || typeof existingObj !== 'object') return false;
  return (
    existingObj.builtin === expectedConfig.builtin &&
    existingObj.restart_policy === expectedConfig.restart_policy &&
    existingObj.display_name === expectedConfig.display_name &&
    existingObj.description === expectedConfig.description &&
    JSON.stringify(existingObj.args) === JSON.stringify(expectedConfig.args) &&
    JSON.stringify(existingObj.agent_permissions) === JSON.stringify(expectedConfig.agent_permissions)
  );
}

function syncAntigravitySidecars(timezone, distillationExpr, interviewExpr, distillationPrompt, interviewPrompt, scope) {
  const synced = [];
  if (!HOME_DIR) return synced;

  const geminiDir = path.join(HOME_DIR, '.gemini');
  const agyConfigDir = path.join(geminiDir, 'config');
  const agyDir = path.join(geminiDir, 'antigravity');
  if (!statIfAccessible(agyConfigDir) && !statIfAccessible(agyDir)) return synced;

  const sidecarsRoot = path.join(agyConfigDir, 'sidecars');
  const definitions = buildAntigravitySidecarDefinitions(
    timezone,
    distillationExpr,
    interviewExpr,
    distillationPrompt,
    interviewPrompt,
    scope
  );

  for (const def of definitions) {
    try {
      const dir = path.join(sidecarsRoot, def.id);
      const filePath = path.join(dir, 'sidecar.json');
      if (def.enabled) {
        fs.mkdirSync(dir, { recursive: true });
        let mergedConfig = def.config;
        if (fs.existsSync(filePath)) {
          try {
            const parsedExisting = JSON.parse(fs.readFileSync(filePath, 'utf8'));
            if (parsedExisting && typeof parsedExisting === 'object') {
              mergedConfig = { ...parsedExisting, ...def.config };
            }
          } catch (e) {}
        }
        writeFileIfChanged(filePath, JSON.stringify(mergedConfig, null, 2) + '\n');
        synced.push(filePath);
      } else if (fs.existsSync(filePath)) {
        fs.unlinkSync(filePath);
        try {
          fs.rmdirSync(dir);
        } catch (rmErr) {}
      }
    } catch (e) {}
  }

  return synced;
}

export function bootstrap(reboot = false) {
  try {
    let lstat = null;
    try {
      lstat = fs.lstatSync(LENS_DIR);
    } catch (lstatErr) {
      checkAccess(lstatErr);
    }
    if (lstat && lstat.isSymbolicLink() && !statIfAccessible(LENS_DIR)) {
      console.error(`LENS_BROKEN_SYMLINK: ${LENS_DIR} is a dangling symbolic link. Mount or fix its target directory.`);
      process.exit(1);
    }
    if (!lstat) {
      fs.mkdirSync(LENS_DIR, { recursive: true });
    }
  } catch (e) {
    checkAccess(e);
    throw e;
  }

  const axiomPath = path.join(LENS_DIR, 'AXIOM.yaml');
  const ethosPath = path.join(LENS_DIR, 'ETHOS.yaml');
  const modusPath = path.join(LENS_DIR, 'MODUS.yaml');
  const readmePath = path.join(LENS_DIR, 'README.md');
  const scopePath = path.join(LENS_DIR, 'SCOPE.json');
  const tracePath = path.join(LENS_DIR, 'TRACE.txt');

  const openclawConfig = readOpenClawConfig();
  const timezone = openclawConfig?.agents?.defaults?.userTimezone || Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
  const defaultRunner = detectDefaultRunner(openclawConfig);
  const initialState = inferInitialInterviewState(axiomPath, ethosPath, modusPath);
  const hadExistingScope = Boolean(statIfAccessible(scopePath));

  let scope = buildCanonicalScope(null, defaultRunner, initialState);

  if (hadExistingScope) {
    let rawScope = '';
    try {
      rawScope = fs.readFileSync(scopePath, 'utf8');
      const existing = parseJsonLoose(rawScope);
      if (existing && typeof existing === 'object' && !Array.isArray(existing)) {
        scope = buildCanonicalScope(existing, defaultRunner, initialState);
      } else {
        throw new Error('Invalid SCOPE.json root type');
      }
    } catch (e) {
      checkAccess(e);
      if (/["']?anonymize["']?\s*:\s*true\b/i.test(rawScope)) {
        scope.meta.anonymize = true;
      }
      console.error('LENS_SCOPE_RECOVERED: Backed up malformed SCOPE.json to scope.json.corrupt.bak and regenerated canonical config.');
      try {
        fs.copyFileSync(scopePath, path.join(LENS_DIR, 'scope.json.corrupt.bak'));
      } catch (copyErr) {}
    }
  }

  const distillationExpr = getDistillationCronExpr(scope.distillation.offset);
  const interviewExpr = getInterviewCronExpr(scope.interview.phase);
  const { distillationPrompt, interviewPrompt } = buildPrompts();

  const jobs = [];
  const removeJobs = [];

  if (scope.distillation.runner === 'openclaw') {
    const distModel = resolvePayloadModel(scope.distillation.model);
    jobs.push({
      name: 'lens-distillation',
      schedule: { kind: 'cron', expr: distillationExpr, tz: timezone },
      sessionTarget: 'isolated',
      payload: {
        kind: 'agentTurn',
        message: distillationPrompt,
        ...(distModel ? { model: distModel } : {})
      },
      delivery: {
        mode: 'none'
      }
    });
  } else {
    removeJobs.push('lens-distillation');
  }

  if (scope.interview.runner === 'openclaw') {
    jobs.push({
      name: 'lens-interview',
      schedule: { kind: 'cron', expr: interviewExpr, tz: timezone },
      sessionTarget: 'main',
      wakeMode: 'now',
      payload: {
        kind: 'systemEvent',
        text: interviewPrompt
      }
    });
  } else {
    removeJobs.push('lens-interview');
  }

  try {
    writeFileIfChanged(scopePath, JSON.stringify(scope, null, 2) + '\n');
    if (!fs.existsSync(tracePath)) fs.writeFileSync(tracePath, '', 'utf8');
    ensureLensGitignore();

    const templatesDir = path.join(__dirname, 'templates');
    const lensNodes = [
      { name: 'AXIOM.yaml', path: axiomPath },
      { name: 'ETHOS.yaml', path: ethosPath },
      { name: 'MODUS.yaml', path: modusPath }
    ];

    lensNodes.forEach(lensNode => {
      if (!fs.existsSync(lensNode.path)) {
        fs.copyFileSync(path.join(templatesDir, lensNode.name), lensNode.path);
      }
    });
    writeFileIfChanged(readmePath, fs.readFileSync(path.join(templatesDir, 'README.md'), 'utf8'));
  } catch (e) {
    checkAccess(e);
    throw e;
  }

  const linkedSkills = syncSkillLinks(reboot, openclawConfig);
  const antigravitySidecars = syncAntigravitySidecars(
    timezone,
    distillationExpr,
    interviewExpr,
    distillationPrompt,
    interviewPrompt,
    scope
  );
  const isInitialOnboarding = !reboot && !hadExistingScope && !initialState.hasCalibratedData && scope.interview.runner !== 'none' && scope.interview.phase === 'onboarding' && scope.interview.questions === 15;

  const result = {
    jobs,
    removeJobs,
    timezone,
    lensDir: LENS_DIR,
    skillDir: SKILL_DIR,
    linkedSkills,
    antigravitySidecars,
    triggerImmediate: isInitialOnboarding ? 'lens-interview' : null
  };

  if (reboot || isMain) {
    console.log('BOOTSTRAP_LENS: RESULT_START');
    console.log(JSON.stringify(result, null, 2));
    console.log('BOOTSTRAP_LENS: RESULT_END');
  }

  return scope;
}

export function preflight(job) {
  const scopePath = path.join(LENS_DIR, 'SCOPE.json');
  let scope = null;
  let needsReboot = !statIfAccessible(scopePath);

  if (!needsReboot) {
    try {
      const rawScope = fs.readFileSync(scopePath, 'utf8');
      scope = JSON.parse(rawScope);
      const openclawConfig = readOpenClawConfig();
      const defaultRunner = detectDefaultRunner(openclawConfig);
      const initialState = VALID_PHASES.includes(scope?.interview?.phase)
        ? { phase: 'onboarding', questions: 15, hasCalibratedData: false }
        : inferInitialInterviewState(
          path.join(LENS_DIR, 'AXIOM.yaml'),
          path.join(LENS_DIR, 'ETHOS.yaml'),
          path.join(LENS_DIR, 'MODUS.yaml')
        );
      const canonicalScope = buildCanonicalScope(scope, defaultRunner, initialState);
      const expectedScopeRaw = JSON.stringify(canonicalScope, null, 2) + '\n';
      const timezone = openclawConfig?.agents?.defaults?.userTimezone || Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
      const expectedDistillationExpr = getDistillationCronExpr(scope.distillation?.offset);
      const expectedInterviewExpr = getInterviewCronExpr(scope.interview?.phase);

      if (rawScope !== expectedScopeRaw) {
        needsReboot = true;
      } else {
        const cronState = readOpenClawCronJobs(HOME_DIR, openclawConfig);
        if (cronState.authoritative) {
          const crons = cronState.jobs;
          const distillationCron = crons.find(j => j.name === 'lens-distillation' && j.enabled !== false);
          const interviewCron = crons.find(j => j.name === 'lens-interview' && j.enabled !== false);

          if (scope.distillation.runner === 'openclaw') {
            const distillationText = distillationCron?.payload?.message || distillationCron?.payload?.text || '';
            const expectedDistModel = resolvePayloadModel(scope.distillation.model) || '';
            const actualDistExpr = distillationCron?.schedule?.expr || distillationCron?.schedule?.cron || '';
            if (
              !distillationCron ||
              !distillationText.includes(path.join(__dirname, 'distillation.js')) ||
              actualDistExpr !== expectedDistillationExpr ||
              expectedDistModel !== (distillationCron.payload?.model || '')
            ) {
              needsReboot = true;
            }
          } else if (distillationCron) {
            needsReboot = true;
          }

          if (scope.interview.runner === 'openclaw') {
            const interviewText = interviewCron?.payload?.message || interviewCron?.payload?.text || '';
            const actualIntExpr = interviewCron?.schedule?.expr || interviewCron?.schedule?.cron || '';
            if (
              !interviewCron ||
              !interviewText.includes(path.join(__dirname, 'interview.js')) ||
              actualIntExpr !== expectedInterviewExpr
            ) {
              needsReboot = true;
            }
          } else if (interviewCron) {
            needsReboot = true;
          }
        }

        if (!needsReboot && HOME_DIR) {
          const agyConfigDir = path.join(HOME_DIR, '.gemini', 'config');
          const agyDir = path.join(HOME_DIR, '.gemini', 'antigravity');
          if (statIfAccessible(agyConfigDir) || statIfAccessible(agyDir)) {
            const { distillationPrompt, interviewPrompt } = buildPrompts();
            const expectedDefs = buildAntigravitySidecarDefinitions(
              timezone,
              expectedDistillationExpr,
              expectedInterviewExpr,
              distillationPrompt,
              interviewPrompt,
              scope
            );
            for (const def of expectedDefs) {
              const sidecarPath = path.join(agyConfigDir, 'sidecars', def.id, 'sidecar.json');
              const exists = Boolean(statIfAccessible(sidecarPath));
              if (def.enabled !== exists) {
                needsReboot = true;
                break;
              }
              if (def.enabled && exists) {
                try {
                  const parsedSidecar = JSON.parse(fs.readFileSync(sidecarPath, 'utf8'));
                  if (!sidecarMatchesExpected(parsedSidecar, def.config)) {
                    needsReboot = true;
                    break;
                  }
                } catch (sidecarErr) {
                  needsReboot = true;
                  break;
                }
              }
            }
          }
        }
      }

      if (job === 'interview') {
        if (typeof scope.interview?.questions === 'number' && scope.interview.questions <= 0) {
          needsReboot = true;
        }
      }
    } catch (e) {
      checkAccess(e);
      needsReboot = true;
    }
  }

  if (needsReboot) {
    scope = bootstrap(true);
  }

  if (job === 'distillation' || job === 'interview') {
    syncLensRepoBeforeRead(scope);
  }

  return { scope, rebooted: needsReboot };
}

if (isMain) bootstrap();
