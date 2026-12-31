/**
 * Score a scan artifact against the fixed GEO rubric.
 *
 * Deterministic by construction: pure function of (artifact, rubric, now).
 * Dimension scores are percentages of the applicable rule weight; the total is
 * the weighted mean of the five dimensions using the product's fixed weights
 * (25/20/25/15/15). `warn` earns half weight, `skip` is removed from the
 * denominator. Numbers are rounded to one decimal place.
 */

import { evaluatePlatforms } from './platforms/index.js';
import {
  ACTION_SORT_VERSION, DIMENSIONS, PILLARS, RULES, RUBRIC_VERSION, actionImpact, evaluateRules, orderActions,
  toAction,
} from './rules.js';

export const SCORE_VERSION = 'score@1';

const STATUS_FACTOR = { pass: 1, warn: 0.5, fail: 0, skip: 0 };

const GRADES = [
  { min: 90, grade: 'A+', label: 'Excellent' },
  { min: 80, grade: 'A', label: 'Good' },
  { min: 70, grade: 'B', label: 'Usable' },
  { min: 55, grade: 'C', label: 'Needs work' },
  { min: 40, grade: 'D', label: 'Weak' },
  { min: 0, grade: 'F', label: 'Unusable' },
];

export function gradeFor(total) {
  return GRADES.find((entry) => total >= entry.min) ?? GRADES[GRADES.length - 1];
}

function round1(value) {
  return Math.round(value * 10) / 10;
}

function toTime(value) {
  if (value instanceof Date) return value.getTime();
  if (typeof value === 'number') return value;
  const parsed = Date.parse(String(value ?? ''));
  if (!Number.isFinite(parsed)) {
    throw new TypeError(`scoreScan needs a valid reference time, got: ${String(value)}`);
  }
  return parsed;
}

/**
 * @param {object} scan Artifact from scanSite().
 * @param {{now?: Date|string|number}} [options] Reference time for freshness.
 * @returns {object} JSON-serialisable score report.
 */
export function scoreScan(scan, options = {}) {
  if (!scan || !Array.isArray(scan.pages)) {
    throw new TypeError('scoreScan expects a scan artifact produced by scanSite()');
  }
  const nowMs = toTime(options.now ?? scan.scannedAt);
  const primary = scan.pages.find((page) => page.depth === 0 && page.facts)
    ?? scan.pages.find((page) => page.facts)
    ?? null;
  const factsPages = scan.pages.filter((page) => page.facts);

  const findings = evaluateRules({
    scan,
    primary,
    pages: scan.pages,
    factsPages,
    now: new Date(nowMs),
    nowMs,
  });

  const dimensionOrder = new Map(DIMENSIONS.map((dimension, index) => [dimension.id, index]));
  const ruleOrder = new Map(RULES.map((rule, index) => [rule.id, index]));
  findings.sort((a, b) => (dimensionOrder.get(a.dimension) ?? 99) - (dimensionOrder.get(b.dimension) ?? 99)
    || (ruleOrder.get(a.id) ?? 999) - (ruleOrder.get(b.id) ?? 999));

  const dimensions = DIMENSIONS.map((dimension) => {
    const own = findings.filter((finding) => finding.dimension === dimension.id);
    const applicable = own.reduce((sum, finding) => sum + (finding.status === 'skip' ? 0 : finding.weight), 0);
    const earned = own.reduce((sum, finding) => sum + finding.weight * (STATUS_FACTOR[finding.status] ?? 0), 0);
    const score = applicable > 0 ? round1((earned / applicable) * 100) : 0;
    return {
      id: dimension.id,
      title: dimension.title,
      summary: dimension.summary,
      weight: dimension.weight,
      score,
      scored: applicable > 0,
      // How many checks the dimension holds, so a reader can tell a measured 0
      // from a dimension that simply had nothing to evaluate.
      ruleCount: own.length,
      evaluatedCount: own.filter((finding) => finding.status !== 'skip').length,
      earnedWeight: round1(earned),
      applicableWeight: applicable,
      counts: {
        pass: own.filter((finding) => finding.status === 'pass').length,
        warn: own.filter((finding) => finding.status === 'warn').length,
        fail: own.filter((finding) => finding.status === 'fail').length,
        skip: own.filter((finding) => finding.status === 'skip').length,
      },
    };
  });

  const scoredDimensions = dimensions.filter((dimension) => dimension.scored);
  const totalWeight = scoredDimensions.reduce((sum, dimension) => sum + dimension.weight, 0);
  const total = round1(totalWeight > 0
    ? scoredDimensions.reduce((sum, dimension) => sum + dimension.score * dimension.weight, 0) / totalWeight
    : 0);
  const grade = gradeFor(total);

  const counts = {
    pass: findings.filter((finding) => finding.status === 'pass').length,
    warn: findings.filter((finding) => finding.status === 'warn').length,
    fail: findings.filter((finding) => finding.status === 'fail').length,
    skip: findings.filter((finding) => finding.status === 'skip').length,
  };

  // Pillars are a second view over the same findings: each rule belongs to
  // exactly one pillar, and the pillar score is that subset's weighted ratio.
  const pillars = PILLARS.map((pillar) => {
    const own = findings.filter((finding) => {
      const rule = RULES.find((entry) => entry.id === finding.id);
      return rule?.pillar === pillar.id;
    });
    const applicable = own.reduce((sum, finding) => sum + (finding.status === 'skip' ? 0 : finding.weight), 0);
    const earned = own.reduce((sum, finding) => sum + finding.weight * (STATUS_FACTOR[finding.status] ?? 0), 0);
    return {
      id: pillar.id,
      title: pillar.title,
      summary: pillar.summary,
      score: applicable > 0 ? round1((earned / applicable) * 100) : 0,
      scored: applicable > 0,
      ruleCount: own.length,
      evaluatedCount: own.filter((finding) => finding.status !== 'skip').length,
      counts: {
        pass: own.filter((finding) => finding.status === 'pass').length,
        warn: own.filter((finding) => finding.status === 'warn').length,
        fail: own.filter((finding) => finding.status === 'fail').length,
        skip: own.filter((finding) => finding.status === 'skip').length,
      },
    };
  });

  const dimensionById = new Map(dimensions.map((dimension) => [dimension.id, dimension]));
  const actions = orderActions(findings
    .filter((finding) => finding.status === 'fail' || finding.status === 'warn')
    .map((finding) => {
      const dimension = dimensionById.get(finding.dimension);
      const action = toAction(finding, actionImpact(finding, dimension));
      return {
        ...action,
        dimensionTitle: dimension?.title ?? finding.dimension,
      };
    }))
    .slice(0, 10);

  return {
    version: SCORE_VERSION,
    rubricVersion: RUBRIC_VERSION,
    // Identity of the repair-list ordering, so two runs can be compared
    // knowingly: a reordered list means the ordering changed, not the site.
    sortVersion: ACTION_SORT_VERSION,
    scannedAt: scan.scannedAt,
    startUrl: scan.startUrl,
    origin: scan.origin,
    total,
    grade: grade.grade,
    gradeLabel: grade.label,
    dimensions,
    pillars,
    counts,
    findings,
    actions,
    platforms: evaluatePlatforms({ scan, primary, pages: scan.pages, factsPages }),
    blockedByRobots: Boolean(scan.blockedByRobots),
    stats: scan.stats ?? { pages: factsPages.length, requested: 0, bytes: 0 },
  };
}