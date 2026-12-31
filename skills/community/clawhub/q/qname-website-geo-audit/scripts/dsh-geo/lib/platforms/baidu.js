/**
 * Baidu Search profile.
 *
 * Separate from the Core score: nothing here changes a site's Core total.
 *
 * Scope discipline: only what Baidu documents publicly for its search and
 * webmaster platform is checked. Baidu has not published how ERNIE Bot /
 * Baidu AI Search choose which pages to cite, so no rule here claims to model
 * that. The profile's `limitation` states this and the UI shows it.
 *
 * Sources (retrieved 2026-11-29), cited under their original Chinese titles:
 * - Baidu Search Engine Optimisation Guide 2.0 (百度搜索引擎优化指南 2.0)
 *   https://ziyuan.baidu.com/college/articleinfo?id=193
 * - Baidu Mobile Search Site-Building White Paper (百度移动搜索建站优化白皮书)
 *   https://ziyuan.baidu.com/college/articleinfo?id=2315
 * - Baidu Search Resource Platform: standard inclusion / sitemap / active push
 *   (百度搜索资源平台：普通收录 / sitemap / 主动推送说明)
 *   https://ziyuan.baidu.com/college/videoinfo?id=3159
 */
export const BAIDU_PROFILE = {
  id: 'baidu',
  title: 'Baidu Search',
  limitation: 'Baidu has not published the criteria by which ERNIE Bot / Baidu AI Search selects sources to cite. This profile only checks Baidu\'s published search crawl and submission requirements; it does not represent Baidu AI\'s citation results.',
  sources: [
    'https://ziyuan.baidu.com/college/articleinfo?id=193',
    'https://ziyuan.baidu.com/college/articleinfo?id=2315',
    'https://ziyuan.baidu.com/college/videoinfo?id=3159',
  ],
  rules: [
    {
      id: 'baidu.baiduspider-access',
      weight: 4,
      title: 'Baiduspider can crawl',
      fix: 'Allow Baiduspider to crawl public pages in robots.txt; Baidu uses this user agent for both desktop and mobile, so blocking it keeps the site out of the index.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'pass', evidence: 'No robots.txt; Baiduspider allowed by default' };
        if (scan.robots.unreachable) return { status: 'warn', evidence: 'robots.txt is unreachable; Baiduspider crawling may be blocked' };
        const access = scan.robots.baiduspider ?? { allowed: true, renderAllowed: true };
        if (access.allowed === false) return { status: 'fail', evidence: 'robots.txt explicitly disallows Baiduspider' };
        if (access.renderAllowed === false) return { status: 'warn', evidence: 'Baiduspider can crawl, but Baiduspider-render is disallowed' };
        return { status: 'pass', evidence: 'robots.txt allows Baiduspider' };
      },
    },
    {
      id: 'baidu.robots-ascii',
      weight: 1,
      title: 'robots.txt contains no Chinese characters',
      fix: 'Baidu\'s crawler does not support Chinese characters in robots.txt; write rules with ASCII paths and use URL-encoded forms for Chinese paths.',
      evaluate({ scan }) {
        if (!scan.robots.found) return { status: 'skip', evidence: 'No robots.txt; no rule encoding needed' };
        // Only rule values matter: Baidu reads paths, not comments, so a Chinese
        // comment after `#` is harmless.
        const effective = (scan.robots.text ?? '')
          .split(/\r?\n/)
          .map((line) => line.replace(/#.*$/, ''))
          .join('\n');
        const cjk = effective.match(/[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff]/g);
        if (cjk && cjk.length > 0) {
          return { status: 'warn', evidence: `robots.txt rule value contains ${cjk.length} CJK characters; Baidu's crawler may fail to parse it` };
        }
        return { status: 'pass', evidence: 'robots.txt rule values are all ASCII characters' };
      },
    },
    {
      id: 'baidu.sitemap',
      weight: 2,
      title: 'XML sitemap available for Baidu submission',
      fix: 'Provide an XML or TXT sitemap at the site root and submit it in Baidu Search Resource Platform; a sitemap shortens discovery time but does not guarantee indexing.',
      evaluate({ scan }) {
        if (scan.sitemap.valid) return { status: 'pass', evidence: `${scan.sitemap.urlCount} URLs (${scan.sitemap.url})` };
        if (scan.sitemap.found) return { status: 'warn', evidence: 'Sitemap is reachable but no valid URLs were parsed' };
        return { status: 'fail', evidence: 'No usable XML sitemap found' };
      },
    },
    {
      id: 'baidu.sitemap-at-root',
      weight: 1,
      title: 'Sitemap is at the site root',
      fix: 'Baidu requires the sitemap at the site root (/sitemap.xml or /sitemap.txt); placing it in a subdirectory requires extra submission tool support.',
      evaluate({ scan }) {
        if (!scan.sitemap.found) return { status: 'skip', evidence: 'No usable sitemap' };
        let path = null;
        try {
          path = new URL(scan.sitemap.url).pathname;
        } catch {
          path = null;
        }
        if (path === null) return { status: 'skip', evidence: 'Sitemap URL cannot be parsed' };
        const depth = path.split('/').filter(Boolean).length;
        if (depth === 1) return { status: 'pass', evidence: `Sitemap at root: ${path}` };
        return { status: 'warn', evidence: `Sitemap not at root: ${path}` };
      },
    },
    {
      id: 'baidu.server-stability',
      weight: 2,
      title: 'Crawl returns stable status codes',
      fix: 'Ensure public pages return 200 consistently to Baiduspider; frequent 5xx or timeouts reduce crawl frequency.',
      evaluate({ pages, scan }) {
        if (!Array.isArray(pages) || pages.length === 0) {
          return { status: 'fail', evidence: scan.blockedByRobots ? 'robots.txt denied the scan; crawl stability could not be verified' : 'No pages crawled' };
        }
        const serverErrors = pages.filter((page) => page.status >= 500);
        const notFound = pages.filter((page) => page.status === 404);
        if (serverErrors.length > 0) {
          return { status: 'fail', evidence: `${serverErrors.length} pages returned 5xx` };
        }
        if (notFound.length > 0) {
          return { status: 'warn', evidence: `${notFound.length} pages returned 404` };
        }
        return { status: 'pass', evidence: `All ${pages.length} ${pages.length === 1 ? 'page returned' : 'pages returned'} below 400` };
      },
    },
    {
      id: 'baidu.server-rendered-content',
      weight: 2,
      title: 'Body content served directly, without relying on scripts',
      fix: 'Put body content into server-rendered HTML; Baidu can render some JS pages, but server-rendered content is crawled more reliably.',
      evaluate({ primary }) {
        if (!primary) return { status: 'fail', evidence: 'No HTML entry page crawled' };
        const length = primary.facts.contentLength ?? primary.facts.textLength;
        if (length >= 600) return { status: 'pass', evidence: `Raw HTML contains ${length} characters of body content` };
        if (length >= 250) return { status: 'warn', evidence: `Raw HTML contains only ${length} characters of body content` };
        return { status: 'fail', evidence: `Raw HTML contains only ${length} characters of body content; body content depends on script rendering` };
      },
    },
    {
      id: 'baidu.title-description',
      weight: 1,
      title: 'Title and description complete',
      fix: 'Give every page an explicit <title> and meta description; Baidu extracts TDK information during page analysis.',
      evaluate({ primary }) {
        if (!primary) return { status: 'fail', evidence: 'No HTML entry page crawled' };
        const hasTitle = Boolean(primary.facts.title) && primary.facts.titleLength >= 6;
        const hasDescription = [...(primary.facts.description ?? '')].length >= 30;
        if (hasTitle && hasDescription) {
          return { status: 'pass', evidence: `Title ${primary.facts.titleLength} characters / description ${[...primary.facts.description].length} characters` };
        }
        if (hasTitle) return { status: 'warn', evidence: 'Title present, but description missing or too short' };
        return { status: 'fail', evidence: 'Title missing or too short' };
      },
    },
    {
      id: 'baidu.mobile-friendly',
      weight: 1,
      title: 'Mobile viewport declared',
      fix: 'Declare <meta name="viewport"> in <head>; Baidu\'s mobile search site guidelines require pages to display properly on mobile.',
      evaluate({ primary }) {
        if (!primary) return { status: 'fail', evidence: 'No HTML entry page crawled' };
        if (primary.facts.metaViewport) return { status: 'pass', evidence: primary.facts.metaViewport.slice(0, 80) };
        return { status: 'warn', evidence: 'meta viewport missing; mobile adaptation may be incomplete' };
      },
    },
  ],
};
