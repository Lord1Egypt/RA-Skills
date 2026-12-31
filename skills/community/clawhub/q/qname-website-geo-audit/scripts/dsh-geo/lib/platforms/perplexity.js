/**
 * Perplexity profile.
 *
 * Perplexity documents separate crawlers for indexing and for user-triggered
 * fetches. `PerplexityBot` builds the search index; `Perplexity-User` visits a
 * page because a person asked about it. Blocking only the second changes what
 * happens during a live answer without removing the site from the index.
 *
 * Sources (retrieved 2026-11-29):
 * - Perplexity crawlers
 *   https://docs.perplexity.ai/docs/resources/perplexity-crawlers
 *
 * Scope discipline: Perplexity publishes crawler identity and robots handling.
 * It does not publish a citation ranking formula, so no rule here models one.
 */
export const PERPLEXITY_PROFILE = {
  id: 'perplexity',
  title: 'Perplexity',
  limitation: 'Perplexity has published crawler identities and its robots compliance rules; it has not published its citation ranking formula. This profile only checks crawl reachability and control declarations (Perplexity\'s official documentation states that Perplexity-User generally does not follow robots.txt, so Disallow has little effect on it).',
  sources: [
    'https://docs.perplexity.ai/docs/resources/perplexity-crawlers',
    'https://www.perplexity.ai/help-center/en/articles/10354969-how-does-perplexity-follow-robots-txt',
  ],
  rules: [
    {
      id: 'perplexity.bot-access',
      weight: 4,
      title: 'PerplexityBot can crawl',
      fix: 'To be retrieved by Perplexity, allow PerplexityBot in robots.txt; it builds the search index.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; PerplexityBot allowed by default' };
        if (scan.robots.unreachable) return { status: 'warn', evidence: 'robots.txt is unreachable; crawl status unknown' };
        const access = scan.robots.crawlers?.PerplexityBot;
        if (!access) return { status: 'skip', evidence: 'This scan did not record PerplexityBot status' };
        if (!access.allowed) return { status: 'fail', evidence: 'robots.txt disallows PerplexityBot; the site cannot enter its index' };
        if (!access.named) return { status: 'warn', evidence: 'PerplexityBot is not named; allowed under the * rule' };
        return { status: 'pass', evidence: 'robots.txt explicitly allows PerplexityBot' };
      },
    },
    {
      id: 'perplexity.user-crawler',
      weight: 2,
      title: 'Perplexity-User is not blocked by mistake',
      fix: 'Perplexity-User is used only for real-time fetching when a user asks a question. Disallowing it alone does not remove already indexed content, but live answers can no longer see the current version of the page.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; Perplexity-User allowed by default' };
        const access = scan.robots.crawlers?.['Perplexity-User'];
        if (!access) return { status: 'skip', evidence: 'This scan did not record Perplexity-User status' };
        if (!access.allowed) return { status: 'warn', evidence: 'Perplexity-User is disallowed; real-time fetching when a user asks will fail' };
        if (!access.named) return { status: 'pass', evidence: 'Not named; allowed under the * rule' };
        return { status: 'pass', evidence: 'robots.txt explicitly allows Perplexity-User' };
      },
    },
    {
      id: 'perplexity.index-vs-fetch',
      weight: 2,
      title: 'Index and real-time fetch policies are consistent',
      fix: 'Check whether the configuration of the two Perplexity crawlers matches your intent: blocking only Perplexity-User keeps the index, while blocking both removes you from Perplexity entirely.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'skip', evidence: 'No robots.txt; both rely on default rules' };
        const index = scan.robots.crawlers?.PerplexityBot;
        const user = scan.robots.crawlers?.['Perplexity-User'];
        if (!index || !user) return { status: 'skip', evidence: 'This scan did not record complete crawler status' };
        if (index.allowed && user.allowed) return { status: 'pass', evidence: 'Index and real-time fetching are both allowed' };
        if (index.allowed && !user.allowed) {
          return { status: 'pass', evidence: 'Index kept, real-time fetching limited (a deliberate trade-off)' };
        }
        if (!index.allowed && user.allowed) {
          return { status: 'warn', evidence: 'Index disallowed but real-time fetching allowed: citations can only come from real-time access, and reliability depends on page availability' };
        }
        return { status: 'fail', evidence: 'Both crawlers are disallowed; the site will not appear in Perplexity results' };
      },
    },
    {
      id: 'perplexity.content-reachable',
      weight: 2,
      title: 'Raw HTML contains readable body content',
      fix: 'Ensure body content appears in server-rendered HTML; real-time fetching does not guarantee full script execution either.',
      evaluate({ primary }) {
        if (!primary) return { status: 'fail', evidence: 'No HTML entry page crawled' };
        const length = primary.facts.contentLength ?? primary.facts.textLength;
        if (length >= 600) return { status: 'pass', evidence: `Raw HTML contains ${length} characters of body content` };
        if (length >= 250) return { status: 'warn', evidence: `Raw HTML contains only ${length} characters of body content` };
        return { status: 'fail', evidence: `Raw HTML contains only ${length} characters of body content; body content depends on script rendering` };
      },
    },
  ],
};
