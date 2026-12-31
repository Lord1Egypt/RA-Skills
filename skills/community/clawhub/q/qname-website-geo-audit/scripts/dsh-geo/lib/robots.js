/**
 * Minimal, deterministic robots.txt handling (RFC 9309 semantics).
 *
 * Only what an audit needs: group parsing, UA selection, longest-match path
 * rules, Allow-over-Disallow ties, crawl-delay, sitemap declarations, and a
 * per-crawler verdict for the AI agents a GEO audit cares about.
 */

export const AI_CRAWLERS = [
  'gptbot',
  'oai-searchbot',
  'chatgpt-user',
  'claudebot',
  'claude-searchbot',
  'claude-user',
  'anthropic-ai',
  'perplexitybot',
  'perplexity-user',
  'google-extended',
  'applebot',
  'applebot-extended',
  'ccbot',
  'bytespider',
];

/**
 * What each crawler is for, per the vendor's own documentation.
 *
 * The distinction is the whole point of an AI crawler policy: blocking the
 * crawlers that collect training data is a deliberate content decision that
 * costs nothing in search visibility, while blocking the ones that build the
 * answer index removes the site from AI search. Collapsing both into "blocks AI"
 * misreads a thoughtful policy as a mistake.
 *
 * - `search` — builds a search index that users (and AI answers) retrieve from.
 *   Blocking it is what keeps a site out of those results.
 *   OpenAI: OAI-SearchBot (openai.com/searchbot) — blocked sites "will not be
 *   shown in ChatGPT search answers, though can still appear as navigational
 *   links". Anthropic: Claude-SearchBot (support.claude.com/en/articles/8896518)
 *   — "may reduce your site's visibility and accuracy in user search results".
 *   Perplexity: PerplexityBot (docs.perplexity.ai/docs/resources/perplexity-crawlers)
 *   — the docs only "recommend allowing" it. Apple: Applebot — its data powers
 *   Spotlight, Siri and Safari search (support.apple.com/en-us/119829).
 * - `training` — collects content for model training. Blocking it is a content
 *   decision with no search consequence.
 *   GPTBot, ClaudeBot, Applebot-Extended. Google-Extended is not a crawler but a
 *   product token covering training *and* grounding for generative AI outside
 *   Search; it does not affect AI Overviews or Search ranking.
 * - `fetcher` — fetches a page because a user asked about it; it does not decide
 *   search inclusion. Vendor behavior differs and is quoted per agent in
 *   `AI_CRAWLER_BEHAVIOR`; blocking a fetcher is reported as a note, never as a
 *   search-visibility defect.
 * - `unspecified` — the operator does not publish a purpose (CCBot, ByteSpider)
 *   or no longer documents the token (`anthropic-ai`). Reported separately so
 *   the UI never asserts a documented role that does not exist.
 *
 * Google's AI Overviews and AI Mode are gated by ordinary Search eligibility,
 * snippet controls and a Search Console setting — not by Google-Extended. See
 * developers.google.com/search/docs/fundamentals/ai-optimization-guide.
 */
export const AI_CRAWLER_ROLE = {
  gptbot: 'training',
  claudebot: 'training',
  'applebot-extended': 'training',
  'google-extended': 'training',
  'oai-searchbot': 'search',
  'claude-searchbot': 'search',
  perplexitybot: 'search',
  applebot: 'search',
  'chatgpt-user': 'fetcher',
  'claude-user': 'fetcher',
  'perplexity-user': 'fetcher',
  // Purpose undocumented by the operator, or token no longer documented.
  ccbot: 'unspecified',
  bytespider: 'unspecified',
  'anthropic-ai': 'unspecified',
};

/**
 * Per-agent behavior, quoted from the vendor docs, for fetchers and tokens
 * whose effect is easy to misstate.
 *
 * robots.txt behaves differently across these agents: it is ignored by
 * Perplexity-User, conditionally inapplicable to ChatGPT-User, and the
 * documented opt-out for Claude-User. One blanket sentence would be wrong for
 * at least one of them, so each note is used verbatim in the evidence.
 */
