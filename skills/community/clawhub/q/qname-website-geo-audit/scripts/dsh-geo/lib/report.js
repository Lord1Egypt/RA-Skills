/**
 * Human reports, fix plans, and scan-to-scan diffs.
 *
 * Everything here is a pure function of score reports (plus the scan artifact
 * for header facts), so the Markdown and JSON written to `.dsh-geo/` are
 * reproducible for the same input.
 */

import { EFFORT_LABEL, EFFORT_ORDER, RULES, actionImpact, orderActions, toAction } from './rules.js';

export const REPORT_FORMAT_VERSION = 1;

/** What each root cause is, in the words a site owner would use. */
const ROOT_CAUSE_LABEL = {
  'crawler-policy': 'Crawl policy (robots and indexability)',
  sitemap: 'Sitemap and submission',
  metadata: 'Metadata such as title, description and dates',
  'page-structure': 'Heading hierarchy and body content container',
  'server-render': 'Server rendering (whether body content is in the initial HTML)',
  media: 'Images and media',
  'structured-data': 'Structured data',
  'content-shape': 'Content shape (Q&A, summaries, numbers, sources)',
  'site-identity': 'Site identity (about, contact, privacy)',
  'entity-graph': 'Entity graph (@id, sameAs, name consistency)',
  'ai-preview': 'AI display controls (nosnippet, max-snippet, data-nosnippet)',
  'http-semantics': 'HTTP semantics (404, redirects, status codes)',
  transport: 'HTTPS and security headers',
  'information-architecture': 'Internal links and URL structure',
  internationalisation: 'Multilingual annotations',
  'machine-manifest': 'Machine-readable manifest (llms.txt, feed, Link)',
  'agent-integration': 'Agent-callable capabilities (WebMCP, optional)',
  other: 'Other issues',
};

const STATUS_LABEL = {
  pass: 'Pass',
  warn: 'Partial',
  fail: 'Fail',
  skip: 'N/A',
};

const STATUS_FACTOR = { pass: 1, warn: 0.5, fail: 0, skip: 0 };

function round1(value) {
  return Math.round(value * 10) / 10;
}

function signed(value) {
  if (value > 0) return `+${value}`;
  return String(value);
}

function siteHost(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, '').toLowerCase();
  } catch {
    return String(url ?? '').toLowerCase();
  }
}

/** Two reports can be compared only when they audit the same site. */
export function comparableSites(previousUrl, currentUrl) {
  return siteHost(previousUrl) === siteHost(currentUrl);
}

/**
 * Say whether two reports can be compared at all, and which part moved.
 *
 * A score delta is only attributable to the site when the ruler is unchanged:
 * a different rubric, scoring code or ordering between the two runs mixes "the
 * site changed" with "the tool changed". Reports must say which one happened
 * instead of letting the reader guess — a list that reorders across a tool
 * upgrade looks exactly like a site that changed.
 *
 * @param {object|null} previous
 * @param {object|null} current
 */
export function compareEngines(previous, current) {
  const field = (key) => ({
    previous: previous?.[key] ?? null,
    current: current?.[key] ?? null,
    same: (previous?.[key] ?? null) === (current?.[key] ?? null),
  });
  const rubric = field('rubricVersion');
  const score = field('version');
  const sort = field('sortVersion');
  return {
    rubric,
    score,
    sort,
    // Ordering moves the repair list and nothing else, so it is reported but
    // does not block a score comparison.
    scoresComparable: rubric.same && score.same,
  };
}

/**
 * Why a saved comparison may not mean what it looks like.
 *
 * Empty when both runs used the same rubric, scoring code and ordering. Each
 * entry is a sentence a report can print verbatim, in the user's language.
 * @param {object|null} diff
 */
