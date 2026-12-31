/**
 * Model-facing text for one audit.
 *
 * An MCP client shows this text to a model, so it has to be compact, factual
 * and explicit about what the numbers mean. The same facts also exist as JSON
 * in `.dsh-geo/latest.json` for anything that wants to parse them.
 */
const STATUS_LABEL = {
  pass: 'pass',
  warn: 'partial',
  fail: 'fail',
  skip: 'n/a',
};

/**
 * @param {object} scan - Scan artifact.
 * @param {object} report - Score report.
 * @returns {string} Markdown-ish plain text for a model.
 */
export function summariseScanForModel(scan, report) {
  const lines = [];
  lines.push(`Website visibility audit — ${scan.startUrl}`);
  lines.push(`Score: ${report.total}/100 (${report.grade} ${report.gradeLabel}) across ${scan.stats.pages} page(s)`);
  lines.push(`Checks: ${report.counts.pass} pass / ${report.counts.warn} partial / ${report.counts.fail} fail / ${report.counts.skip} n/a`);
  lines.push('');

  lines.push('Dimensions:');
  for (const dimension of report.dimensions) {
    if (dimension.scored === false) {
      // Not a zero: nothing in this dimension applied, so it is left out of the
      // total rather than counted as a failure.
      lines.push(`- ${dimension.title}: not evaluated (all ${dimension.ruleCount ?? 0} checks optional or not applicable; excluded from the total, weight ${dimension.weight})`);
      continue;
    }
    lines.push(`- ${dimension.title}: ${dimension.score} (weight ${dimension.weight})`);
  }
  lines.push('');

  const platforms = report.platforms ?? [];
  if (platforms.length > 0) {
    lines.push('Platform reference scores (these do NOT contribute to the score above):');
    for (const platform of platforms) {
      lines.push(`- ${platform.title}: ${platform.total}`);
    }
    // A high platform score can mean "nothing was blocked", not "nothing was
    // wrong" — say so, because that reading is easy to get backwards.
    const noRobots = report.findings.find((finding) => finding.id === 'disc.robots-present');
    if (noRobots && noRobots.status === 'fail') {
      lines.push('  Note: no robots.txt was found, so most crawler checks pass by default. A high platform score here means nothing is blocked, not that the site is well optimised.');
    }
    for (const platform of platforms) {
      if (platform.limitation) lines.push(`  note (${platform.title}): ${platform.limitation}`);
    }
    lines.push('');
  }

  if (report.blockedByRobots) {
    lines.push('robots.txt refused this audit, so no pages were fetched. Fix robots or get owner approval before re-running.');
    lines.push('');
  }

  if (report.actions.length > 0) {
    lines.push('Failures and partial results, ordered by how much one change buys, then by effort:');
    report.actions.forEach((action, index) => {
      const effort = action.effortLabel ? `, ${action.effortLabel}` : '';
      lines.push(`${index + 1}. [${action.dimensionTitle} ${action.weight}${effort}] ${action.title} — ${action.evidence}`);
      lines.push(`   fix: ${action.fix}`);
    });
  } else {
    lines.push('Every check passed.');
  }
  lines.push('');

  const failing = report.findings.filter((finding) => finding.status === 'fail' || finding.status === 'warn');
  if (failing.length > report.actions.length) {
    lines.push(`(${failing.length - report.actions.length} more checks need attention; see .dsh-geo/latest.json)`);
    lines.push('');
  }

  lines.push('This is a readiness report on crawlable structure. It does not measure rankings, traffic, or whether any AI product cites the page.');
  return lines.join('\n');
}

export { STATUS_LABEL };
