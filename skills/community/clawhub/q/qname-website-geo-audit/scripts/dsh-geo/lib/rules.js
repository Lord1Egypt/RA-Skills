/**
 * The GEO rubric: a fixed, deterministic catalog of checks.
 *
 * Nothing here calls a model or a clock of its own: every check reads only the
 * scan artifact (plus the caller's `now` for freshness). Rules are the single
 * source of truth for weights, findings, and the fix catalogue.
 *
 * Status semantics:
 *  - pass: full weight
 *  - warn: half weight (partial evidence)
 *  - fail: zero weight
 *  - skip: excluded from the denominator (not applicable)
 */

import {
  classifySameAs, danglingIdReferences, declaredEntities, idReferences, idsByEntityName, kindsById,
  nameVisibleOnPage,
} from './entity.js';
import { directivesFor } from './directives.js';
import { AI_CRAWLER_BEHAVIOR, AI_CRAWLER_ROLE } from './robots.js';
import { checkPageTypeSchema, checkSchemaCompleteness } from './schema.js';

export const RUBRIC_VERSION = 'geo-rubric@7';

/**
 * How much work a fix is, and which failures usually share one fix.
 *
 * Neither value is measured from the page: `effort` is an engineering judgement
 * and `rootCause` is a grouping of rules that tend to fail together. They are
 * used only to order and group the repair list — never in scoring, so the audit
 * stays deterministic and every number stays traceable to evidence.
 */
export const EFFORT_ORDER = { trivial: 0, moderate: 1, architectural: 2 };

/**
 * Identity of the repair-list ordering.
 *
 * Two scans of the same site can return different lists for one reason only:
 * the ordering changed between the runs. A bare version number cannot tell a
 * site owner that, so the ordering carries its own version and every report
 * states it next to the score's rubric version.
 */
export const ACTION_SORT_VERSION = 'sort@2';

export const EFFORT_LABEL = {
  trivial: 'a few lines',
  moderate: 'template or content',
  architectural: 'architecture',
};

/**
 * Attach the advisory ordering data to a raw finding.
 *
 * Both the score report and the fix plan expose an action list, and they must
 * agree: two different orderings for the same findings would make the fix plan
 * contradict the summary beside it.
 *
 * @param {object} finding - One evaluated rule.
 * @param {number} impact - Total-score points this fix would recover (see `actionImpact`).
 */
export function toAction(finding, impact) {
  const rule = RULES.find((entry) => entry.id === finding.id);
  const effort = rule?.effort ?? 'moderate';
  return {
    ruleId: finding.id,
    dimension: finding.dimension,
    title: finding.title,
    status: finding.status,
    weight: finding.weight,
    evidence: finding.evidence,
    fix: finding.fix,
    impact,
    effort,
    effortLabel: EFFORT_LABEL[effort],
    rootCause: rule?.rootCause ?? 'other',
  };
}

/**
 * How many total-score points fixing this finding would recover.
 *
 * A dimension's score is a percentage of the applicable rule weight, so one
 * rule is worth `weight / applicableWeight` of that dimension, and the
 * dimension contributes `dimensionWeight` percent of the total. Expressing the gap in
 * total points (instead of a dimensionless weight product) is what makes the
 * order checkable: the reader can add the numbers up and compare them with the
 * score they were given.
 *
 * @param {object} finding - one evaluated rule.
 * @param {{weight: number, applicableWeight: number}} dimension - the scored dimension.
 */
export function actionImpact(finding, dimension) {
  const applicable = dimension?.applicableWeight ?? 0;
  const dimensionWeight = dimension?.weight ?? 0;
  if (applicable <= 0 || dimensionWeight <= 0) return 0;
  const factor = finding.status === 'fail' ? 1 : finding.status === 'warn' ? 0.5 : 0;
  return Math.round((factor * finding.weight * (dimensionWeight / applicable)) * 10) / 10;
}

/**
 * Order actions by the score they would recover, largest first.
 *
 * `impact` is expressed in total-score points, so the order is checkable
 * against the score itself: a reader who sees a +3.8 fix above three +1.5
 * fixes can verify the numbers instead of trusting the sort. Cost and root
 * cause are engineering judgement, so they only break ties — a cheaper fix of
 * equal impact comes first, and an equal-impact fix shared by a larger
 * root-cause group comes first because one change clears all of them. Neither
 * field ever moves a lower-impact item above a higher-impact one.
 */
/**
 * Count a noun in English, which inflects for number where Chinese does not.
 *
 * Evidence strings are read next to a verdict, so "1 images" undermines the
 * report: it looks like a bug in the measurement rather than a small site.
 *
 * @param {number} count
 * @param {string} singular - singular form, e.g. "image"
 * @param {string} [plural] - plural form when it is not simply `singular + "s"`
 */
function count(count, singular, plural = `${singular}s`) {
  return `${count} ${count === 1 ? singular : plural}`;
}

export function orderActions(actions) {
  const groupSize = new Map();
  for (const action of actions) {
    groupSize.set(action.rootCause, (groupSize.get(action.rootCause) ?? 0) + 1);
  }
  const effortRank = (action) => EFFORT_ORDER[action.effort] ?? 1;
  return actions.slice().sort((a, b) => b.impact - a.impact
    || effortRank(a) - effortRank(b)
    || (groupSize.get(b.rootCause) ?? 0) - (groupSize.get(a.rootCause) ?? 0)
    || (a.ruleId < b.ruleId ? -1 : a.ruleId > b.ruleId ? 1 : 0));
}

/**
 * The three optimisation pillars industry tools report separately.
 *
 * They are a second view over the same rules, never a second score: a rule
 * contributes to exactly one pillar, and the pillars explain which part of the
 * problem a finding belongs to. Adding a pillar does not change the Core total,
 * which stays the five-dimension weighted score.
 */
export const PILLARS = [
  {
    id: 'seo',
    title: 'SEO',
    summary: 'Classic search engines: crawling, indexing, metadata, canonical URLs and discoverability.',
  },
  {
    id: 'aeo',
    title: 'AEO',
    summary: 'Answer engines: the answerable structure, Q&A and entities that voice assistants and snippet surfaces need.',
  },
  {
    id: 'geo',
    title: 'GEO',
    summary: 'Generative engines: AI crawler policy, machine manifest, citability and freshness.',
  },
];

export const DIMENSIONS = [
  {
    id: 'discoverability',
    title: 'Discoverability',
    weight: 25,
    summary: 'Whether crawlers can find, fetch and index pages: robots, sitemap, canonical, internal links.',
  },
  {
    id: 'parsability',
    title: 'Parsability',
    weight: 20,
    summary: 'Whether page structure and body content can still be parsed reliably when JavaScript is not executed.',
  },
  {
    id: 'citability',
    title: 'Citability',
    weight: 25,
    summary: 'Whether content is ready to be quoted directly by an LLM: Q&A structure, fact density, sources, freshness and author.',
  },
  {
    id: 'trust',
    title: 'Entity and trust',
    weight: 15,
    summary: 'Whether the site identity can be verified: HTTPS, organisation schema, contact details, security headers and external endorsement.',
  },
  {
    id: 'manifest',
    title: 'Machine manifest',
    weight: 15,
    summary: 'An explicit entry point for machine readers: llms.txt, structured data, OpenGraph, feeds and Link hints.',
  },
];

const MONTH_MS = 30.4375 * 24 * 60 * 60 * 1000;
const GENERIC_LINK_TEXT = new Set([
  'click here', 'click', 'here', 'read more', 'more', 'learn more', 'details',
  'link', 'this', 'View', 'Details', 'See details', 'More', 'Click here', 'Click', 'Learn more', 'here',
]);

function pass(evidence) {
  return { status: 'pass', evidence };
}

function warn(evidence) {
  return { status: 'warn', evidence };
}

function fail(evidence) {
  return { status: 'fail', evidence };
}

function skip(evidence) {
  return { status: 'skip', evidence };
}

function pageUrlOf(page) {
  try {
    return new URL(page.url);
  } catch {
    return null;
  }
}

function pathnameOf(url) {
  try {
    return new URL(url).pathname;
  } catch {
    return '';
  }
}

function trimSlash(value) {
  const url = new URL(value);
  url.hash = '';
  let path = url.pathname;
  if (path.length > 1 && path.endsWith('/')) path = path.slice(0, -1);
  return `${url.origin}${path}${url.search}`;
}

function uniqueBy(list, keyFn) {
  const seen = new Set();
  const out = [];
  for (const entry of list) {
    const key = keyFn(entry);
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(entry);
  }
  return out;
}

function linkMatching(pages, pattern) {
  for (const page of pages) {
    if (!page.facts) continue;
    for (const link of page.facts.internalLinks) {
      const path = pathnameOf(link.href);
      if (pattern.test(path)) return { page, link };
    }
  }
  return null;
}

/**
 * Parse a date without depending on the machine timezone. Offset-less
 * date-times are pinned to UTC so two hosts with different TZ settings score
 * the same artifact identically.
 */
export function parseDateValue(value) {
  if (typeof value !== 'string') return Number.NaN;
  const trimmed = value.trim();
  if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) return Date.parse(`${trimmed}T00:00:00Z`);
  const match = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?)(Z|[+-]\d{2}:?\d{2})?$/.exec(trimmed);
  if (!match) return Number.NaN;
  const zone = match[3] ?? 'Z';
  return Date.parse(`${match[1]}T${match[2]}${zone}`);
}

function parsedDates(facts) {
  const dates = [];
  for (const entry of facts.dateValues ?? []) {
    const value = typeof entry === 'string' ? entry : entry.value;
    if (typeof value !== 'string') continue;
    const time = parseDateValue(value);
    if (Number.isFinite(time)) dates.push({ time, value });
  }
  return dates.sort((a, b) => b.time - a.time);
}

