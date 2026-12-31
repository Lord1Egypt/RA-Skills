/**
 * Continuous-integration entry point.
 *
 * One call does what a CI job needs: audit a site, compare it with a baseline
 * file kept in the repository, decide whether the run should fail, and emit a
 * bounded summary plus the machine-readable reports.
 *
 * The baseline is an ordinary audit payload (`latest.json` from any earlier
 * run). Keeping it in the repository is what turns a snapshot into a regression
 * gate: the comparison is against a reviewed commit, not against whatever the
 * last CI run happened to write.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

import { auditSite } from './audit.js';
import {
  buildFixPlan, compareEngines, comparableSites, describeEngineMismatch, diffReports, renderAuditMarkdown,
} from './report.js';
import { resolveWorkspaceFile } from './store.js';

export const CI_DEFAULTS = {
  failUnder: null,
  failOnRegression: false,
  maxRegression: 0,
};

async function readJsonFile(file) {
  try {
    return JSON.parse(await fs.readFile(file, 'utf8'));
  } catch (error) {
    if (error?.code === 'ENOENT') return null;
    throw new Error(`Cannot read ${file}: ${error.message}`);
  }
}

async function writeText(file, text) {
  await fs.mkdir(path.dirname(path.resolve(file)), { recursive: true });
  await fs.writeFile(file, text, 'utf8');
}

function signed(value) {
  return value > 0 ? `+${value}` : String(value);
}

/**
 * Render the CI summary. GitHub Actions appends this to the step summary.
 * @param {object} result - value returned by {@link runCi}.
 */
export function renderCiSummary(result) {
  const lines = [];
  lines.push(`## dsh-geo audit — ${result.url}`);
  lines.push('');
  lines.push(`**${result.total} / 100** (${result.grade}) · ${result.pages} pages · ${result.counts.pass} pass / ${result.counts.warn} partial / ${result.counts.fail} fail`);
  if (result.rubricVersion) {
    lines.push(`rubric \`${result.rubricVersion}\`${result.sortVersion ? ` · ordering \`${result.sortVersion}\`` : ''} — printed so a run on a different ruler is not mistaken for a site change`);
  }
  lines.push('');
  lines.push('| Dimension | Score | Weight |');
  lines.push('|---|---|---|');
  for (const dimension of result.dimensions) {
    lines.push(`| ${dimension.title} | ${dimension.score} | ${dimension.weight} |`);
  }
  lines.push('');

  if (result.platforms.length > 0) {
    lines.push('| Platform profile | Score (not in Core) |');
    lines.push('|---|---|');
    for (const platform of result.platforms) {
      lines.push(`| ${platform.title} | ${platform.total} |`);
    }
    lines.push('');
    for (const platform of result.platforms) {
      if (platform.limitation) lines.push(`> ${platform.title}: ${platform.limitation}`);
    }
    if (result.platforms.some((platform) => platform.limitation)) lines.push('');
  }

  if (result.diff) {
    lines.push(`### Compared with baseline (${result.diff.previous.scannedAt})`);
    lines.push('');
    const engineNotes = describeEngineMismatch(result.diff);
    for (const note of engineNotes) lines.push(`> ${note}`);
    if (engineNotes.length > 0) lines.push('');
    lines.push(`${result.diff.total.before} → ${result.diff.total.after} (${signed(result.diff.total.delta)})`);
    lines.push('');
    lines.push(`- Fixed: ${result.diff.counts.fixed}${result.diff.fixed.length > 0 ? ` (${result.diff.fixed.map((entry) => entry.ruleId).join(', ')})` : ''}`);
    lines.push(`- Regressed: ${result.diff.counts.regressed}${result.diff.regressed.length > 0 ? ` (${result.diff.regressed.map((entry) => entry.ruleId).join(', ')})` : ''}`);
    lines.push(`- Still failing: ${result.diff.counts.stillFailing}`);
    lines.push('');
  } else if (result.baselineStatus === 'missing') {
    lines.push('> No baseline file supplied. This run is a snapshot; commit the report as a baseline to enable regression checks.');
    lines.push('');
  } else if (result.baselineStatus === 'different-site') {
    lines.push('> The baseline describes a different site, so no comparison was made.');
    lines.push('');
  } else if (result.baselineStatus === 'different-rubric') {
    lines.push('> The baseline was produced by a different rubric or scoring version, so the score difference would mix the site with the tool. Re-scan and commit a new baseline before enabling `--fail-on-regression`.');
    lines.push('');
  }

  if (result.actions.length > 0) {
    lines.push('### Top fixes');
    lines.push('');
    lines.push('Ordered by score gain first; equal gains go to the cheaper fix. Effort and root cause reorder the list, never the score.');
    lines.push('');
    result.actions.forEach((action, index) => {
      const cost = action.effortLabel ? `, ${action.effortLabel}` : '';
      lines.push(`${index + 1}. **${action.dimensionTitle} · ${action.title}** (+${action.impact} pts${cost}) — ${action.evidence}`);
      lines.push(`   ${action.fix}`);
    });
    lines.push('');
  }

  lines.push('---');
  lines.push('');
  lines.push('Readiness signal only: this audit inspects crawlable HTML structure. It does not measure rankings, traffic, or whether any AI product cites the page.');
  lines.push('');
  return lines.join('\n');
}

