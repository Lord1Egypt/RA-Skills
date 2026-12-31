/**
 * High-level audit actions shared by the DSH tools and the CLI.
 *
 * `auditSite` is pure orchestration (scan + score); `persistAudit` and
 * `planFromReport` add the workspace-local storage and diff step.
 */
import { buildFixPlan, comparableSites, diffReports } from './report.js';
import { scanSite } from './scan.js';
import { scoreScan } from './score.js';
import {
  readAuditFile, readLatest, resolveStoreDir, resolveWorkspaceFile, writeAudit, writeFixPlan,
} from './store.js';

/**
 * Scan and score one site.
 * @param {string} url
 * @param {object} options scanSite options (plus `now` used for scoring).
 */
export async function auditSite(url, options = {}) {
  const scan = await scanSite(url, options);
  const report = scoreScan(scan, { now: options.now ?? scan.scannedAt });
  return { scan, report };
}

/**
 * Persist one audit, diffing it against the previous scan of the same site.
 * @param {string} cwd
 * @param {{scan: object, report: object, reportDir?: string}} input
 */
export async function persistAudit(cwd, { scan, report, reportDir = '.dsh-geo' }) {
  const storeDir = resolveStoreDir(cwd, reportDir);
  let previous = null;
  try {
    previous = await readLatest(storeDir);
  } catch {
    previous = null;
  }
  const comparable = Boolean(previous && comparableSites(previous.url, scan.startUrl));
  const diff = comparable ? diffReports(previous.score, report) : null;
  const paths = await writeAudit(storeDir, { scan, report, diff, previous: comparable ? previous : null });
  return { storeDir, paths, diff, previous: comparable ? previous : null };
}

/**
 * Build and write a fix plan from the latest audit (or a named report).
 * @param {string} cwd
 * @param {{reportPath?: string, reportDir?: string}} input
 */
export async function planFromReport(cwd, { reportPath, reportDir = '.dsh-geo' } = {}) {
  const storeDir = resolveStoreDir(cwd, reportDir);
  let payload;
  if (reportPath) {
    payload = await readAuditFile(resolveWorkspaceFile(cwd, reportPath));
  } else {
    payload = await readLatest(storeDir);
    if (!payload) throw new Error('No saved audit found. Run geo_scan first, or pass report_path.');
  }
  if (!payload.score) throw new Error('The selected report has no score payload');
  const plan = buildFixPlan(payload.score, { scan: payload.scan, diff: payload.diff ?? null });
  const paths = await writeFixPlan(storeDir, plan);
  return { storeDir, payload, plan, paths };
}