function monthsAgo(from, now) {
  return Math.round(((now - from) / MONTH_MS) * 10) / 10;
}

function imageStats(factsPages) {
  let total = 0;
  let withAlt = 0;
  for (const page of factsPages) {
    for (const image of page.facts.images) {
      total += 1;
      if (image.hasAlt) withAlt += 1;
    }
  }
  return { total, withAlt };
}

function jsonLdBlocks(factsPages) {
  return factsPages.flatMap((page) => page.facts.jsonLd.map((block) => ({ page, block })));
}

function orgEntities(factsPages) {
  return factsPages.flatMap((page) => page.facts.orgEntities.map((entity) => ({ page, entity })));
}

/**
 * Bare hostname of a URL, without `www.`, or null when it cannot be parsed.
 * @param {string} value
 */
function hostOf(value) {
  try {
    return new URL(String(value)).hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return null;
  }
}

/**
 * The robots directives that actually apply to Google.
 *
 * `<meta name="robots">` and `<meta name="googlebot">` are unscoped; an
 * `X-Robots-Tag` entry may be scoped to one bot (`bingbot: nosnippet`), and a
 * directive aimed at Bing must not change a Google verdict.
 * @param {object|null} primary
 * @returns {string[]} lowercase directive tokens.
 */
function googleDirectives(primary) {
  return directivesFor(primary, 'googlebot');
}

function googleNoindex(directives) {
  return directives.includes('noindex') || directives.includes('none');
}

/**
 * Evaluate every rule once.
 * @param {{scan: object, primary: object|null, pages: object[], factsPages: object[], now: Date|string|number}} ctx
 */
export function evaluateRules(ctx) {
  return RULES.map((rule) => {
    let outcome;
    try {
      outcome = rule.evaluate(ctx);
    } catch (error) {
      outcome = fail(`Rule execution error: ${error?.message ?? String(error)}`);
    }
    if (!outcome || !['pass', 'warn', 'fail', 'skip'].includes(outcome.status)) {
      outcome = fail('The rule returned no valid result');
    }
    return {
      id: rule.id,
      dimension: rule.dimension,
      weight: rule.weight,
      title: rule.title,
      status: outcome.status,
      evidence: outcome.evidence ?? '',
      fix: rule.fix,
      action: rule.action ?? rule.fix,
    };
  });
}

/**
 * @typedef {object} Rule
 * @property {string} id
 * @property {string} dimension
 * @property {number} weight
 * @property {string} title
 * @property {string} fix
 * @property {(ctx: object) => {status: string, evidence: string}} evaluate
 */

