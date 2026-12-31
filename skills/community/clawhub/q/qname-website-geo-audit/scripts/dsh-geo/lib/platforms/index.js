/**
 * Platform profile evaluation.
 *
 * Profiles score separately from Core: a profile's score never changes the
 * site's Core total. Every profile declares its official sources, and each
 * rule returns evidence, a repair hint and an explicit status.
 */
import { BAIDU_PROFILE } from './baidu.js';
import { BING_PROFILE } from './bing.js';
import { OPENAI_PROFILE } from './openai.js';
import { PERPLEXITY_PROFILE } from './perplexity.js';

export const PLATFORM_PROFILES = [BING_PROFILE, BAIDU_PROFILE, OPENAI_PROFILE, PERPLEXITY_PROFILE];

const STATUS_FACTOR = { pass: 1, warn: 0.5, fail: 0, skip: 0 };

function round1(value) {
  return Math.round(value * 10) / 10;
}

function scoreProfile(profile, ctx) {
  const findings = profile.rules.map((rule) => {
    let outcome;
    try {
      outcome = rule.evaluate(ctx);
    } catch (error) {
      outcome = { status: 'fail', evidence: `Rule execution error: ${error?.message ?? String(error)}` };
    }
    if (!outcome || !['pass', 'warn', 'fail', 'skip'].includes(outcome.status)) {
      outcome = { status: 'fail', evidence: 'Rule returned no valid conclusion' };
    }
    return {
      id: rule.id,
      platform: profile.id,
      weight: rule.weight,
      title: rule.title,
      status: outcome.status,
      evidence: outcome.evidence ?? '',
      fix: rule.fix,
    };
  });

  const applicable = findings.reduce((sum, finding) => sum + (finding.status === 'skip' ? 0 : finding.weight), 0);
  const earned = findings.reduce((sum, finding) => sum + finding.weight * (STATUS_FACTOR[finding.status] ?? 0), 0);
  const total = applicable > 0 ? round1((earned / applicable) * 100) : 0;
  const actions = findings
    .filter((finding) => finding.status === 'fail' || finding.status === 'warn')
    .sort((a, b) => b.weight - a.weight || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));

  return {
    id: profile.id,
    title: profile.title,
    sources: [...profile.sources],
    ...(profile.limitation ? { limitation: profile.limitation } : {}),
    total,
    scored: applicable > 0,
    counts: {
      pass: findings.filter((finding) => finding.status === 'pass').length,
      warn: findings.filter((finding) => finding.status === 'warn').length,
      fail: findings.filter((finding) => finding.status === 'fail').length,
      skip: findings.filter((finding) => finding.status === 'skip').length,
    },
    findings,
    actions,
  };
}

/**
 * Evaluate every platform profile against one scan artifact.
 * @param {{scan: object, primary: object|null, pages: object[], factsPages: object[]}} ctx
 */
export function evaluatePlatforms(ctx) {
  return PLATFORM_PROFILES.map((profile) => scoreProfile(profile, ctx));
}