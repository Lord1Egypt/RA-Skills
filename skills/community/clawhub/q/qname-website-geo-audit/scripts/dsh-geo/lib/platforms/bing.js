/**
 * Bing / Copilot profile.
 *
 * Separate from the Core score: these checks reflect Bing's own documentation
 * and do not change the site's Core visibility score.
 *
 * Sources (retrieved 2026-12-12):
 * - Bing Webmaster Guidelines
 *   https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a
 * - Robots meta tags and attributes Bing supports
 *   https://www.bing.com/webmasters/help/robots-meta-tags-and-attributes-that-bing-supports-5198d240
 * - Sitemaps in AI-powered search
 *   https://blogs.bing.com/webmaster/July-2025/Keep-Content-Discoverable-with-Sitemaps-in-AI-Powered-Search
 * - AI Performance report (first-party citation data, webmasters only)
 *   https://www.bing.com/webmasters/help/add-and-verify-site-12184f8b?topicid=9f8e7d6c
 * - New AI Preferences: AI Training and AI Grounding replace NoArchive/NoCache
 *   https://www.bing.com/webmasters/help/new-ai-preferences-2t1cc16d
 *   https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/
 */
import { directivesFor } from '../directives.js';

export const BING_PROFILE = {
  id: 'bing',
  title: 'Bing / Copilot',
  sources: [
    'https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a',
    'https://www.bing.com/webmasters/help/robots-meta-tags-and-attributes-that-bing-supports-5198d240',
    'https://blogs.bing.com/webmaster/July-2025/Keep-Content-Discoverable-with-Sitemaps-in-AI-Powered-Search',
    'https://www.bing.com/webmasters/help/add-and-verify-site-12184f8b?topicid=9f8e7d6c',
    'https://www.bing.com/webmasters/help/new-ai-preferences-2t1cc16d',
  ],
  limitation: 'Copilot / Bing AI answer citation data lives in the AI Performance report in Bing Webmaster Tools (public beta, 2026-02); this tool does not access that report. This profile only checks that Bingbot can crawl, the robots declaration, page-level cache/display directives and the structured-data basics; it does not represent citation results.',
  rules: [
    {
      id: 'bing.bingbot-access',
      weight: 4,
      title: 'Bingbot can crawl',
      fix: 'Allow Bingbot to crawl public pages in robots.txt; both Bing Search and Copilot grounding depend on it.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; Bingbot allowed by default' };
        if (scan.robots.unreachable) return { status: 'warn', evidence: 'robots.txt is unreachable; Bingbot crawling may be affected' };
        const access = scan.robots.bingbot ?? { allowed: true, previewAllowed: true };
        if (access.allowed === false) return { status: 'fail', evidence: 'robots.txt explicitly disallows Bingbot' };
        if (access.previewAllowed === false) return { status: 'warn', evidence: 'Bingbot can crawl, but BingPreview is disallowed' };
        return { status: 'pass', evidence: 'robots.txt allows Bingbot' };
      },
    },
    {
      id: 'bing.bingbot-directives',
      weight: 2,
      title: 'Page-level bingbot directives do not block public pages by mistake',
      fix: 'Avoid noindex in a meta name="bingbot" tag or X-Robots-Tag on public pages; use nosnippet only for content that truly should not appear in snippets.',
      evaluate({ factsPages }) {
        if (factsPages.length === 0) return { status: 'fail', evidence: 'No HTML pages crawled' };
        const blocked = [];
        const nosnippet = [];
        for (const page of factsPages) {
          const directives = directivesFor(page, 'bingbot');
          if (directives.includes('noindex') || directives.includes('none')) {
            blocked.push(page.path);
          } else if (directives.includes('nosnippet') || directives.some((directive) => /^max-snippet:0$/.test(directive))) {
            nosnippet.push(page.path);
          }
        }
        if (blocked.length > 0) return { status: 'fail', evidence: `bingbot noindex: ${blocked.slice(0, 3).join(', ')}` };
        if (nosnippet.length > 0) return { status: 'warn', evidence: `bingbot nosnippet: ${nosnippet.slice(0, 3).join(', ')}` };
        return { status: 'pass', evidence: 'No Bingbot noindex/nosnippet directives' };
      },
    },
    {
      id: 'bing.copilot-links',
      weight: 2,
      title: 'Pages can be linked in Copilot answers',
      fix: 'Bing documents noarchive as "Do not link in Chat and Copilot" and nocache as showing only URL, snippet and title. If Copilot citations matter, remove noarchive/nocache from public pages. Microsoft replaces both for AI training/grounding from 2027-02-01: to keep a grounding restriction, publish a page-level AI Grounding preference and record a temporary preference in Bing Webmaster Tools before 2027-03-01.',
      evaluate({ factsPages }) {
        if (factsPages.length === 0) return { status: 'skip', evidence: 'No HTML pages crawled' };
        const nocache = [];
        const noarchive = [];
        for (const page of factsPages) {
          const directives = directivesFor(page, 'bingbot');
          // Bing documents that a page carrying both is treated as NOCACHE, so
          // the weaker verdict wins before the stricter one is reported.
          if (directives.includes('nocache')) nocache.push(page.path);
          else if (directives.includes('noarchive')) noarchive.push(page.path);
        }
        const listed = (pages) => pages.slice(0, 3).join(', ');
        if (nocache.length > 0) {
          return { status: 'warn', evidence: `nocache on ${listed(nocache)}: Bing displays only URL, snippet and title in Chat or Copilot` };
        }
        if (noarchive.length > 0) {
          return { status: 'fail', evidence: `noarchive on ${listed(noarchive)}: Bing documents this as "Do not link in Chat and Copilot"` };
        }
        return { status: 'pass', evidence: 'No noarchive/nocache directive applies to Bingbot' };
      },
    },
    {
      id: 'bing.sitemap',
      weight: 2,
      title: 'XML sitemap available for Bing',
      fix: 'Publish and declare /sitemap.xml; Bing continues to support the Sitemap protocol, and it remains a basic discovery signal for AI search.',
      evaluate({ scan }) {
        if (scan.sitemap.valid) return { status: 'pass', evidence: `${scan.sitemap.urlCount} URLs` };
        if (scan.sitemap.found) return { status: 'warn', evidence: 'Sitemap is reachable but has no valid URLs' };
        return { status: 'fail', evidence: 'No usable XML sitemap found' };
      },
    },
    {
      id: 'bing.webmaster-verification',
      weight: 1,
      title: 'Bing Webmaster verification tag',
      fix: 'Add <meta name="msvalidate.01" content="..."> to the home page for Bing Webmaster Tools site verification and IndexNow management.',
      evaluate({ primary }) {
        if (!primary) return { status: 'fail', evidence: 'No HTML entry page crawled' };
        if (primary.facts.meta['msvalidate.01']) return { status: 'pass', evidence: 'msvalidate.01 verification meta present' };
        return { status: 'skip', evidence: 'msvalidate.01 not provided; it is an optional webmaster platform verification tag' };
      },
    },
    {
      id: 'bing.snippet-controls',
      weight: 1,
      title: 'Uses snippet controls supported by Bing',
      fix: 'To control snippet display for part of a page, use the Bing-supported data-nosnippet attribute rather than noindex on the whole page.',
      evaluate({ factsPages }) {
        const pages = factsPages.filter((page) => (page.facts.dataNosnippetCount ?? 0) > 0);
        if (pages.length > 0) return { status: 'pass', evidence: `${pages.length} ${pages.length === 1 ? 'page uses' : 'pages use'} data-nosnippet` };
        return { status: 'skip', evidence: 'data-nosnippet not used; only needed for partial snippet control' };
      },
    },
  ],
};