export function describeEngineMismatch(diff) {
  const engines = diff?.engines;
  if (!engines) return [];
  const notes = [];
  if (!engines.scoresComparable) {
    const parts = [];
    if (!engines.rubric.same) parts.push(`Rules ${engines.rubric.previous ?? 'unknown'} → ${engines.rubric.current ?? 'unknown'}`);
    if (!engines.score.same) parts.push(`Scorer ${engines.score.previous ?? 'unknown'} → ${engines.score.current ?? 'unknown'}`);
    notes.push(`The two runs used different versions (${parts.join('; ')}), so the score difference cannot be attributed entirely to site changes. Rescan once as the new baseline, then compare.`);
  }
  if (!engines.sort.same) {
    notes.push(`Ordering version ${engines.sort.previous ?? 'unknown'} → ${engines.sort.current ?? 'unknown'}: the order of the repair list changes, the score is unaffected.`);
  }
  return notes;
}

/**
 * Compare a previous score report with the current one.
 * @param {object} previous
 * @param {object} current
 * @returns {object|null} null when either side is missing.
 */
export function diffReports(previous, current) {
  if (!previous || !current) return null;

  const before = new Map(previous.findings.map((finding) => [finding.id, finding.status]));
  const fixed = [];
  const regressed = [];
  const changed = [];
  let stillFailing = 0;

  for (const finding of current.findings) {
    const was = before.get(finding.id);
    if (was === undefined) continue;
    const now = finding.status;
    if (was === now) {
      if (now !== 'pass' && now !== 'skip') stillFailing += 1;
      continue;
    }
    if (now === 'pass') {
      if (was !== 'skip') fixed.push({ ruleId: finding.id, title: finding.title, dimension: finding.dimension, from: was });
    } else if (was === 'pass') {
      regressed.push({ ruleId: finding.id, title: finding.title, dimension: finding.dimension, to: now });
    } else if ((STATUS_FACTOR[now] ?? 0) > (STATUS_FACTOR[was] ?? 0)) {
      changed.push({ ruleId: finding.id, title: finding.title, dimension: finding.dimension, from: was, to: now, direction: 'up' });
    } else {
      changed.push({ ruleId: finding.id, title: finding.title, dimension: finding.dimension, from: was, to: now, direction: 'down' });
    }
  }

  return {
    previous: {
      startUrl: previous.startUrl,
      scannedAt: previous.scannedAt,
      total: previous.total,
      grade: previous.grade,
    },
    engines: compareEngines(previous, current),
    total: {
      before: previous.total,
      after: current.total,
      delta: round1(current.total - previous.total),
    },
    dimensions: current.dimensions.map((dimension) => {
      const old = previous.dimensions.find((entry) => entry.id === dimension.id);
      const beforeScore = old ? old.score : 0;
      return {
        id: dimension.id,
        title: dimension.title,
        before: beforeScore,
        after: dimension.score,
        delta: round1(dimension.score - beforeScore),
      };
    }),
    fixed,
    regressed,
    changed,
    counts: {
      fixed: fixed.length,
      regressed: regressed.length,
      changed: changed.length,
      stillFailing,
    },
  };
}

function escapeInline(value) {
  return String(value ?? '').replace(/\s+/g, ' ').trim();
}

/**
 * A prioritized, grouped repair list derived from every non-pass finding.
 * @param {object} report
 * @param {{scan?: object, diff?: object|null}} [context]
 */
/**
 * Group actions by the fix they share, so a report can say "one change clears
 * these eight findings" instead of listing eight separate chores.
 * @param {Array<object>} actions
 */
export function groupByRootCause(actions) {
  const groups = new Map();
  for (const action of actions) {
    const group = groups.get(action.rootCause)
      ?? { rootCause: action.rootCause, findings: 0, impact: 0, efforts: new Set(), actions: [] };
    group.actions.push(action);
    group.findings += 1;
    group.impact = round1(group.impact + action.impact);
    group.efforts.add(action.effort);
    groups.set(action.rootCause, group);
  }
  return [...groups.values()]
    .map((group) => ({
      rootCause: group.rootCause,
      findings: group.findings,
      impact: group.impact,
      // The group is as easy as its hardest item: fixing half a root cause does
      // not remove the cause.
      effort: [...group.efforts].sort((a, b) => EFFORT_ORDER[b] - EFFORT_ORDER[a])[0],
      actions: group.actions,
    }))
    // A group is worth its summed measured impact, not its head count: eight
    // weight-5 findings must not outrank one weight-75 finding just by number.
    .sort((a, b) => b.impact - a.impact
      || (EFFORT_ORDER[a.effort] - EFFORT_ORDER[b.effort])
      || b.findings - a.findings
      || (a.rootCause < b.rootCause ? -1 : a.rootCause > b.rootCause ? 1 : 0));
}

