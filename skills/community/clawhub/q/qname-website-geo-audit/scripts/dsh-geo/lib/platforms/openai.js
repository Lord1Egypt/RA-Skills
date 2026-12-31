/**
 * OpenAI Search profile.
 *
 * OpenAI documents two independently controlled crawlers, and the distinction
 * is the whole point of this profile: a site may allow `OAI-SearchBot` (used to
 * surface pages in search results) while disallowing `GPTBot` (used for model
 * training). Treating them as one "AI crawler" hides that choice.
 *
 * Sources (retrieved 2026-11-29):
 * - Overview of OpenAI crawlers
 *   https://developers.openai.com/api/docs/bots
 *
 * Scope discipline: OpenAI publishes which crawlers exist and how to control
 * them with robots.txt. It does not publish how ChatGPT chooses which pages to
 * cite, so no rule here claims to model citation ranking.
 */
export const OPENAI_PROFILE = {
  id: 'openai',
  title: 'OpenAI / ChatGPT',
  limitation: 'OpenAI has published only crawler identities and the robots controls; it has not published how ChatGPT selects pages to cite. This profile only checks crawlability and control declarations (ChatGPT-User is user-triggered access and does not determine search indexing).',
  sources: ['https://developers.openai.com/api/docs/bots'],
  rules: [
    {
      id: 'openai.searchbot-access',
      weight: 4,
      title: 'OAI-SearchBot can crawl',
      fix: 'If you want to appear in ChatGPT search results, allow OAI-SearchBot in robots.txt; it is a separate crawler for search use and is unrelated to GPTBot, which is used for training.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; OAI-SearchBot allowed by default' };
        if (scan.robots.unreachable) return { status: 'warn', evidence: 'robots.txt is unreachable; crawl status unknown' };
        const access = scan.robots.crawlers?.['OAI-SearchBot'];
        if (!access) return { status: 'skip', evidence: 'This scan did not record OAI-SearchBot status' };
        if (!access.allowed) return { status: 'fail', evidence: 'robots.txt disallows OAI-SearchBot; ChatGPT search cannot crawl' };
        if (!access.named) return { status: 'warn', evidence: 'OAI-SearchBot is not named; allowed under the * rule' };
        return { status: 'pass', evidence: 'robots.txt explicitly allows OAI-SearchBot' };
      },
    },
    {
      id: 'openai.searchbot-vs-training',
      weight: 2,
      title: 'Search and training crawlers declared separately',
      fix: 'List OAI-SearchBot and GPTBot separately in robots.txt: the first decides whether you can be found in search, the second whether your content is used for training; conflating them blocks one of them unintentionally.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'warn', evidence: 'No robots.txt; both crawlers rely on the default allow' };
        const search = scan.robots.crawlers?.['OAI-SearchBot'];
        const training = scan.robots.crawlers?.GPTBot;
        if (!search || !training) return { status: 'skip', evidence: 'This scan did not record complete crawler status' };
        if (search.named && training.named) {
          return { status: 'pass', evidence: `OAI-SearchBot=${search.allowed ? 'allow' : 'deny'} / GPTBot=${training.allowed ? 'allow' : 'deny'}; both are named` };
        }
        if (search.named || training.named) {
          const missing = search.named ? 'GPTBot' : 'OAI-SearchBot';
          return { status: 'warn', evidence: `Only one is declared; ${missing} relies on the * rule` };
        }
        return { status: 'warn', evidence: 'Neither crawler is named; search and training policies cannot be distinguished' };
      },
    },
    {
      id: 'openai.no-accidental-block',
      weight: 3,
      title: 'Training policy does not block search crawling by mistake',
      fix: 'Blocking only GPTBot does not affect search. But blocking both, or blocking through User-agent: *, also removes the site from ChatGPT search. Set them separately as needed.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; no targeted blocking' };
        const search = scan.robots.crawlers?.['OAI-SearchBot'];
        const training = scan.robots.crawlers?.GPTBot;
        if (!search || !training) return { status: 'skip', evidence: 'This scan did not record complete crawler status' };
        if (search.allowed && !training.allowed) {
          return { status: 'pass', evidence: 'Only GPTBot is disallowed and OAI-SearchBot can still crawl (a common and reasonable setup)' };
        }
        if (!search.allowed && !training.allowed) {
          return { status: 'fail', evidence: 'Both crawlers are disallowed; the site will not appear in ChatGPT search' };
        }
        if (!search.allowed && training.allowed) {
          return { status: 'warn', evidence: 'OAI-SearchBot is disallowed but GPTBot is allowed: search visibility is refused while training use of the content is permitted' };
        }
        return { status: 'pass', evidence: 'Both crawlers can crawl' };
      },
    },
    {
      id: 'openai.content-reachable',
      weight: 2,
      title: 'Raw HTML contains readable body content',
      fix: 'Ensure body content appears in server-rendered HTML; pages that rely only on client-side rendering are unreadable to crawlers that do not execute scripts.',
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