export const AI_CRAWLER_BEHAVIOR = {
  'chatgpt-user': 'User-initiated; the vendor says robots.txt rules may not apply',
  'claude-user': 'Follows robots.txt, and the vendor documents Disallow as the opt-out; blocking it may reduce visibility in user-initiated search',
  'perplexity-user': 'The vendor says it usually ignores robots.txt, so Disallow has limited effect',
  'google-extended': 'Product token, not a crawler; it governs training and grounding outside Google Search, and does not affect Google Search or AI Overviews',
  'applebot-extended': 'Product token, not a crawler; it only decides how Apple uses content Applebot has already fetched, and does not affect search indexing',
  'anthropic-ai': 'Anthropic no longer lists this token in its documentation; classified by its historical use only',
  ccbot: 'Common Crawl has not disclosed whether its data is used for model training',
  bytespider: 'ByteDance has not disclosed what this crawler is used for',
};

/**
 * @param {string} text robots.txt body.
 * @returns {{groups: Array<{agents: string[], rules: Array<{allow: boolean, path: string}>, crawlDelay: number|null}>, sitemaps: string[], hasRules: boolean}}
 */
export function parseRobots(text) {
  const groups = [];
  const sitemaps = [];
  let current = null;
  let seenDirective = false;

  for (const rawLine of String(text ?? '').split(/\r?\n/)) {
    const line = rawLine.replace(/#.*$/, '').trim();
    if (!line) continue;
    const separator = line.indexOf(':');
    if (separator === -1) continue;
    const field = line.slice(0, separator).trim().toLowerCase();
    const value = line.slice(separator + 1).trim();

    if (field === 'user-agent') {
      if (!current || seenDirective) {
        current = { agents: [], rules: [], crawlDelay: null };
        groups.push(current);
        seenDirective = false;
      }
      current.agents.push(value.toLowerCase());
      continue;
    }

    if (field === 'sitemap') {
      if (value) sitemaps.push(value);
      continue;
    }

    if (field === 'allow' || field === 'disallow') {
      if (!current) {
        current = { agents: ['*'], rules: [], crawlDelay: null };
        groups.push(current);
      }
      seenDirective = true;
      if (value) current.rules.push({ allow: field === 'allow', path: value });
      continue;
    }

    if (field === 'crawl-delay') {
      if (!current) continue;
      seenDirective = true;
      const delay = Number(value);
      if (Number.isFinite(delay) && delay >= 0) current.crawlDelay = delay;
    }
  }

  return {
    groups,
    sitemaps,
    hasRules: groups.some((group) => group.rules.length > 0),
  };
}

function uaTokens(userAgent) {
  return String(userAgent ?? '')
    .toLowerCase()
    .split(/[\s/()]+/)
    .filter(Boolean);
}

function selectGroups(robots, userAgent) {
  const tokens = uaTokens(userAgent);
  const matches = (agent) => tokens.some((token) => token === agent || token.startsWith(`${agent}/`));
  let bestLength = -1;
  const matched = [];
  for (const group of robots.groups) {
    for (const agent of group.agents) {
      if (agent === '*') continue;
      if (matches(agent) && agent.length > bestLength) {
        bestLength = agent.length;
        matched.length = 0;
        matched.push(group);
      } else if (matches(agent) && agent.length === bestLength && !matched.includes(group)) {
        matched.push(group);
      }
    }
  }
  if (matched.length > 0) return matched;
  return robots.groups.filter((group) => group.agents.includes('*'));
}

function ruleMatches(pattern, path) {
  if (!pattern) return false;
  const anchored = pattern.endsWith('$');
  const body = anchored ? pattern.slice(0, -1) : pattern;
  const expression = body.replace(/[.+^${}()|[\]\\?]/g, '\\$&').replace(/\*/g, '.*');
  try {
    return new RegExp(`^${expression}${anchored ? '$' : ''}`).test(path);
  } catch {
    return false;
  }
}

function requestPath(url) {
  try {
    const parsed = new URL(url);
    return `${parsed.pathname}${parsed.search}`;
  } catch {
    return String(url ?? '/').startsWith('/') ? String(url) : `/${String(url ?? '')}`;
  }
}

/**
 * Whether `userAgent` may fetch `url` under this robots file.
 * @param {ReturnType<typeof parseRobots>} robots
 * @param {string} url
 * @param {string} userAgent
 */
export function isAllowed(robots, url, userAgent) {
  const groups = selectGroups(robots, userAgent);
  if (groups.length === 0) return true;
  const path = requestPath(url);
  let best = null;
  for (const group of groups) {
    for (const rule of group.rules) {
      if (!ruleMatches(rule.path, path)) continue;
      const length = rule.path.length;
      if (!best || length > best.length || (length === best.length && rule.allow && !best.allow)) {
        best = { allow: rule.allow, length };
      }
    }
  }
  return best ? best.allow : true;
}

/**
 * Crawl delay in milliseconds for this UA (largest declared value wins).
 * @param {ReturnType<typeof parseRobots>} robots
 * @param {string} userAgent
 */
export function crawlDelayMs(robots, userAgent) {
  const groups = selectGroups(robots, userAgent);
  let seconds = 0;
  for (const group of groups) {
    if (typeof group.crawlDelay === 'number') seconds = Math.max(seconds, group.crawlDelay);
  }
  return Math.round(seconds * 1000);
}

/**
 * What each major AI crawler is told. `unmentioned` means no group names it,
 * so the `*` group (or no rules at all) decides.
 * @param {ReturnType<typeof parseRobots>} robots
 * @param {string} [path]
 */
export function aiCrawlerPolicy(robots, path = '/') {
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return AI_CRAWLERS.map((agent) => {
    const named = robots.groups.some((group) => group.agents.includes(agent));
    // Effective access, not just a named group: a crawler the site never names
    // inherits the `*` group, which may be a blanket `Disallow: /`. Reading
    // only the named groups would report those crawlers as reachable.
    const allowed = isAllowed(robots, normalized, agent);
    const status = !named ? 'unmentioned' : allowed ? 'allow' : 'deny';
    return { agent, named, allowed, status };
  });
}

/**
 * Googlebot access at the site root, plus the image crawler's root access.
 * @param {ReturnType<typeof parseRobots>} robots
 */
export function googlebotAccess(robots) {
  return {
    allowed: isAllowed(robots, '/', 'Googlebot'),
    imageAllowed: isAllowed(robots, '/', 'Googlebot-Image'),
  };
}

/**
 * Bingbot access at the site root.
 * @param {ReturnType<typeof parseRobots>} robots
 */
export function bingbotAccess(robots) {
  return {
    allowed: isAllowed(robots, '/', 'Bingbot'),
    previewAllowed: isAllowed(robots, '/', 'BingPreview'),
  };
}

/**
 * Baidu crawler access at the site root.
 *
 * Baidu documents a single `Baiduspider` user agent for PC and mobile, plus
 * `Baiduspider-render` for its renderer. Both are checked at `/` because the
 * audit's own entry page is what must stay reachable.
 * @param {ReturnType<typeof parseRobots>} robots
 */
export function baiduspiderAccess(robots) {
  return {
    allowed: isAllowed(robots, '/', 'Baiduspider'),
    renderAllowed: isAllowed(robots, '/', 'Baiduspider-render'),
  };
}

/**
 * Access for a named crawler, distinguishing "named in robots.txt" from
 * "falls back to the * group". The distinction matters for AI crawlers: a site
 * that blocks one model's crawler is making a deliberate choice, while a site
 * that never mentions it is relying on the default.
 * @param {ReturnType<typeof parseRobots>} robots
 * @param {string} userAgent - Crawler product token, e.g. `OAI-SearchBot`.
 * @param {string} [path] - Path to test; defaults to the site root.
 */
export function crawlerAccess(robots, userAgent, path = '/') {
  const agent = String(userAgent).toLowerCase();
  const named = robots.groups.some((group) => group.agents.includes(agent));
  return {
    named,
    allowed: isAllowed(robots, path, userAgent),
  };
}

/**
 * True when the file forbids the whole site to everyone.
 * @param {ReturnType<typeof parseRobots>} robots
 */
export function blocksEverything(robots) {
  return !isAllowed(robots, '/', '*');
}