export function buildFixPlan(report, context = {}) {
  const { scan = null, diff = null } = context;
  const actions = report.findings
    .filter((finding) => finding.status === 'fail' || finding.status === 'warn')
    .map((finding) => {
      const dimension = report.dimensions.find((entry) => entry.id === finding.dimension);
      return {
        ...toAction(finding, actionImpact(finding, dimension)),
        dimensionTitle: dimension?.title ?? finding.dimension,
        evidence: escapeInline(finding.evidence),
        fix: escapeInline(finding.fix),
        verify: `After rescanning, rule \`${finding.id}\` should be pass`,
      };
    });

  // Same ordering as the score report, so the plan and the summary agree.
  actions.splice(0, actions.length, ...orderActions(actions));

  const generatedAt = scan?.scannedAt ?? report.scannedAt ?? null;
  const payload = {
    formatVersion: REPORT_FORMAT_VERSION,
    generatedAt,
    url: report.startUrl,
    rubricVersion: report.rubricVersion,
    score: { total: report.total, grade: report.grade, gradeLabel: report.gradeLabel },
    previous: diff ? diff.previous : null,
    actionCount: actions.length,
    actions,
    rootCauses: groupByRootCause(actions),
  };

  return {
    actions,
    json: payload,
    markdown: renderFixPlanMarkdown(report, actions, { scan, diff }),
  };
}