/** @type {Rule[]} */
export const RULES = [
  // ------------------------------------------------------------ Discoverability
  {
    id: 'disc.robots-present',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 3,
    title: 'robots.txt is reachable',
    fix: 'Publish a robots.txt at the site root declaring the Sitemap and your AI crawler policy; it must return 200 and be plain text.',
    evaluate({ scan }) {
      if (scan.robots.found) return pass(`HTTP ${scan.robots.status}, ${scan.robots.text.length} bytes`);
      if (scan.robots.status === 0) return fail('Fetch failed, no readable robots.txt');
      return fail(`HTTP ${scan.robots.status}, no usable robots.txt`);
    },
  },
  {
    id: 'disc.robots-not-blocking-site',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 4,
    title: 'robots.txt does not block the site',
    fix: 'Remove the blanket Disallow: / ban; add per-path rules only for paths that genuinely need to stay private.',
    evaluate({ scan }) {
      if (scan.blockedByRobots) {
        if (scan.blockedReason === 'robots-unreachable') {
          return fail('robots.txt is unreachable (network error or 5xx), which RFC 9309 treats as disallow-all');
        }
        return fail(`robots.txt blocks the scan's user agent from fetching ${scan.robotsBlockedAt ?? scan.startUrl}`);
      }
      if (scan.robots.blocksEverything) return fail('robots.txt has Disallow: / under User-agent: *');
      return pass(scan.robots.found ? 'The scan\'s user agent can fetch the entry page' : 'No robots.txt, crawling is allowed by default');
    },
  },
  {
    id: 'disc.ai-crawler-policy',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 3,
    title: 'AI crawler policy is explicit',
    fix: 'For AI search engines to retrieve your pages, keep OAI-SearchBot (ChatGPT), Claude-SearchBot (Claude), PerplexityBot (Perplexity) and Applebot (Spotlight/Siri/Safari) crawlable; training-only GPTBot / ClaudeBot / Google-Extended / Applebot-Extended can be refused separately without affecting search visibility. OpenAI, Perplexity and Google state that robots.txt changes take effect in about 24 hours (Anthropic and Apple have not published a timeline).',
    evaluate({ scan }) {
      if (!scan.robots.found) return skip('No robots.txt, so all crawlers are allowed by default; declaring an AI policy is an optional choice');
      const named = scan.robots.aiCrawlers.filter((entry) => entry.status !== 'unmentioned');
      if (named.length === 0) {
        // A `Disallow: /` under `*` blocks every unnamed crawler too. That is a
        // site-wide block, reported by the robots rule; repeating it here would
        // count one cause twice and describe it as "allowed".
        if (scan.robots.blocksEverything) return skip('The * group in robots.txt rejects the whole site; fix the site-wide ban first, AI crawler policy is not scored separately');
        return warn('robots.txt does not name AI crawlers, so they all inherit the * group (entry paths are currently allowed); state it explicitly for auditability');
      }

      // What the site actually decides, per purpose. Blocking training crawlers
      // is a content decision that costs no search visibility; blocking the
      // search crawlers is what removes a site from AI answers. Judging both by
      // one "blocks AI" label would misread a deliberate policy as a defect.
      const deniedTraining = named.filter((entry) => entry.status === 'deny' && AI_CRAWLER_ROLE[entry.agent] === 'training');
      const allowedTraining = named.filter((entry) => entry.status === 'allow' && AI_CRAWLER_ROLE[entry.agent] === 'training');
      // Effective access, so a crawler the site never names still counts as
      // blocked when the `*` group denies the path.
      const searchEntries = scan.robots.aiCrawlers
        .filter((entry) => AI_CRAWLER_ROLE[entry.agent] === 'search')
        .map((entry) => ({ agent: entry.agent, blocked: entry.allowed === false }));
      const blockedSearch = searchEntries.filter((entry) => entry.blocked);
      const openSearch = searchEntries.filter((entry) => !entry.blocked);

      // User-triggered fetchers do not decide search inclusion, but the vendors
      // describe robots.txt differently for each of them (ignored, conditional,
      // or the documented opt-out), so the note is built per agent instead of
      // claiming one behavior for the whole class.
      const blockedFetchers = scan.robots.aiCrawlers
        .filter((entry) => AI_CRAWLER_ROLE[entry.agent] === 'fetcher' && entry.status === 'deny')
        .map((entry) => entry.agent);
      const fetcherNote = blockedFetchers.length > 0
        ? `; also blocked ${blockedFetchers.length} user-triggered fetchers: ${blockedFetchers
          .map((agent) => `${agent} (${AI_CRAWLER_BEHAVIOR[agent] ?? 'purpose defined by the vendor'})`)
          .join(', ')}`
        : '';

      // Crawlers whose operator publishes no purpose: reported, never assumed to
      // be training crawlers, because that is what the docs do not say.
      const blockedUnspecified = named
        .filter((entry) => entry.status === 'deny' && AI_CRAWLER_ROLE[entry.agent] === 'unspecified')
        .map((entry) => entry.agent);
      const unspecifiedNote = blockedUnspecified.length > 0
        ? `; also blocked ${blockedUnspecified.length} crawlers of unpublished purpose: ${blockedUnspecified
          .map((agent) => `${agent} (${AI_CRAWLER_BEHAVIOR[agent] ?? 'purpose not published'})`)
          .join(', ')}`
        : '';
      const extraNote = `${fetcherNote}${unspecifiedNote}`;

      if (blockedSearch.length === 0) {
        if (deniedTraining.length > 0) {
          return pass(`Refuses ${deniedTraining.length} training crawlers and keeps ${openSearch.length} search crawlers; this is the common "not for training, but discoverable" policy and does not affect AI search visibility${extraNote}`);
        }
        if (allowedTraining.length > 0) {
          return pass(`Allows ${allowedTraining.length} training crawlers and does not block search crawlers${extraNote}`);
        }
        return pass(`No search crawler is blocked (${openSearch.map((entry) => entry.agent).join(', ')})${extraNote}`);
      }

      if (openSearch.length > 0) {
        return warn(`Search crawlers partially blocked: ${blockedSearch.map((entry) => entry.agent).join(', ')}; ${openSearch.map((entry) => entry.agent).join(', ')} are still allowed, so AI search visibility depends on the ones that are let through${extraNote}`);
      }
      return fail(`All AI search crawlers are blocked (${blockedSearch.map((entry) => entry.agent).join(', ')}); the site will struggle to appear in ChatGPT / Claude / Perplexity / Apple search (OpenAI explicitly states that excluded sites do not appear in its search answers, and Anthropic says blocking may reduce visibility). If this block is deliberate you can keep it, but accept that the site will not appear in AI search${extraNote}`);
    },
  },
  {
    id: 'disc.googlebot-accessible',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 3,
    title: 'Googlebot can crawl',
    fix: 'Allow Googlebot and Googlebot-Image to crawl public pages in robots.txt; this is a prerequisite for Google Search (including its generative AI features).',
    evaluate({ scan }) {
      if (!scan.robots.found) return pass('No robots.txt, Googlebot is allowed by default');
      if (scan.robots.unreachable) return warn('robots.txt is unreachable, Googlebot crawling may pause');
      const access = scan.robots.googlebot ?? { allowed: true, imageAllowed: true };
      if (access.allowed === false) {
        // Apple documents that its crawler follows Googlebot rules when Applebot
        // is not named, so this one block also removes the site from Apple search.
        return fail('robots.txt explicitly disallows Googlebot; Applebot follows Googlebot rules when it is not declared separately, so search on Apple devices is affected too');
      }
      if (access.imageAllowed === false) return warn('Googlebot can crawl, but Googlebot-Image is disallowed');
      return pass('robots.txt allows Googlebot and Googlebot-Image');
    },
  },
  {
    id: 'disc.ai-crawler-reachability',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 2,
    title: 'AI search crawlers can actually fetch the page',
    fix: 'Being allowed in robots.txt is not the same as being able to fetch: Cloudflare "Block AI Scrapers", custom WAF rules or Bot Fight Mode return 403 or a challenge page at the edge. Check firewall logs and allow the search crawlers by their published IP ranges (openai.com/searchbot.json, perplexity.ai/perplexitybot.json, claude.com/crawling/bots.json).',
    evaluate({ scan }) {
      const probes = (scan.probes ?? []).filter((probe) => !probe.skipped);
      if (probes.length === 0) {
        return skip('No AI search crawler to probe: robots.txt refused them, or the edge probe was not enabled in this run');
      }
      // The probe comes from the auditor's IP, so a verdict is evidence of an
      // edge rule, not proof it applies to the crawler's own addresses.
      const caveat = ' (requested from the auditing machine\'s IP; real crawler IPs may be allowlisted separately, so confirm with firewall logs)';
      const reached = (probe) => (probe.status >= 200 && probe.status < 300)
        || (probe.redirect === 'same-origin' && probe.status >= 300 && probe.status < 400);
      // 401/403/404/451 are what UA-based blocks usually return; a 5xx only for
      // the bot UA (the audit UA got the page) is equally suspicious.
      const hard = probes.filter((probe) => probe.blocked || (probe.status >= 500 && probe.status !== 503));
      const challenged = probes.filter((probe) => probe.challenge && !hard.includes(probe));
      const throttled = probes.filter((probe) => probe.inconclusive && !hard.includes(probe));
      const unreached = probes.filter((probe) => !reached(probe)
        && !hard.includes(probe) && !challenged.includes(probe) && !throttled.includes(probe));
      if (hard.length > 0) {
        return fail(`robots.txt allows it, but no page was returned for requests with these user agents: ${hard.map((probe) => `${probe.agent} HTTP ${probe.status}`).join(', ')}${caveat}`);
      }
      if (challenged.length > 0) {
        return warn(`Requests with these user agents got a bot challenge page: ${challenged.map((probe) => probe.agent).join(', ')}${caveat}`);
      }
      if (throttled.length > 0) {
        return warn(`Requests with these user agents were rate-limited or temporarily unavailable (HTTP ${throttled.map((probe) => probe.status).join(', ')}), so the tool cannot tell whether this targets crawlers${caveat}`);
      }
      if (unreached.length > 0) {
        const detail = unreached.map((probe) => `${probe.agent} ${probe.status === 0 ? 'no response' : `HTTP ${probe.status}${probe.redirect === 'cross-origin' ? '(cross-origin redirect)' : ''}`}`).join(', ');
        return warn(`No entry page was returned for requests with these user agents: ${detail}${caveat}`);
      }
      return pass(`All ${probes.length} AI search crawler user agents can fetch the entry page`);
    },
  },
  {
    id: 'disc.soft-404',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'http-semantics',
    dimension: 'discoverability',
    weight: 2,
    title: 'Non-existent URLs return a real 404',
    fix: 'Make the server return 404/410 for non-existent paths instead of a 200 "not found" page, an SPA fallback or a redirect to the home page. Crawlers index a soft 404 as a real page, which wastes crawl budget and dilutes quality signals.',
    evaluate({ scan }) {
      const soft = scan.soft404 ?? {};
      if (soft.kind === 'blocked') return skip('robots.txt disallows probing non-existent paths');
      if (!soft.kind) return skip('The soft 404 probe was not run in this scan');
      if (soft.kind === 'missing') return pass(`The probe path returned HTTP ${soft.status}`);
      if (soft.kind === 'soft') return fail(`The non-existent path returned HTTP ${soft.status} but the content is a "not found" page: this is a soft 404 and crawlers treat it as a real page`);
      if (soft.kind === 'ok-looking') return warn(`The non-existent path returned HTTP ${soft.status} and looks like a normal page (common with SPA fallbacks); crawlers index it as a real page`);
      if (soft.kind === 'redirect') return warn('The non-existent path redirects, which may collapse every invalid URL onto the home page');
      return warn(`Probe failed (HTTP ${soft.status || 'no response'})`);
    },
  },
  {
    id: 'disc.host-consistency',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'site-identity',
    dimension: 'discoverability',
    weight: 2,
    title: 'canonical and sitemap use the production domain',
    fix: 'Only the production domain appears in canonical and sitemap. Preview/temporary deployments (*.vercel.app, *.pages.dev, *.netlify.app, localhost and so on) must be noindex and must not be referenced by canonical or sitemap; otherwise search engines credit the preview domain.',
    evaluate({ scan, pages }) {
      const siteHost = hostOf(scan.startUrl);
      if (!siteHost) return skip('The entry URL cannot be parsed');
      // A local or loopback audit legitimately serves canonical URLs from the
      // same throwaway host; domain consistency is not a meaningful question there.
      if (/^(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])$/.test(siteHost)) {
        return skip('The audit target is a local/loopback address, so production domain consistency does not apply');
      }
      const PREVIEW_HOST = /(^|\.)(vercel\.app|netlify\.app|pages\.dev|herokuapp\.com|web\.app|firebaseapp\.com|github\.io|surge\.sh|onrender\.com|ngrok(-free)?\.app|trycloudflare\.com)$|^(localhost|127\.0\.0\.1)$/i;
      const previewHits = [];
      const otherHosts = [];
      const check = (url, source) => {
        const host = hostOf(url);
        if (!host || host === siteHost) return;
        if (PREVIEW_HOST.test(host)) previewHits.push(`${source} ${host}`);
        else otherHosts.push(`${source} ${host}`);
      };
      for (const page of pages) {
        if (!page.facts) continue;
        if (page.facts.canonical) check(page.facts.canonical, 'canonical');
      }
      // `sitemap.urls` is same-origin by construction; foreign <loc>s are kept
      // separately precisely so this rule can see them.
      for (const url of scan.sitemap?.urls ?? []) check(url, 'sitemap');
      for (const url of scan.sitemap?.foreignUrls ?? []) check(url, 'sitemap');
      if (previewHits.length > 0) {
        return fail(`Preview/temporary domains appear in production declarations: ${[...new Set(previewHits)].slice(0, 4).join(', ')}; search engines may treat these URLs as production pages`);
      }
      if (otherHosts.length > 0) {
        return warn(`canonical or sitemap uses a domain different from the entry: ${[...new Set(otherHosts)].slice(0, 4).join(', ')}; keep it if the multi-domain setup is intentional, otherwise consolidate on one production domain`);
      }
      return pass('canonical and sitemap both point to the entry domain');
    },
  },
  {
    id: 'disc.sitemap-present',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'sitemap',
    dimension: 'discoverability',
    weight: 3,
    title: 'XML sitemap is available',
    fix: 'Publish /sitemap.xml (or a sitemap index), with every <url> using the final indexable URL, and declare it in robots.txt.',
    evaluate({ scan }) {
      if (scan.sitemap.found && scan.sitemap.valid) {
        return pass(`${scan.sitemap.urlCount} URLs (${scan.sitemap.url})`);
      }
      if (scan.sitemap.found) return warn(`sitemap is reachable but no valid URL was parsed (${scan.sitemap.url ?? 'unknown address'})`);
      return fail('No usable XML sitemap found (/sitemap.xml)');
    },
  },
  {
    id: 'disc.sitemap-declared',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'sitemap',
    dimension: 'discoverability',
    weight: 2,
    title: 'sitemap is declared',
    fix: 'Add Sitemap: <absolute URL> to robots.txt, or declare it in the home page <link rel="sitemap"> / Link response header.',
    evaluate({ scan, primary }) {
      if (scan.robots.sitemapDeclarations.length > 0) {
        return pass(`robots.txt declares ${count(scan.robots.sitemapDeclarations.length, 'sitemap')}`);
      }
      const viaHtml = primary?.facts?.alternateLinks.some((link) => link.rel.includes('sitemap'));
      const viaHeader = /rel\s*=\s*"?sitemap/i.test(primary?.headers?.link ?? '');
      if (viaHtml || viaHeader) return warn('The sitemap is declared only via HTML/Link header, not in robots.txt');
      return fail('The sitemap is not declared in robots.txt or on the page');
    },
  },
  {
    id: 'disc.sitemap-covers-pages',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'sitemap',
    dimension: 'discoverability',
    weight: 2,
    title: 'sitemap covers crawled pages',
    fix: 'List every indexable page exposed by internal links or navigation in the sitemap, and remove old URLs that now 404 or redirect.',
    evaluate({ scan, factsPages }) {
      if (!scan.sitemap.valid) return skip('No usable sitemap, coverage cannot be computed');
      if (scan.sitemap.urlsTruncated) return skip('The sitemap is too large, 2000 entries were sampled and coverage is unreliable');
      if (factsPages.length === 0) return fail('No HTML pages were crawled, coverage cannot be computed');
      const listed = new Set(scan.sitemap.urls.map((url) => trimSlash(url)));
      const covered = factsPages.filter((page) => listed.has(trimSlash(page.url))).length;
      const ratio = covered / factsPages.length;
      const evidence = `${covered}/${factsPages.length} crawled pages are in the sitemap`;
      if (ratio >= 0.8) return pass(evidence);
      if (ratio >= 0.5) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'disc.indexable',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'crawler-policy',
    dimension: 'discoverability',
    weight: 3,
    title: 'Entry page is indexable',
    fix: 'The entry page returns 200; remove noindex/nofollow from meta robots and X-Robots-Tag.',
    evaluate({ primary, scan }) {
      if (!primary) {
        if (scan.blockedByRobots) return fail('The entry page was skipped because of robots.txt and cannot be indexed');
        return fail('No HTML entry page was crawled');
      }
      if (primary.status !== 200) return fail(`Entry page HTTP ${primary.status}`);
      // `none` is the documented shorthand for `noindex, nofollow`; bot-scoped
      // header entries aimed at another crawler do not apply to Google.
      if (googleNoindex(googleDirectives(primary))) return fail('The entry page has a noindex directive (meta robots / googlebot meta / the X-Robots-Tag entry targeting Googlebot)');
      return pass('Entry page 200, no noindex directive');
    },
  },
  {
    id: 'disc.ai-preview-controls',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'ai-preview',
    dimension: 'discoverability',
    weight: 2,
    title: 'AI snippets are not blocked by display controls',
    fix: 'If you want content to enter AI Overviews / AI Mode, do not use nosnippet, max-snippet:0 or a page-wide data-nosnippet on body pages: Google only treats pages that are indexed and allowed to show a snippet as input for generative AI. Mark only the handful of genuinely sensitive passages with data-nosnippet; do not disable the whole page.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const directives = googleDirectives(primary);
      // noindex already fails disc.indexable; a page that cannot be indexed has a
      // more fundamental problem than its snippet length.
      if (googleNoindex(directives)) {
        return skip('The page itself is noindex (or none); fix indexing first, display controls are not scored separately');
      }
      const noSnippet = directives.includes('nosnippet');
      const maxZero = directives.some((directive) => /^max-snippet:0$/.test(directive));
      const blocked = [noSnippet ? 'nosnippet' : null, maxZero ? 'max-snippet:0' : null].filter(Boolean);
      if (blocked.length > 0) {
        return fail(`${blocked.join(' + ')}: the page explicitly asks for no snippet, so AI Overviews / AI Mode cannot use this body content as input (Google official guidance: the generative AI requirement is indexed and allowed to show a snippet)`);
      }
      const dataNoSnippet = primary.facts.dataNosnippetCount ?? 0;
      const coverage = primary.facts.dataNosnippetCoverage ?? 0;
      // Marking most of the body is a page-wide opt-out wearing a local tag, so
      // it is graded like nosnippet rather than as a note.
      if (coverage >= 0.5) {
        return fail(`About ${Math.round(coverage * 100)}% of the body is covered by data-nosnippet, which effectively opts the whole page out of AI snippets; mark only the genuinely sensitive passages locally`);
      }
      if (dataNoSnippet > 0) {
        return warn(`${dataNoSnippet} pieces of body content are marked data-nosnippet (about ${Math.round(coverage * 100)}% of the body), and these passages will not be quoted by AI snippets; protecting sensitive passages may be intentional and can stay, but do not use it to cover the main body`);
      }
      return pass('No nosnippet / max-snippet:0 / data-nosnippet');
    },
  },
  {
    id: 'disc.canonical',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'discoverability',
    weight: 2,
    title: 'canonical is self-referencing and absolute',
    fix: 'Output <link rel="canonical" href="https://production-domain/page-path"> on every page, exactly matching the current URL (including the trailing-slash policy).',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      if (!primary.facts.canonical) return warn('The entry page has no rel="canonical"; canonical is a hint for consolidating duplicate URLs, not a hard ranking requirement');
      if (trimSlash(primary.facts.canonical) === trimSlash(primary.url)) {
        return pass(`Self-referencing canonical: ${primary.facts.canonical}`);
      }
      return warn(`canonical points to another URL: ${primary.facts.canonical}`);
    },
  },
  {
    id: 'disc.internal-links',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'information-architecture',
    dimension: 'discoverability',
    weight: 3,
    title: 'Entry page has sufficient internal links',
    fix: 'Navigate from the entry page to core pages with real <a href> links (≥5 of them); avoid navigating only inside JavaScript.',
    evaluate({ primary, pages }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const targets = uniqueBy(primary.facts.internalLinks, (link) => trimSlash(link.href));
      const crawled = pages.filter((page) => page.depth > 0 && page.facts).length;
      if (targets.length >= 5 && crawled >= 1) return pass(`The entry page has ${targets.length} internal links, ${crawled} child pages crawled`);
      if (targets.length >= 3) return warn(`The entry page has only ${targets.length} internal links, ${crawled} child pages crawled`);
      return fail(`The entry page has only ${targets.length} usable internal links`);
    },
  },

  // ------------------------------------------------------------ Parsability
  {
    id: 'parse.title',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'parsability',
    weight: 3,
    title: '<title> length is appropriate',
    fix: 'Write a unique <title> for every page, 10–65 characters, including the topic term and the brand name.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const { title, titleLength } = primary.facts;
      if (titleLength === 0) return fail('The entry page has no <title>');
      if (titleLength >= 10 && titleLength <= 65) return pass(`"${title}" (${titleLength} characters)`);
      return warn(`"${title}" (${titleLength} characters, 10–65 recommended)`);
    },
  },
  {
    id: 'parse.meta-description',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'parsability',
    weight: 2,
    title: 'meta description is present and appropriate',
    fix: 'Output a 50–170 character <meta name="description"> for every page summarising the question that page answers.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const description = primary.facts.description;
      const length = [...description].length;
      if (length === 0) return fail('The entry page has no meta description');
      if (length >= 50 && length <= 170) return pass(`${length} characters`);
      return warn(`${length} characters, 50–170 recommended`);
    },
  },
  {
    id: 'parse.lang',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'parsability',
    weight: 1,
    title: '<html lang> is declared',
    fix: 'Declare lang on <html> (for example lang="zh-CN") to help retrieval and language matching.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      if (primary.facts.lang) return pass(`lang="${primary.facts.lang}"`);
      return fail('Missing <html lang>');
    },
  },
  {
    id: 'parse.h1',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'page-structure',
    dimension: 'parsability',
    weight: 2,
    title: 'A single non-empty main heading',
    fix: 'Keep one <h1> per page as the main heading and organise sections with <h2>/<h3>.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const headings = primary.facts.headings.filter((heading) => heading.level === 1 && heading.text.length >= 2);
      if (headings.length === 1) return pass(`“${headings[0].text}”`);
      if (headings.length === 0) return fail('The entry page has no non-empty <h1>');
      return warn(`The entry page has ${headings.length} <h1> elements, only one is recommended`);
    },
  },
  {
    id: 'parse.heading-order',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'page-structure',
    dimension: 'parsability',
    weight: 2,
    title: 'Heading levels are continuous',
    fix: 'Organise headings in h1 → h2 → h3 order; do not jump from h1 straight to h4, and give every section an h2.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const headings = primary.facts.headings;
      if (headings.length < 2) return fail(`The entry page has only ${headings.length} headings`);
      const levels = headings.map((heading) => heading.level);
      let skipped = null;
      for (let i = 1; i < levels.length; i += 1) {
        if (levels[i] - levels[i - 1] > 1) {
          skipped = `h${levels[i - 1]} → h${levels[i]}`;
          break;
        }
      }
      if (skipped) return warn(`Skipped heading level: ${skipped}`);
      if (!headings.some((heading) => heading.level === 2)) return warn('Missing <h2> second-level headings');
      return pass(`${headings.length} headings, levels continuous`);
    },
  },
  {
    id: 'parse.semantics',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'page-structure',
    dimension: 'parsability',
    weight: 2,
    title: 'Semantic body containers',
    fix: 'Wrap the body in <main> and standalone content in <article> instead of stacking non-semantic <div> elements.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      if (primary.facts.hasMain && primary.facts.hasArticle) return pass('Both <main> and <article> are present');
      if (primary.facts.hasMain || primary.facts.hasArticle) return pass(primary.facts.hasMain ? '<main> is present' : '<article> is present');
      return warn('Missing <main>/<article>; semantic HTML helps readability and accessibility, but Google explicitly states that perfect semantics are not required');
    },
  },
  {
    id: 'parse.raw-content',
    pillar: 'aeo',
    effort: 'architectural',
    rootCause: 'server-render',
    dimension: 'parsability',
    weight: 3,
    title: 'Body content is readable without JS',
    fix: 'Server-render or pre-render the body so that retrieval/citation pipelines which do not execute JavaScript can still read ≥600 characters; Googlebot can render JS, but many AI crawlers cannot.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const length = primary.facts.contentLength ?? primary.facts.textLength;
      if (length >= 600) return pass(`Raw HTML contains ${length} characters of body content`);
      if (length >= 250) return warn(`Raw HTML contains only ${length} characters of body content`);
      return fail(`Raw HTML contains only ${length} characters of body content; the content depends on JavaScript rendering`);
    },
  },
  {
    id: 'parse.pages-with-content',
    pillar: 'aeo',
    effort: 'architectural',
    rootCause: 'server-render',
    dimension: 'parsability',
    weight: 2,
    title: 'Crawled pages generally contain body content',
    fix: 'Make sure list and detail pages output their body content in the raw HTML instead of a loading skeleton only.',
    evaluate({ factsPages }) {
      if (factsPages.length === 0) return fail('No HTML pages were crawled');
      const substantial = factsPages.filter((page) => (page.facts.contentLength ?? page.facts.textLength) >= 600).length;
      const ratio = substantial / factsPages.length;
      const evidence = `${substantial}/${factsPages.length} pages have ≥600 characters of raw HTML`;
      if (ratio >= 0.6) return pass(evidence);
      if (ratio >= 0.3) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'parse.duplicate-metadata',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'metadata',
    dimension: 'parsability',
    weight: 2,
    title: 'Page titles and descriptions are not duplicated',
    fix: 'Write a unique <title> and meta description for every page; duplicate metadata makes it hard for retrieval systems to tell pages apart and also wastes crawl budget.',
    evaluate({ factsPages }) {
      if (factsPages.length < 2) return skip('Only one page, duplication cannot be assessed');
      const normalize = (value) => String(value ?? '').trim().toLowerCase().replace(/\s+/g, ' ');
      const duplicates = { titles: [], descriptions: [] };
      for (const key of ['title', 'description']) {
        const seen = new Map();
        for (const page of factsPages) {
          const value = normalize(page.facts[key]);
          if (!value) continue;
          if (seen.has(value)) duplicates[key === 'title' ? 'titles' : 'descriptions'].push(value);
          else seen.set(value, page.url);
        }
      }
      const count = duplicates.titles.length + duplicates.descriptions.length;
      const evidence = `${duplicates.titles.length} duplicate titles / ${duplicates.descriptions.length} duplicate descriptions`;
      if (count === 0) return pass('Titles and descriptions of crawled pages are all unique');
      if (count === 1) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'parse.image-alt',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'media',
    dimension: 'parsability',
    weight: 2,
    title: 'Image alt coverage',
    fix: 'Write descriptive alt text for all content images; use alt="" and role="presentation" for purely decorative images.',
    evaluate({ factsPages }) {
      const stats = imageStats(factsPages);
      if (stats.total === 0) return skip('No images used');
      const ratio = stats.withAlt / stats.total;
      const evidence = `${stats.withAlt}/${stats.total} images have alt text`;
      if (ratio >= 0.9) return pass(evidence);
      if (ratio >= 0.6) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'parse.jsonld-syntax',
    pillar: 'aeo',
    effort: 'trivial',
    rootCause: 'structured-data',
    dimension: 'parsability',
    weight: 2,
    title: 'JSON-LD syntax is valid',
    fix: 'Output application/ld+json with schema.org vocabulary, and check brackets and commas with a validator before publishing.',
    evaluate({ factsPages }) {
      const blocks = jsonLdBlocks(factsPages);
      if (blocks.length === 0) return warn('The page does not use JSON-LD; Google\'s generative AI features do not require structured data, but it helps with rich results and entity disambiguation');
      const broken = blocks.filter((entry) => !entry.block.ok);
      if (broken.length === 0) return pass(`${blocks.length} JSON-LD blocks all parse`);
      if (broken.length === blocks.length) return fail(`${blocks.length} JSON-LD blocks all failed to parse`);
      return warn(`${broken.length}/${blocks.length} JSON-LD blocks failed to parse`);
    },
  },
  {
    id: 'parse.link-text',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'information-architecture',
    dimension: 'parsability',
    weight: 1,
    title: 'Internal link anchor text is descriptive',
    fix: 'Replace "click here / learn more" with anchor text that describes the target, for example "GEO scoring methodology".',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const links = uniqueBy(primary.facts.internalLinks, (link) => trimSlash(link.href));
      if (links.length === 0) return skip('The entry page has no internal links');
      const descriptive = links.filter((link) => {
        const text = link.text.trim().toLowerCase();
        return text.length >= 2 && !GENERIC_LINK_TEXT.has(text) && !/^https?:\/\//.test(text);
      }).length;
      const ratio = descriptive / links.length;
      const evidence = `${descriptive}/${links.length} internal link anchors are descriptive`;
      if (ratio >= 0.7) return pass(evidence);
      if (ratio >= 0.4) return warn(evidence);
      return fail(evidence);
    },
  },

  // ------------------------------------------------------------ Citability
  {
    id: 'cite.qa-structure',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 3,
    title: 'Q&A structure',
    fix: 'Turn real user questions into h2/h3 headings and mark the question-answer pairs with FAQPage/HowTo structured data.',
    evaluate({ primary, factsPages }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const faq = factsPages.some((page) => page.facts.faqEntities.length > 0);
      const questions = primary.facts.questionHeadings.length;
      if (faq && questions >= 2) return pass(`FAQ/HowTo schema + ${questions} question headings`);
      if (faq || questions >= 2) return warn(faq ? 'FAQ schema present, but fewer than 2 question headings' : `${questions} question headings, but no FAQ schema (schema is optional)`);
      if (questions === 1) return warn('Only 1 question heading');
      return warn('No Q&A structure; this is a readability suggestion, since Google does not require splitting content into Q&A for AI');
    },
  },
  {
    id: 'cite.summary',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 2,
    title: 'Summary / TL;DR block',
    fix: 'Add a 2–4 sentence summary at the start of the body (class="summary" or TL;DR) so that citing systems can take it directly.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      if (primary.facts.hasTldr || primary.facts.hasSummaryBlock) return pass('A summary block is present');
      return warn('No summary or TL;DR block; this is a readability suggestion, not a Google ranking requirement');
    },
  },
  {
    id: 'cite.numeric-evidence',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 3,
    title: 'Verifiable numeric evidence',
    fix: 'Add concrete numbers with units (percentages, durations, sample sizes, version numbers, dates) instead of adjectives alone.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const count = primary.facts.numericFacts;
      if (count >= 5) return pass(`${count} numbers with units`);
      if (count >= 2) return warn(`Only ${count} numbers with units`);
      return fail(`Only ${count} numbers with units`);
    },
  },
  {
    id: 'cite.authority-sources',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 2,
    title: 'Cite authoritative sources',
    fix: 'Link primary sources (standards documents, official documentation, papers, government/education sites) at key claims, and keep the links reachable.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const sources = uniqueBy(primary.facts.outboundAuthoritative, (link) => new URL(link.href).hostname);
      if (sources.length >= 2) return pass(`${sources.length} authoritative external links (${sources.map((link) => new URL(link.href).hostname).join(', ')})`);
      if (sources.length === 1) return warn('Only 1 authoritative external link');
      return fail('No external links to authoritative sources');
    },
  },
  {
    id: 'cite.freshness',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'citability',
    weight: 3,
    title: 'Content freshness is determinable',
    fix: 'Output datePublished/dateModified (JSON-LD or <time datetime>) and show the "last updated" date in the body.',
    evaluate({ primary, nowMs }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const dates = parsedDates(primary.facts);
      if (dates.length === 0) return fail('No publication or update date is declared');
      const newest = dates[0];
      const age = monthsAgo(newest.time, nowMs);
      const evidence = `Newest date ${newest.value} (about ${age} months ago)`;
      if (age <= 18) return pass(evidence);
      if (age <= 36) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'cite.author',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'citability',
    weight: 2,
    title: 'Author byline is identifiable',
    fix: 'Provide the author name, bio and profile page on the page and in Article schema; anonymous content is hard to cite.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const names = [
        ...(primary.facts.authorNames ?? []),
        ...(primary.facts.metasAuthor ? [primary.facts.metasAuthor] : []),
        ...(primary.facts.bylines ?? []),
      ].filter(Boolean);
      if (names.length > 0) return pass(`Author signals: ${names.slice(0, 3).join(' / ')}`);
      return fail('No author or byline information');
    },
  },
  {
    id: 'cite.anchors',
    pillar: 'aeo',
    effort: 'trivial',
    rootCause: 'page-structure',
    dimension: 'citability',
    weight: 2,
    title: 'Sections are anchor-quotable',
    fix: 'Give every h2/h3 a semantic id (for example id="geo-score") so that a specific section can be cited.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const headings = primary.facts.headings.filter((heading) => heading.level >= 2);
      if (headings.length < 3) return fail(`Only ${headings.length} second-level or deeper headings`);
      const withId = headings.filter((heading) => heading.id).length;
      const ratio = withId / headings.length;
      const evidence = `The entry page has ${withId}/${headings.length} section headings with ids`;
      if (ratio >= 0.5) return pass(evidence);
      if (ratio >= 0.25) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'cite.structure',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 3,
    title: 'Structured layout and short paragraphs',
    fix: 'Use tables and ordered lists for comparisons and steps, and keep paragraphs within 120 words so models can excerpt them.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const { tables, lists } = primary.facts.counts;
      const paragraphs = primary.facts.paragraphs;
      const avgWords = paragraphs.length > 0
        ? Math.round(paragraphs.reduce((sum, paragraph) => sum + paragraph.words, 0) / paragraphs.length)
        : 0;
      const structured = tables >= 1 || lists >= 2;
      const shortParagraphs = paragraphs.length > 0 && avgWords <= 120;
      const evidence = `${count(tables, 'table')} / ${count(lists, 'list')}, average paragraph ${count(avgWords, 'word')}`;
      if (structured && shortParagraphs) return pass(evidence);
      if (structured || shortParagraphs) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'cite.snippet-ready',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 3,
    title: 'Section answers are directly quotable',
    fix: 'Follow every h2 with a 30–140 word direct answer, then expand on the details; avoid building up context before stating the conclusion.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const count = primary.facts.snippetBlockCount;
      if (count >= 2) return pass(`${count} sections meet the "heading + 30–140 word answer" pattern`);
      if (count === 1) return warn('Only 1 section is written self-containedly');
      return skip('There are no "heading + direct answer" sections; Google explicitly states that it does not require content to be split for AI, this item is only a quotability reference');
    },
  },

  // ------------------------------------------------------------ Entity and trust
  {
    id: 'trust.https',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'transport',
    dimension: 'trust',
    weight: 3,
    title: 'Site-wide HTTPS',
    fix: 'Enable HTTPS, 301 redirect HTTP to HTTPS, and send the Strict-Transport-Security (HSTS) header.',
    evaluate({ scan }) {
      let protocol;
      try {
        protocol = new URL(scan.origin).protocol;
      } catch {
        protocol = '';
      }
      if (protocol === 'https:') return pass(scan.origin);
      return fail(`The entry page is served over ${protocol || 'an unknown protocol'}; HTTPS is not enabled`);
    },
  },
  {
    id: 'trust.org-schema',
    pillar: 'aeo',
    effort: 'trivial',
    rootCause: 'structured-data',
    dimension: 'trust',
    weight: 3,
    title: 'Organisation entity schema',
    fix: 'Declare name, url, logo and sameAs with Organization/LocalBusiness JSON-LD to help entity disambiguation and rich results; Google states that generative AI does not require special schema.',
    evaluate({ factsPages }) {
      const entities = orgEntities(factsPages);
      if (entities.length === 0) return warn('No Organization/Person structured data; this helps rich results and entity disambiguation, but it is not a prerequisite for AI features');
      const complete = entities.find(({ entity }) => entity.name && (entity.url || entity.logo));
      if (complete) return pass(`Entity: ${complete.entity.name}`);
      return warn(`${entities.length} entity declarations are missing name/url/logo`);
    },
  },
  {
    id: 'trust.contact',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'site-identity',
    dimension: 'trust',
    weight: 2,
    title: 'Contact details are findable',
    fix: 'Provide a /contact page, a mailto: address or a schema contactPoint, and keep the details consistent with the entity registration.',
    evaluate({ pages, factsPages }) {
      // The CJK alternatives here and in the about/privacy matchers are
      // functional, not leftover copy: they recognise the URL paths Chinese-
      // language sites actually use. Removing them would silently stop
      // detecting /about, /contact and /privacy on those sites.
      const contactPage = linkMatching(pages.filter((page) => page.facts), /^\/(?:contact|contact-us|about\/contact|联系|联系我们)/i);
      const contactPoint = factsPages.some((page) => page.facts.orgEntities.some((entity) => entity.contactPoint));
      const direct = factsPages.some((page) => page.facts.contactLinks.length > 0);
      if (contactPage || contactPoint || direct) {
        const via = contactPage ? `contact page: ${contactPage.link.href}` : contactPoint ? 'schema contactPoint' : 'mailto/tel links';
        return pass(via);
      }
      return fail('No contact page, contactPoint or mailto/tel link found');
    },
  },
  {
    id: 'trust.about',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'site-identity',
    dimension: 'trust',
    weight: 2,
    title: 'About page verifies identity',
    fix: 'Provide an /about page stating the team, the legal entity, the location and contact details.',
    evaluate({ pages }) {
      const match = linkMatching(pages.filter((page) => page.facts), /^\/(?:about|about-us|company|关于|关于我们)/i);
      if (!match) return fail('The entry page has no about link');
      const crawled = pages.find((page) => page.facts && trimSlash(page.url) === trimSlash(match.link.href))
        ?? pages.find((page) => page.facts && /^\/(?:about|about-us|company|关于|关于我们)/i.test(page.path));
      if (!crawled) return warn(`The about link exists but was not crawled: ${match.link.href}`);
      const aboutLength = crawled.facts.contentLength ?? crawled.facts.textLength;
      if (aboutLength >= 300) return pass(`about page ${aboutLength} characters`);
      return warn(`about page body is only ${aboutLength} characters`);
    },
  },
  {
    id: 'trust.security-headers',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'transport',
    dimension: 'trust',
    weight: 2,
    title: 'Basic security headers',
    fix: 'Configure at least HSTS (HTTPS), Content-Security-Policy, X-Content-Type-Options: nosniff and Referrer-Policy.',
    evaluate({ primary, scan }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const headers = primary.headers;
      const https = (() => {
        try {
          return new URL(scan.origin).protocol === 'https:';
        } catch {
          return false;
        }
      })();
      const present = [];
      if (https && headers['strict-transport-security']) present.push('HSTS');
      if (headers['content-security-policy']) present.push('CSP');
      if (/nosniff/i.test(headers['x-content-type-options'] ?? '')) present.push('X-Content-Type-Options');
      if (headers['referrer-policy']) present.push('Referrer-Policy');
      const evidence = present.length > 0 ? `Configured: ${present.join(', ')}` : 'All four basic security headers are missing';
      if (present.length >= 2) return pass(evidence);
      if (present.length === 1) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'trust.privacy',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'site-identity',
    dimension: 'trust',
    weight: 1,
    title: 'Privacy policy is reachable',
    fix: 'Add a privacy policy page and link it from the footer, explaining data use and contact details.',
    evaluate({ pages, scan }) {
      const match = linkMatching(pages.filter((page) => page.facts), /\/(?:privacy|privacy-policy|legal\/privacy|隐私)/i);
      if (match) return pass(match.link.href);

      // A labelled footer link that goes nowhere is worse than no link: it
      // claims a policy exists. Distinguish the dead-link case from the case
      // where a policy page is simply absent. `links` is used rather than
      // `internalLinks` because `href="#"` is filtered out of the latter.
      const labelled = pages
        .filter((page) => page.facts)
        .flatMap((page) => page.facts.links)
        .find((link) => /privacy|隐私政策/i.test(link.text ?? ''));
      if (labelled) {
        if (labelled.hashOnly) {
          return fail(`There is a "${String(labelled.text).slice(0, 24)}" link, but its href is # (a dead link) and clicking it opens no page`);
        }
        const target = pathnameOf(labelled.href) || '/';
        return fail(`There is a "${String(labelled.text).slice(0, 24)}" link, but it points to ${target} (not a standalone privacy policy page)`);
      }
      return fail('No privacy policy link');
    },
  },
  {
    id: 'trust.sameas',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'site-identity',
    dimension: 'trust',
    weight: 2,
    title: 'External identity endorsement',
    fix: 'List official GitHub, LinkedIn, X, Wikidata and similar profiles in Organization sameAs or <link rel="me">.',
    evaluate({ factsPages }) {
      const sameAs = [...new Set(factsPages.flatMap((page) => page.facts.sameAs))];
      const relMe = [...new Set(factsPages.flatMap((page) => page.facts.relMe))];
      const total = sameAs.length + relMe.length;
      if (total >= 2) return pass(`${sameAs.length} sameAs + ${relMe.length} rel=me`);
      if (total === 1) return warn('Only 1 external identity link');
      return fail('No sameAs or rel=me external identity links');
    },
  },

  // ------------------------------------------------------ Entity graph (JSON-LD)
  {
    id: 'trust.entity-id-single',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'entity-graph',
    dimension: 'trust',
    weight: 2,
    title: 'One entity has only one canonical @id',
    fix: 'Keep a single absolute @id for the same entity (Organization or Person) across the site, for example https://example.com/#organization; other pages reference it with {"@id": "..."} rather than declaring a different @id, otherwise search engines see two entities that are each incomplete.',
    evaluate({ factsPages }) {
      const entities = declaredEntities(factsPages);
      if (entities.length === 0) return skip('No Organization/Person entity declaration');
      const byName = idsByEntityName(entities);
      if (byName.size === 0) return fail('The entity declaration has no absolute @id and cannot form an entity graph');
      const split = [...byName.values()].filter((entry) => entry.ids.size > 1);
      if (split.length > 0) {
        return fail(split.map((entry) => `"${entry.name}" has ${entry.ids.size} different @ids: ${[...entry.ids].join(', ')}`).join('; '));
      }
      return pass(`${count(byName.size, 'entity', 'entities')} each ${byName.size === 1 ? 'has' : 'have'} only one @id`);
    },
  },
  {
    id: 'trust.entity-type-clash',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'entity-graph',
    dimension: 'trust',
    weight: 2,
    title: '@id does not carry mutually exclusive entity types',
    fix: 'Organization and Person must use different @ids (for example #organization and #person). Sharing one @id between company and person makes search engines collapse the two entities into one, and the founder disappears from the graph.',
    evaluate({ factsPages }) {
      const entities = declaredEntities(factsPages);
      const byId = kindsById(entities);
      if (byId.size === 0) return skip('No entity declaration with an absolute @id');
      const clash = [...byId].filter(([, kinds]) => kinds.size > 1);
      if (clash.length > 0) {
        return fail(clash.map(([id, kinds]) => `${id} is declared as both ${[...kinds].join(' and ')}`).join('; '));
      }
      return pass(`${count(byId.size, '@id')} each ${byId.size === 1 ? 'maps' : 'map'} to only one entity type`);
    },
  },
  {
    id: 'trust.sameas-hygiene',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'entity-graph',
    dimension: 'trust',
    weight: 2,
    title: 'sameAs lists entity profiles only',
    fix: 'sameAs should list only authoritative profile pages that are "you or your company" (LinkedIn, GitHub account, X, Wikidata, Crunchbase…). Paper DOIs, PyPI/npm packages and GitHub repositories are works and belong in ScholarlyArticle / SoftwareSourceCode / Dataset nodes, with author or creator pointing at the entity @id.',
    evaluate({ factsPages }) {
      const urls = [...new Set(factsPages.flatMap((page) => page.facts.sameAs))];
      if (urls.length === 0) return skip('No sameAs declaration');
      const works = urls
        .map((url) => ({ url, ...classifySameAs(url) }))
        .filter((entry) => entry.kind === 'work');
      if (works.length > 0) {
        return fail(`${works.length} sameAs entries point to works rather than entities: ${works.map((entry) => `${entry.url} (${entry.label})`).join(', ')}`);
      }
      const profiles = urls.filter((url) => classifySameAs(url).kind === 'profile').length;
      return pass(`${urls.length} sameAs entries have no work links${profiles > 0 ? `, of which ${profiles} are authoritative profiles` : ''}`);
    },
  },
  {
    id: 'trust.entity-name-visible',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'entity-graph',
    dimension: 'trust',
    weight: 1,
    title: 'Entity names are visible on the page',
    fix: 'Make the name in JSON-LD match the brand name shown on the page, and make sure the brand name appears in the title, H1 or first paragraph. The most common cause is a schema copied from another site that declares an entity name that does not exist on the page at all.',
    evaluate({ factsPages }) {
      const entities = declaredEntities(factsPages).filter((entry) => entry.name && entry.name.length > 1);
      if (entities.length === 0) return skip('No entity declaration with a name');
      const seen = new Set();
      const missing = [];
      for (const entry of entities) {
        const key = `${entry.name}|${entry.page.facts.url}`;
        if (seen.has(key)) continue;
        seen.add(key);
        if (!nameVisibleOnPage(entry.name, entry.page)) missing.push({ name: entry.name, url: entry.page.facts.url });
      }
      if (missing.length === 0) return pass(`${seen.size} entity names all appear in the page body`);
      return warn(`${missing.length} entity names cannot be found on the declaring page: ${missing.map((entry) => `"${entry.name}" (${entry.url})`).join(', ')}`);
    },
  },

  {
    id: 'trust.entity-id-resolves',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'entity-graph',
    dimension: 'trust',
    weight: 2,
    title: 'Internal @id references resolve to entity nodes',
    fix: 'A {"@id": "…"} in JSON-LD must point to a node that really exists in the site graph. Dangling publisher/founder references stop search engines from linking the author, publisher or parent company to the entity; either declare that node or switch to an inline object.',
    evaluate({ factsPages }) {
      const refs = idReferences(factsPages);
      if (refs.length === 0) return skip('No internal @id references');
      const dangling = danglingIdReferences(factsPages);
      if (dangling.length > 0) {
        const list = [...new Set(dangling.map((ref) => `${ref.id} (${ref.key})`))].slice(0, 4).join(', ');
        return fail(`${dangling.length} @id references have no matching node: ${list}`);
      }
      return pass(`${refs.length} internal @id references all resolve`);
    },
  },
  {
    id: 'seo.viewport',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'parsability',
    weight: 2,
    title: 'Mobile viewport is declared',
    fix: 'Output <meta name="viewport" content="width=device-width, initial-scale=1"> in <head>; without it mobile devices render at desktop width.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const viewport = primary.facts.metaViewport ?? '';
      if (!viewport) return fail('Missing meta viewport');
      if (/width\s*=\s*device-width/i.test(viewport)) return pass(viewport.slice(0, 80));
      return warn(`viewport does not use device-width: ${viewport.slice(0, 80)}`);
    },
  },
  {
    id: 'seo.image-dimensions',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'media',
    dimension: 'parsability',
    weight: 2,
    title: 'Images declare width and height',
    fix: 'Add width/height to <img> or use aspect-ratio to avoid layout shift while loading (CLS).',
    evaluate({ factsPages }) {
      const stats = imageStats(factsPages);
      if (stats.total === 0) return skip('No images used');
      let withDimensions = 0;
      for (const page of factsPages) {
        for (const image of page.facts.images) if (image.hasDimensions) withDimensions += 1;
      }
      const ratio = withDimensions / stats.total;
      const evidence = `${withDimensions}/${stats.total} images declare width and height (all crawled pages)`;
      if (ratio >= 0.8) return pass(evidence);
      if (ratio >= 0.4) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'seo.image-lazy',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'media',
    dimension: 'parsability',
    weight: 1,
    title: 'Lazy loading below the fold',
    fix: 'Add loading="lazy" to images below the fold but not to above-the-fold images, to avoid delaying Largest Contentful Paint (LCP).',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const images = primary.facts.images ?? [];
      if (images.length === 0) return skip('The entry page has no images');
      const lazy = images.filter((image) => image.lazy).length;
      if (lazy > 0) return pass(`${lazy}/${images.length} images use loading="lazy"`);
      if (images.length <= 2) return skip(`The entry page has only ${count(images.length, 'image')}, so lazy loading adds little`);
      return warn(`None of the ${images.length} images use loading="lazy"`);
    },
  },
  {
    id: 'seo.url-structure',
    pillar: 'seo',
    effort: 'architectural',
    rootCause: 'information-architecture',
    dimension: 'discoverability',
    weight: 2,
    title: 'URL structure is readable',
    fix: 'Use short paths with semantic words; avoid uppercase, underscores, overly long query strings and deep nesting (more than 4 levels).',
    evaluate({ pages }) {
      const html = pages.filter((page) => page.facts);
      if (html.length === 0) return fail('No HTML pages were crawled');
      const problems = [];
      for (const page of html) {
        const path = page.path ?? '/';
        const depth = path.split('/').filter(Boolean).length;
        if (depth > 4) problems.push(`${path} (${depth} levels)`);
        else if (/[A-Z]/.test(path)) problems.push(`${path} (contains uppercase)`);
        else if (/_/.test(path)) problems.push(`${path} (contains underscores)`);
        else if ((page.facts.url ?? '').length > 120) problems.push(`${path} (too long)`);
      }
      if (problems.length === 0) return pass(`${count(html.length, 'page')} ${html.length === 1 ? 'has' : 'have'} clear path structure`);
      if (problems.length <= Math.ceil(html.length / 2)) return warn(`${problems.length} page paths can be improved: ${problems.slice(0, 3).join(', ')}`);
      return fail(`${problems.length}/${html.length} page paths can be improved`);
    },
  },
  {
    id: 'seo.hreflang',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'internationalisation',
    dimension: 'discoverability',
    weight: 1,
    title: 'Multilingual hreflang',
    fix: 'If the site has multiple language versions, mark them as reciprocal with <link rel="alternate" hreflang="...">; single-language sites can ignore this.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      if (primary.facts.hreflangs.length > 0) {
        return pass(`${primary.facts.hreflangs.length} hreflang entries: ${primary.facts.hreflangs.slice(0, 5).join(', ')}`);
      }
      return skip('No hreflang declared; single-language sites do not need it');
    },
  },
  {
    id: 'aeo.answer-first',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 3,
    title: 'Give a direct answer at the start of the body',
    fix: 'Follow the first h1 with a 2–4 sentence direct answer, then expand on the explanation; voice assistants and snippet surfaces rely more on a self-contained opening paragraph.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const sections = primary.facts.sections ?? [];
      // Bylines and kickers are short paragraphs before the real answer; skip
      // them and judge the first substantial paragraph near the top instead.
      const candidates = sections
        .slice(0, 3)
        .flatMap((section) => section.paragraphs)
        .filter((text) => text.length > 0);
      const first = candidates.find((text) => text.length >= 25);
      if (!first) {
        const longest = candidates.sort((a, b) => b.length - a.length)[0] ?? '';
        return fail(`The opening has no paragraph usable as an answer (longest ${longest.length} characters)`);
      }
      if (first.length >= 60) return pass(`Opening paragraph ${first.length} characters: ${first.slice(0, 60)}…`);
      return warn(`The opening paragraph is only ${first.length} characters, expand it into a 2–4 sentence direct answer`);
    },
  },
  {
    id: 'aeo.question-density',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 2,
    title: 'Question-style heading coverage',
    fix: 'Use real user questions as h2/h3 ("how do I…", "why does…", "does it…"), one question per section.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const headings = primary.facts.headings.filter((heading) => heading.level >= 2);
      if (headings.length === 0) return fail('The entry page has no second-level headings');
      const questions = primary.facts.questionHeadings.length;
      const ratio = questions / headings.length;
      const evidence = `The entry page has ${questions}/${headings.length} second-level headings that are questions`;
      if (questions >= 3 && ratio >= 0.25) return pass(evidence);
      if (questions >= 1) return warn(evidence);
      return fail(evidence);
    },
  },
  {
    id: 'aeo.definition-list',
    pillar: 'aeo',
    effort: 'moderate',
    rootCause: 'content-shape',
    dimension: 'citability',
    weight: 1,
    title: 'Terms and key points are extractable',
    fix: 'Use <dl>/<table>/<ul> for definitions, comparisons and steps; plain paragraph stacks are hard for answer engines to extract as entries.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const { tables, lists, definitionLists } = primary.facts.counts;
      const total = tables + lists + definitionLists;
      if (total >= 3) return pass(`${count(tables, 'table')} / ${count(lists, 'list')} / ${count(definitionLists, 'definition list')}`);
      if (total >= 1) return warn(`Only ${total} structured lists or tables`);
      return fail('No lists, tables or definition lists');
    },
  },

  {
    id: 'seo.schema-fields',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'structured-data',
    dimension: 'parsability',
    weight: 3,
    title: 'Structured data fields are complete',
    fix: 'Fill in the required properties defined by schema.org: Article needs headline/author/datePublished, Product needs name and offers, Organization needs name and url.',
    evaluate({ factsPages }) {
      const result = checkSchemaCompleteness(factsPages);
      if (result.summary.total === 0) return skip('The page has no structured data with @type');
      const broken = result.entities.filter((entity) => entity.missingRequired.length > 0);
      if (broken.length === 0) {
        return pass(`${result.summary.total} entities have all required fields`);
      }
      const examples = broken.slice(0, 3).map((entity) => `${entity.type} is missing ${entity.missingRequired.join('/')}`);
      const evidence = `${broken.length}/${result.summary.total} entities are missing required fields: ${examples.join('; ')}`;
      return broken.length === result.summary.total ? fail(evidence) : warn(evidence);
    },
  },
  {
    id: 'seo.schema-matches-page-type',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'structured-data',
    dimension: 'parsability',
    weight: 2,
    title: 'Page type matches structured data',
    fix: 'Output Article/BlogPosting for content pages, Product for product pages and FAQPage for Q&A pages; types that do not match the content are ignored.',
    evaluate({ scan, factsPages }) {
      const signals = checkPageTypeSchema(scan, factsPages);
      if (signals.length === 0) return skip('The page type could not be inferred from the URL or content');
      const missing = signals.filter((signal) => !signal.present);
      if (missing.length === 0) {
        return pass(signals.map((signal) => `${signal.pageType}✓`).join(' '));
      }
      // Inference, not proof: report as partial rather than a hard failure.
      return warn(`Suspected ${missing.map((signal) => signal.pageType).join('/')} pages are missing the matching type (${missing.map((signal) => signal.expected.join(' or ')).join('; ')})`);
    },
  },
  {
    id: 'geo.agent-tools',
    pillar: 'geo',
    effort: 'architectural',
    rootCause: 'agent-integration',
    dimension: 'manifest',
    weight: 2,
    title: 'Optional: WebMCP agent tool declarations',
    fix: 'Optional capability: if you want agents to call site features directly, add toolname/tooldescription to <form> (W3C WebMCP draft); ordinary content sites do not need it.',
    evaluate({ factsPages }) {
      const forms = factsPages.flatMap((page) => page.facts.webmcpForms ?? []);
      if (forms.length === 0) return skip('The page has no forms and no WebMCP declaration; this is an optional capability');
      const named = forms.filter((form) => form.toolname && form.tooldescription);
      if (named.length > 0 && named.length === forms.length) return pass(`${named.length} forms declare a WebMCP tool`);
      if (named.length > 0) return warn(`Of ${forms.length} forms, ${forms.length - named.length} are missing toolname or tooldescription`);
      // Plain search/filter forms are not agent tools; absence is not a defect.
      return skip(`${forms.length} ordinary forms do not declare WebMCP; this is an optional capability, content sites do not need it`);
    },
  },

  // ---------------------------------------------------------- Machine manifest
  {
    id: 'manifest.llms-txt',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'machine-manifest',
    dimension: 'manifest',
    weight: 2,
    title: 'llms.txt (optional, not required by Google)',
    fix: 'Optional: if you need to serve agents/tools outside Google, you can publish llms.txt (# title + ## sections + Markdown links). Google Search explicitly does not use llms.txt, so do not treat it as a Google ranking lever.',
    evaluate({ scan }) {
      if (scan.llms.found && scan.llms.valid) return pass(`HTTP 200, ${scan.llms.sectionCount} sections / ${scan.llms.linkCount} links`);
      if (scan.llms.found) return warn('llms.txt exists but the structure is invalid (missing # title or Markdown links)');
      if (scan.llms.blockedByRobots) return skip('robots.txt blocks llms.txt; Google does not use it, and whether non-Google agents can read it depends on their policy');
      return skip('No llms.txt provided; Google Search does not use it, this check only evaluates it when one is provided');
    },
  },
  {
    id: 'manifest.llms-structure',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'machine-manifest',
    dimension: 'manifest',
    weight: 1,
    title: 'llms.txt structure is complete (optional)',
    fix: 'If you provide llms.txt, include at least 2 ## sections and 3 Markdown links to body content. Note: Google Search does not use this file.',
    evaluate({ scan }) {
      if (!scan.llms.found) return skip('No llms.txt, structure cannot be assessed');
      const { sectionCount, linkCount, contentType } = scan.llms;
      const h1Count = scan.llms.h1Count ?? 0;
      const byteSize = Number(scan.llms.byteSize);
      const issues = [];
      if (sectionCount < 2 || linkCount < 3) {
        issues.push(`Only ${sectionCount} sections / ${linkCount} links (2 sections and 3 links recommended as a starting point)`);
      }
      // The proposal does not set a size budget; agents read the whole file in
      // one context pass, so an unfiltered sitemap dump is a defect in practice.
      if (Number.isFinite(byteSize) && byteSize > 15 * 1024) {
        const shown = scan.llms.truncated ? `≥${Math.round(byteSize / 1024)}` : `${Math.round(byteSize / 1024)}`;
        issues.push(`The file is ${shown} KB, above the 15 KB practical limit (mostly a sitemap dump)`);
      }
      if (h1Count > 1) issues.push(`${h1Count} level-one headings (there should be only one)`);
      if (contentType && !/text\/(plain|markdown)/i.test(contentType)) issues.push(`Content-Type is ${contentType}, LLM clients expect text/plain or text/markdown`);
      const sizeLabel = Number.isFinite(byteSize) ? `${Math.round(byteSize / 1024)} KB` : 'Size unknown';
      if (issues.length === 0) return pass(`${sectionCount} sections / ${linkCount} links / ${sizeLabel}`);
      return warn(`llms.txt structure problems: ${issues.join('; ')}`);
    },
  },
  {
    id: 'manifest.structured-breadth',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'structured-data',
    dimension: 'manifest',
    weight: 2,
    title: 'schema.org type coverage (rich results)',
    fix: 'Output schema by page type (Organization/WebSite, Article, FAQPage, BreadcrumbList) for rich results and entity disambiguation. Google explicitly states that generative AI does not require special schema.',
    evaluate({ factsPages }) {
      const types = new Set(factsPages.flatMap((page) => page.facts.jsonLdTypes));
      if (types.size >= 3) return pass(`${types.size} types: ${[...types].slice(0, 6).join(', ')}`);
      if (types.size === 2) return warn(`Only 2 types: ${[...types].join(', ')}`);
      if (types.size === 1) return warn(`Only 1 type: ${[...types][0]}`);
      return skip('No schema.org types; structured data is optional and not a prerequisite for AI features');
    },
  },
  {
    id: 'manifest.og-cards',
    pillar: 'seo',
    effort: 'trivial',
    rootCause: 'metadata',
    dimension: 'manifest',
    weight: 1,
    title: 'OpenGraph / share cards',
    fix: 'Output og:title, og:description, og:image (1200×630) and og:url for every page.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const meta = primary.facts.meta;
      const present = ['og:title', 'og:description', 'og:image'].filter((key) => meta[key]);
      if (present.length === 3) return pass('og:title / og:description / og:image are all present');
      if (present.length > 0) return warn(`Missing ${['og:title', 'og:description', 'og:image'].filter((key) => !meta[key]).join(', ')}`);
      return skip('No OpenGraph tags; this affects social share previews, not Google AI visibility');
    },
  },
  {
    id: 'manifest.feed',
    pillar: 'seo',
    effort: 'moderate',
    rootCause: 'machine-manifest',
    dimension: 'manifest',
    weight: 1,
    title: 'Content feed (optional)',
    fix: 'Publish an RSS/Atom feed and expose it with <link rel="alternate" type="application/rss+xml">; it serves subscription and distribution but is not a Google AI requirement.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const feed = primary.facts.alternateLinks.find((link) => ['application/rss+xml', 'application/atom+xml', 'application/feed+json'].includes(link.type)
        || /(?:^|\/)(?:feed|rss|atom)(?:\.xml)?$/i.test(link.href));
      if (feed) return pass(feed.href);
      return skip('No discoverable feed; this is a distribution channel suggestion, not an AI visibility requirement');
    },
  },
  {
    id: 'manifest.link-hints',
    pillar: 'geo',
    effort: 'moderate',
    rootCause: 'machine-manifest',
    dimension: 'manifest',
    weight: 1,
    title: 'HTTP Link / Markdown entry hints (optional)',
    fix: 'Optional: add Link: </llms.txt>; rel="llms" to response headers, or provide a text/markdown alternate. Google Search does not use these hints.',
    evaluate({ primary }) {
      if (!primary) return fail('No HTML entry page was crawled');
      const header = primary.headers.link ?? '';
      const markdown = primary.facts.alternateLinks.some((link) => link.type === 'text/markdown' || /\.md$/i.test(link.href));
      const llmsHeader = /rel\s*=\s*"?llms/i.test(header);
      if (llmsHeader || markdown) return pass(llmsHeader ? 'Link: rel="llms"' : 'Markdown alternate link');
      return skip('No rel="llms" or text/markdown hint; Google Search does not use them');
    },
  },
  {
    id: 'manifest.entity-id',
    pillar: 'geo',
    effort: 'trivial',
    rootCause: 'structured-data',
    dimension: 'manifest',
    weight: 1,
    title: 'Stable entity @id',
    fix: 'Assign a stable @id to Organization/WebSite (for example https://example.com/#organization) and reuse the same @id on every page.',
    evaluate({ factsPages }) {
      const entities = orgEntities(factsPages);
      if (entities.length === 0) return skip('No entity declaration; stable @id is only evaluated when an entity exists');
      const withId = entities.find(({ entity }) => typeof entity['@id'] === 'string' && /^https?:\/\//i.test(entity['@id']));
      if (withId) return pass(withId.entity['@id']);
      return warn('The entity is missing an absolute @id');
    },
  },
];