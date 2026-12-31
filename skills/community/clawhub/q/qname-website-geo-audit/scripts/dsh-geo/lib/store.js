/**
 * Workspace-local audit storage.
 *
 * The plugin never writes outside `<cwd>/.dsh-geo/` (and subdirectories of it).
 * Layout:
 *
 *   .dsh-geo/latest.json            full { scan, score, diff } for the last run
 *   .dsh-geo/history/<scannedAt>.json  one payload per run (bounded to 50)
 *   .dsh-geo/report.md              human-readable summary
 *   .dsh-geo/fix-plan.md/.json      latest generated fix plan
 */
import fs from 'node:fs/promises';
import path from 'node:path';

import { REPORT_FORMAT_VERSION, renderAuditMarkdown } from './report.js';

export const STORE_DIRNAME = '.dsh-geo';
export const FORMAT_VERSION = REPORT_FORMAT_VERSION;
export const HISTORY_LIMIT = 50;

/**
 * Resolve the configured report directory, refusing anything outside `.dsh-geo/`.
 * @param {string} cwd Session workspace root.
 * @param {string} [configured]
 */
export function resolveStoreDir(cwd, configured = STORE_DIRNAME) {
  const root = path.resolve(cwd);
  const allowed = path.join(root, STORE_DIRNAME);
  const candidate = path.resolve(root, configured || STORE_DIRNAME);
  if (candidate !== allowed && !candidate.startsWith(`${allowed}${path.sep}`)) {
    throw new Error(`reportDir must stay inside ${STORE_DIRNAME}/ (got: ${configured})`);
  }
  return candidate;
}

/** Resolve a user-supplied report path, confined to the workspace. */
export function resolveWorkspaceFile(cwd, filePath) {
  const root = path.resolve(cwd);
  const resolved = path.resolve(root, filePath);
  if (resolved !== root && !resolved.startsWith(`${root}${path.sep}`)) {
    throw new Error(`report path must stay inside the workspace (got: ${filePath})`);
  }
  return resolved;
}

async function ensureDir(dir) {
  await fs.mkdir(dir, { recursive: true });
}

async function writeFileAtomic(file, content) {
  const temp = `${file}.tmp`;
  await fs.writeFile(temp, content, 'utf8');
  await fs.rename(temp, file);
}

async function writeJsonAtomic(file, value) {
  await writeFileAtomic(file, `${JSON.stringify(value, null, 2)}\n`);
}

function historyName(scannedAt) {
  const base = String(scannedAt ?? new Date(0).toISOString()).replace(/[:.]/g, '-');
  return `${base}.json`;
}

async function readJson(file) {
  try {
    return JSON.parse(await fs.readFile(file, 'utf8'));
  } catch (error) {
    if (error?.code === 'ENOENT') return null;
    throw new Error(`Cannot read ${file}: ${error.message}`);
  }
}

/**
 * Read the last audit payload.
 * @param {string} storeDir
 */
export async function readLatest(storeDir) {
  return readJson(path.join(storeDir, 'latest.json'));
}

/**
 * Persist one audit, its Markdown summary, and (bounded) history entry.
 * @param {string} storeDir
 * @param {{scan: object, report: object, diff?: object|null, previous?: object|null}} audit
 */
export async function writeAudit(storeDir, { scan, report, diff = null, previous = null }) {
  await ensureDir(storeDir);
  const historyDir = path.join(storeDir, 'history');
  await ensureDir(historyDir);

  const payload = {
    formatVersion: FORMAT_VERSION,
    savedAt: scan.scannedAt,
    url: scan.startUrl,
    origin: scan.origin,
    scan,
    score: report,
    diff,
    previous: previous
      ? {
        scannedAt: previous.savedAt ?? previous.scan?.scannedAt ?? null,
        total: previous.score?.total ?? null,
        grade: previous.score?.grade ?? null,
      }
      : null,
  };

  const latestPath = path.join(storeDir, 'latest.json');
  const historyPath = path.join(historyDir, historyName(scan.scannedAt));
  const reportPath = path.join(storeDir, 'report.md');

  await writeJsonAtomic(latestPath, payload);
  await writeJsonAtomic(historyPath, payload);
  await writeFileAtomic(reportPath, renderAuditMarkdown(report, { scan, diff }));
  await pruneHistory(historyDir);

  return { latestPath, historyPath, reportPath };
}

async function pruneHistory(historyDir) {
  const names = (await fs.readdir(historyDir))
    .filter((name) => name.endsWith('.json'))
    .sort()
    .reverse();
  const stale = names.slice(HISTORY_LIMIT);
  await Promise.all(stale.map((name) => fs.rm(path.join(historyDir, name), { force: true })));
}

/**
 * List saved audits, newest first.
 * @param {string} storeDir
 * @param {number} [limit]
 */
export async function listAudits(storeDir, limit = 20) {
  const historyDir = path.join(storeDir, 'history');
  let names;
  try {
    names = (await fs.readdir(historyDir)).filter((name) => name.endsWith('.json')).sort().reverse();
  } catch (error) {
    if (error?.code === 'ENOENT') return [];
    throw error;
  }
  const entries = [];
  for (const name of names.slice(0, limit)) {
    const payload = await readJson(path.join(historyDir, name));
    if (!payload?.score) continue;
    entries.push({
      file: name,
      path: path.join(historyDir, name),
      savedAt: payload.savedAt ?? null,
      url: payload.url ?? null,
      total: payload.score.total,
      grade: payload.score.grade,
    });
  }
  return entries;
}

/**
 * Score trend across saved audits, oldest first.
 *
 * History files already hold every score, so a separate trend file would be a
 * second copy of the same state that can drift or go stale.
 *
 * @param {string} storeDir
 * @param {number} [limit] - Most recent entries to include.
 * @returns {Promise<Array<{scannedAt: string|null, total: number, grade: string, url: string|null}>>}
 */
export async function readTrend(storeDir, limit = 24) {
  const entries = await listAudits(storeDir, limit);
  return entries
    .slice()
    .reverse()
    .map((entry) => ({
      scannedAt: entry.savedAt,
      total: entry.total,
      grade: entry.grade,
      url: entry.url,
    }));
}

/**
 * Read one audit payload file.
 * @param {string} file
 */
export async function readAuditFile(file) {
  const payload = await readJson(file);
  if (!payload) throw new Error(`Audit file not found: ${file}`);
  if (!payload.score) throw new Error(`Not an audit payload: ${file}`);
  return payload;
}

/**
 * Write the generated fix plan.
 * @param {string} storeDir
 * @param {{markdown: string, json: object}} plan
 */
export async function writeFixPlan(storeDir, plan) {
  await ensureDir(storeDir);
  const planPath = path.join(storeDir, 'fix-plan.md');
  const jsonPath = path.join(storeDir, 'fix-plan.json');
  await writeFileAtomic(planPath, plan.markdown);
  await writeJsonAtomic(jsonPath, plan.json);
  return { planPath, jsonPath };
}

/**
 * Read the last fix plan, when one exists.
 * @param {string} storeDir
 */
export async function readFixPlan(storeDir) {
  try {
    const markdown = await fs.readFile(path.join(storeDir, 'fix-plan.md'), 'utf8');
    const json = await readJson(path.join(storeDir, 'fix-plan.json'));
    return { markdown, json };
  } catch (error) {
    if (error?.code === 'ENOENT') return null;
    throw error;
  }
}