function renderFixPlanMarkdown(report, actions, { scan, diff }) {
  const lines = [];
  lines.push(`# GEO repair list — ${report.startUrl}`);
  lines.push('');
  const facts = [
    `Total score **${report.total} / 100** (${report.grade} ${report.gradeLabel})`,
    `Rubric version \`${report.rubricVersion}\``,
    ...(report.sortVersion ? [`Ordering version \`${report.sortVersion}\``] : []),
  ];
  if (scan?.scannedAt) facts.push(`Scan time ${scan.scannedAt}`);
  if (scan?.stats) facts.push(`Crawled ${scan.stats.pages} pages / ${scan.stats.requested} requests`);
  if (diff) facts.push(`Compared with the previous run ${diff.previous.scannedAt} ${diff.previous.total} → ${report.total} (${signed(diff.total.delta)})`);
  lines.push(`> ${facts.join(' · ')}`);
  lines.push('');
  lines.push('Ordering rule: sort by "how many points the total score would gain once this item is fixed", highest first; when gains tie, fix the cheaper item first, then keep items with the same root cause together. The gain is computed from the rule weight and the dimension weight, and can be checked against the scores above. **Effort and root cause are engineering judgement and do not take part in scoring**; they only affect the order. Evidence and acceptance criteria both come from measurement.');
  lines.push('');

  const groups = groupByRootCause(actions);
  if (groups.length > 1) {
    lines.push('## Grouped by root cause');
    lines.push('');
    lines.push('Failures in the same group usually clear together in a single change.');
    lines.push('');
    lines.push('| Root cause | Items | Combined score gain once fixed | Effort for the whole group |');
    lines.push('|---|---|---|---|');
    for (const group of groups) {
      lines.push(`| ${ROOT_CAUSE_LABEL[group.rootCause] ?? group.rootCause} | ${group.findings} | ${group.impact} | ${EFFORT_LABEL[group.effort]} |`);
    }
    lines.push('');
  }

  if (diff) {
    lines.push('## Compared with the previous scan');
    lines.push('');
    const engineNotes = describeEngineMismatch(diff);
    for (const note of engineNotes) lines.push(`> ${note}`);
    if (engineNotes.length > 0) lines.push('');
    const fixedList = diff.fixed.length > 0 ? diff.fixed.map((entry) => `\`${entry.ruleId}\``).join(', ') : 'None';
    const regressedList = diff.regressed.length > 0 ? diff.regressed.map((entry) => `\`${entry.ruleId}\``).join(', ') : 'None';
    lines.push(`- Fixed: ${fixedList}`);
    lines.push(`- Regressed: ${regressedList}`);
    lines.push(`- Still failing: ${diff.counts.stillFailing} items`);
    lines.push('');
  }

  if (actions.length === 0) {
    lines.push('## Conclusion');
    lines.push('');
    lines.push('All checks pass; there is nothing to fix. Keep the current structure and rescan after every content or template change.');
    lines.push('');
    return `${lines.join('\n')}\n`;
  }

  lines.push('## Repair order');
  lines.push('');
  const top = actions.slice(0, 5);
  top.forEach((action, index) => {
    lines.push(`${index + 1}. **${action.dimensionTitle} / ${action.title}** (${STATUS_LABEL[action.status]}, weight ${action.weight}, about +${action.impact} points once fixed, ${action.effortLabel})`);
    lines.push(`   - Evidence: ${action.evidence}`);
    lines.push(`   - How to fix: ${action.fix}`);
    lines.push(`   - Acceptance: ${action.verify}`);
  });
  lines.push('');

  const dimensions = report.dimensions;
  for (const dimension of dimensions) {
    const own = actions.filter((action) => action.dimension === dimension.id);
    if (own.length === 0) continue;
    lines.push(`## ${dimension.title} (${dimension.score} / 100, weight ${dimension.weight})`);
    lines.push('');
    for (const action of own) {
      lines.push(`### [${action.ruleId}] ${action.title}`);
      lines.push('');
      lines.push(`- Status: ${STATUS_LABEL[action.status]} (weight ${action.weight})`);
      lines.push(`- Evidence: ${action.evidence}`);
      lines.push(`- How to fix: ${action.fix}`);
      lines.push(`- Acceptance: ${action.verify}`);
      lines.push('');
    }
  }

  const platformActions = (report.platforms ?? []).flatMap((platform) =>
    (platform.actions ?? []).map((action) => ({ ...action, platformTitle: platform.title })));
  if (platformActions.length > 0) {
    lines.push('## Platform adaptation (reference only, not counted in the Core total)');
    lines.push('');
    for (const action of platformActions) {
      lines.push(`### [${action.platformTitle}] ${action.title}`);
      lines.push('');
      lines.push(`- Status: ${STATUS_LABEL[action.status]} (weight ${action.weight})`);
      lines.push(`- Evidence: ${escapeInline(action.evidence)}`);
      lines.push(`- How to fix: ${escapeInline(action.fix)}`);
      lines.push('');
    }
  }

  lines.push('## Rescan');
  lines.push('');
  lines.push('After changing the code, rescan with the same site and the same reference time, so that the score change can be attributed to the change itself:');
  lines.push('');
  lines.push('```sh');
  lines.push(`dsh-geo scan ${report.startUrl} --save --now ${scan?.scannedAt ?? '<first scan time>'}`);
  lines.push('dsh-geo diff .dsh-geo/history/<before-the-change>.json .dsh-geo/latest.json');
  lines.push('```');
  lines.push('');
  lines.push('Or rerun `geo_scan` in an agent session; the report is written to `.dsh-geo/` automatically and compared with the previous run.');
  lines.push('');
  return `${lines.join('\n')}\n`;
}

/**
 * Markdown summary for one audit, written to `.dsh-geo/report.md`.
 * @param {object} report
 * @param {{scan?: object, diff?: object|null}} [context]
 */