/**
 * Run one CI audit.
 *
 * @param {object} options
 * @param {string} options.url Site entry URL.
 * @param {string} [options.baseline] Baseline audit payload path.
 * @param {number} [options.failUnder] Fail when the total is below this score.
 * @param {boolean} [options.failOnRegression] Fail when any rule regresses.
 * @param {number} [options.maxRegression] Tolerated total-score drop (default 0).
 * @param {object} [options.scanOptions] Extra scanSite options (now, maxPages…).
 * @returns {Promise<object>} result with `exitCode`, reports and rendered summary.
 */
export async function runCi(options = {}) {
  const cwd = path.resolve(options.cwd ?? process.cwd());
  if (!options.url) throw new Error('runCi needs a url');

  const scanOptions = { ...(options.scanOptions ?? {}) };
  const { scan, report } = await auditSite(options.url, scanOptions);

  let baseline = null;
  let baselineStatus = 'missing';
  if (options.baseline) {
    const file = resolveWorkspaceFile(cwd, options.baseline);
    baseline = await readJsonFile(file);
    if (!baseline) baselineStatus = 'missing';
    else if (!baseline.score) baselineStatus = 'unreadable';
    else if (!comparableSites(baseline.url, scan.startUrl)) baselineStatus = 'different-site';
    else if (!compareEngines(baseline.score, report).scoresComparable) baselineStatus = 'different-rubric';
    else baselineStatus = 'used';
  }

  const diff = baselineStatus === 'used' ? diffReports(baseline.score, report) : null;
  const plan = buildFixPlan(report, { scan, diff });
  const summary = renderCiSummary({
    url: scan.startUrl,
    total: report.total,
    grade: report.grade,
    rubricVersion: report.rubricVersion ?? null,
    sortVersion: report.sortVersion ?? null,
    pages: scan.stats.pages,
    counts: report.counts,
    dimensions: report.dimensions,
    platforms: report.platforms ?? [],
    diff,
    baselineStatus,
    actions: plan.actions.slice(0, 5),
  });

  const reasons = [];
  if (typeof options.failUnder === 'number' && report.total < options.failUnder) {
    reasons.push(`score ${report.total} is below --fail-under ${options.failUnder}`);
  }
  if (options.failOnRegression && diff) {
    const maxDrop = typeof options.maxRegression === 'number' ? options.maxRegression : 0;
    if (diff.counts.regressed > 0) {
      reasons.push(`${diff.counts.regressed} rule(s) regressed: ${diff.regressed.map((entry) => entry.ruleId).join(', ')}`);
    }
    if (diff.total.delta < -maxDrop) {
      reasons.push(`total dropped ${Math.abs(diff.total.delta)} (tolerance ${maxDrop})`);
    }
  }

  const exitCode = reasons.length > 0 ? 3 : 0;

  if (options.summaryFile) await writeText(path.resolve(cwd, options.summaryFile), summary);
  if (options.jsonFile) {
    await writeText(
      path.resolve(cwd, options.jsonFile),
      `${JSON.stringify({ scan, score: report, diff, plan: plan.json }, null, 2)}\n`,
    );
  }
  if (options.baselineOut && baselineStatus === 'missing' && !options.baseline) {
    // A baseline is written only when none was supplied: an existing reviewed
    // file is the caller's to update deliberately, and a file describing a
    // different site must never be replaced by this run.
    await writeText(
      path.resolve(cwd, options.baselineOut),
      `${JSON.stringify({ url: scan.startUrl, savedAt: scan.scannedAt, score: report }, null, 2)}\n`,
    );
  }
  if (options.reportFile) {
    await writeText(path.resolve(cwd, options.reportFile), renderAuditMarkdown(report, { scan, diff }));
  }

  return {
    url: scan.startUrl,
    total: report.total,
    grade: report.grade,
    counts: report.counts,
    dimensions: report.dimensions,
    platforms: report.platforms ?? [],
    diff,
    baselineStatus,
    exitCode,
    reasons,
    summary,
  };
}