export function renderAuditMarkdown(report, context = {}) {
  const { scan = null, diff = null } = context;
  const lines = [];
  lines.push(`# GEO audit report — ${report.startUrl}`);
  lines.push('');
  lines.push(`> Total score **${report.total} / 100** (${report.grade} ${report.gradeLabel}) · rubric version \`${report.rubricVersion}\`${scan?.scannedAt ? ` · scanned at ${scan.scannedAt}` : ''}`);
  lines.push('');
  if (report.blockedByRobots) {
    lines.push('> **robots.txt refused the scan\'s user agent**, so no pages were crawled in this run. Fix robots, or rescan with `--no-robots` after the owner confirms.');
    lines.push('');
  }
  lines.push('## Five-dimension scores');
  lines.push('');
  lines.push('| Dimension | Score | Weight | Pass | Partial | Fail | N/A |');
  lines.push('|---|---|---|---|---|---|---|');
  for (const dimension of report.dimensions) {
    const { pass, warn, fail, skip } = dimension.counts;
    lines.push(`| ${dimension.title} | ${dimension.score} | ${dimension.weight} | ${pass} | ${warn} | ${fail} | ${skip} |`);
  }
  lines.push('');
  lines.push(`Checks total: pass ${report.counts.pass} / partial ${report.counts.warn} / fail ${report.counts.fail} / N/A ${report.counts.skip}`);
  lines.push('');

  if (Array.isArray(report.pillars) && report.pillars.length > 0) {
    lines.push('## Three pillars (a second view of the same rules)');
    lines.push('');
    lines.push('| Pillar | Score | Checks | Pass | Partial | Fail |');
    lines.push('|---|---|---|---|---|---|');
    for (const pillar of report.pillars) {
      const { pass, warn, fail } = pillar.counts;
      lines.push(`| ${pillar.title} | ${pillar.score} | ${pillar.ruleCount} | ${pass} | ${warn} | ${fail} |`);
    }
    lines.push('');
  }

  if (Array.isArray(report.platforms) && report.platforms.length > 0) {
    lines.push('## Platform adaptation (reference only, not counted in the Core total)');
    lines.push('');
    lines.push('| Platform | Score | Pass | Partial | Fail | N/A |');
    lines.push('|---|---|---|---|---|---|');
    for (const platform of report.platforms) {
      const { pass, warn, fail, skip } = platform.counts;
      lines.push(`| ${platform.title} | ${platform.total} | ${pass} | ${warn} | ${fail} | ${skip} |`);
    }
    lines.push('');
    for (const platform of report.platforms) {
      if (platform.actions.length === 0) continue;
      lines.push(`**${platform.title}:**`);
      for (const action of platform.actions) {
        lines.push(`- ${action.title} — ${escapeInline(action.evidence)}`);
      }
      lines.push('');
    }
    const limitations = report.platforms.filter((platform) => platform.limitation);
    for (const platform of limitations) {
      lines.push(`> ${platform.title}: ${escapeInline(platform.limitation)}`);
    }
    if (limitations.length > 0) lines.push('');
    lines.push('Platform checks reflect only the verifiable items in that platform\'s public documentation; they do not represent ranking or citation results on that platform.');
    lines.push('');
  }

  if (diff) {
    lines.push('## Compared with the previous run');
    lines.push('');
    const engineNotes = describeEngineMismatch(diff);
    for (const note of engineNotes) lines.push(`> ${note}`);
    if (engineNotes.length > 0) lines.push('');
    lines.push(`Previous run ${diff.previous.scannedAt}: ${diff.previous.total} → this run ${report.total} (${signed(diff.total.delta)})`);
    lines.push('');
    for (const dimension of diff.dimensions) {
      if (dimension.delta === 0) continue;
      lines.push(`- ${dimension.title}: ${dimension.before} → ${dimension.after} (${signed(dimension.delta)})`);
    }
    if (diff.regressed.length > 0) {
      lines.push('');
      lines.push(`**Regressions:** ${diff.regressed.map((entry) => `\`${entry.ruleId}\``).join(', ')}`);
    }
    lines.push('');
  }

  const top = report.actions.slice(0, 8);
  if (top.length > 0) {
    lines.push('## Repair list, highest impact first');
    lines.push('');
    lines.push('Sorted by "how many points the total score would gain once this item is fixed", highest first; when gains tie, fix the cheaper item first.');
    lines.push('');
    top.forEach((action, index) => {
      const cost = action.effortLabel ? `, ${action.effortLabel}` : '';
      lines.push(`${index + 1}. **${action.dimensionTitle} · ${action.title}** (about +${action.impact} points once fixed${cost}) — ${action.evidence}`);
      lines.push(`   ${action.fix}`);
    });
    lines.push('');
  }

  if (scan?.stats) {
    lines.push('## Crawl overview');
    lines.push('');
    lines.push(`- Pages: ${scan.stats.pages} (${scan.stats.requested} requests, ${scan.stats.bytes} bytes transferred)`);
    lines.push(`- robots.txt: ${scan.robots?.found ? 'present' : 'absent'}`);
    lines.push(`- sitemap: ${scan.sitemap?.valid ? `${scan.sitemap.urlCount} URLs` : 'no usable sitemap'}`);
    lines.push(`- llms.txt: ${scan.llms?.found ? (scan.llms.valid ? 'valid' : 'present but structurally invalid') : 'absent'}`);
    if (scan.errors?.length > 0) {
      lines.push(`- Crawl errors: ${scan.errors.length} items (see \`errors\` in latest.json)`);
    }
    lines.push('');
  }

  lines.push('The complete machine-readable results are in `.dsh-geo/latest.json`; the repair list is in `.dsh-geo/fix-plan.md`.');
  lines.push('');
  return lines.join('\n');
}

/**
 * Compact, model-facing summary of a score report.
 * @param {object} report
 * @param {{limit?: number}} [options]
 */
export function summarizeReport(report, options = {}) {
  const limit = options.limit ?? 5;
  return {
    total: report.total,
    grade: report.grade,
    gradeLabel: report.gradeLabel,
    // The two identities a reader needs to tell "my site changed" from "the
    // tool changed": the rubric moves scores, the ordering moves the list.
    rubricVersion: report.rubricVersion ?? null,
    sortVersion: report.sortVersion ?? null,
    counts: report.counts,
    dimensions: report.dimensions.map((dimension) => ({
      id: dimension.id,
      title: dimension.title,
      weight: dimension.weight,
      score: dimension.score,
      // A dimension whose checks are all optional or not applicable is excluded
      // from the total; without this flag the exclusion is invisible and the
      // score looks like a measured zero.
      scored: dimension.scored !== false,
      ruleCount: dimension.ruleCount ?? null,
    })),
    pillars: (report.pillars ?? []).map((pillar) => ({
      id: pillar.id,
      title: pillar.title,
      score: pillar.score,
      counts: pillar.counts,
      // How many rules the pillar score actually rests on.
      ruleCount: pillar.ruleCount ?? null,
      scored: pillar.scored !== false,
    })),
    platforms: (report.platforms ?? []).map((platform) => ({
      id: platform.id,
      title: platform.title,
      total: platform.total,
      counts: platform.counts,
      ...(platform.limitation ? { limitation: platform.limitation } : {}),
      actions: platform.actions.slice(0, 3).map((action) => ({
        ruleId: action.id,
        title: action.title,
        status: action.status,
        weight: action.weight,
        evidence: action.evidence,
        fix: action.fix,
      })),
    })),
    topActions: report.actions.slice(0, limit).map((action) => ({
      ruleId: action.ruleId,
      dimension: action.dimension,
      dimensionTitle: action.dimensionTitle,
      title: action.title,
      status: action.status,
      weight: action.weight,
      // The measured gap this fix closes, in the same unit the dimension scores
      // use. Without it the order looks arbitrary; with it the order is checkable.
      impact: action.impact ?? null,
      // Advisory ordering data: lets the model say which fix is cheap instead
      // of estimating cost itself.
      effort: action.effort ?? null,
      effortLabel: action.effortLabel ?? null,
      rootCause: action.rootCause ?? null,
      evidence: action.evidence,
      fix: action.fix,
    })),
  };
}