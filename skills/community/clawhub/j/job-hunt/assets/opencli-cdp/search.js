import { ArgumentError, CommandExecutionError, EmptyResultError } from '@jackwener/opencli/errors';
import { cli, Strategy } from '@jackwener/opencli/registry';

const SOGOU_WEIXIN_DOMAIN = 'weixin.sogou.com';
const DEFAULT_PAGE = 1;
const DEFAULT_LIMIT = 10;
const MAX_LIMIT = 10;

function normalizePositiveInteger(value, name, defaultValue, maxValue) {
    if (value === undefined || value === null)
        return defaultValue;
    const text = String(value).trim();
    if (!/^\d+$/.test(text)) {
        throw new ArgumentError(`weixin search --${name} must be a positive integer`, `Pass --${name} as a whole number${maxValue ? ` from 1 to ${maxValue}` : ' greater than 0'}.`);
    }
    const parsed = Number(text);
    if (!Number.isSafeInteger(parsed) || parsed < 1 || (maxValue && parsed > maxValue)) {
        throw new ArgumentError(`weixin search --${name} is out of range`, `Pass --${name} as a whole number${maxValue ? ` from 1 to ${maxValue}` : ' greater than 0'}.`);
    }
    return parsed;
}

function normalizePage(page) {
    return normalizePositiveInteger(page, 'page', DEFAULT_PAGE);
}

function normalizeLimit(limit) {
    return normalizePositiveInteger(limit, 'limit', DEFAULT_LIMIT, MAX_LIMIT);
}

function buildSearchUrl(query, pageNo) {
    const searchUrl = new URL('https://weixin.sogou.com/weixin');
    searchUrl.searchParams.set('query', query);
    searchUrl.searchParams.set('type', '2');
    searchUrl.searchParams.set('page', String(pageNo));
    searchUrl.searchParams.set('ie', 'utf8');
    return searchUrl.toString();
}

// GET fields from the public "搜文章" form on weixin.sogou.com.
function buildFormUrl(query) {
    const url = new URL('https://www.sogou.com/iweixin');
    url.search = new URLSearchParams({ tab: 'weixin_vertical', query, s_from: 'result_up' });
    return url.toString();
}

function buildExtractSearchResultsEvaluate(query = '') {
    return String.raw`(() => {
        const clean = (value) => {
            return (value || '')
                .replace(/\s+/g, ' ')
                .replace(/<!--red_beg-->|<!--red_end-->/g, '')
                .replace(/document\.write\(timeConvert\('\d+'\)\)/g, '')
                .trim();
        };

        const absolutize = (href) => {
            if (!href) return '';
            try {
                return new URL(href, window.location.origin).toString();
            } catch {
                return href;
            }
        };

        const bodyText = clean(document.body && document.body.innerText);
        const { hostname, pathname } = window.location;
        const navigation = window.performance?.getEntriesByType('navigation')[0];
        const blocked = [401, 403, 429].includes(navigation?.responseStatus)
            || /^\/captcha(?:\/|$)/.test(pathname)
            || /此验证码用于确认|请输入验证码|请完成验证码|需要您协助验证|安全验证|异常访问|访问过于频繁|请先登录/.test(bodyText);
        const empty = /没有找到相关的微信文章|未找到相关|暂无相关|没有找到/.test(bodyText)
            || Boolean(document.querySelector('.no-result, .no_result, .s-noresult'));
        const cards = Array.from(document.querySelectorAll('.news-list li'));
        const extracted = cards.map((item) => {
            const linkEl = item.querySelector('h3 a[href]');
            const summaryEl = item.querySelector('p.txt-info');
            const timeEl = item.querySelector('.s-p .s2');
            return {
                title: clean(linkEl && linkEl.textContent),
                url: absolutize(linkEl && linkEl.getAttribute('href')),
                summary: clean(summaryEl && summaryEl.textContent),
                publish_time: clean(timeEl && timeEl.textContent),
            };
        });
        // The vertical can also expose heading links outside the legacy list.
        // Keep the observed href, never infer a final article URL from a redirect.
        if (!cards.length && hostname === 'www.sogou.com' && pathname === '/iweixin') {
            const seen = new Set();
            for (const heading of document.querySelectorAll('h3, .vr-title')) {
                const link = heading.closest('a[href]') || heading.querySelector('a[href]');
                if (!link || !/^https?:$/.test(link.protocol) || seen.has(link.href)) continue;
                const article = link.hostname === 'mp.weixin.qq.com'
                    && (link.pathname.startsWith('/s/') || (link.pathname === '/s' && link.search));
                const redirect = ['www.sogou.com', 'weixin.sogou.com'].includes(link.hostname)
                    && link.pathname === '/link' && new URL(link.href).searchParams.get('url');
                if (!article && !redirect) continue;
                seen.add(link.href);
                const card = heading.closest('.vrwrap, .rb, li');
                extracted.push({
                    title: clean(heading.textContent), url: link.href,
                    summary: clean(card?.querySelector('.txt-info, .str_info, .ft')?.textContent),
                    publish_time: clean(card?.querySelector('.s-p .s2, time')?.textContent),
                });
            }
        }
        // After the user verifies, Sogou can redirect the article vertical to
        // Yuanbao. Publisher, title and excerpt all link to the same article.
        const params = new URL(window.location.href).searchParams;
        const yuanbao = hostname === 'so.qq.com' && pathname === '/isearch'
            && ['weixin_vertical', 'weixin_article'].includes(params.get('tab'));
        // Sogou also serves public article anchors before the cards are painted.
        // Preserve only the link and title for a separate original-article read.
        const sogou = hostname === 'www.sogou.com' && pathname === '/iweixin'
            && params.get('tab') === 'weixin_vertical' && params.get('query') === ${JSON.stringify(query)};
        if (!blocked && !extracted.length && (yuanbao || sogou)) {
            const seen = new Set();
            const selector = sogou ? 'article a.text-yb-h2[href]' : 'a.text-yb-h2[href]';
            for (const link of document.querySelectorAll(selector)) {
                if ((!sogou && !link.getClientRects().length) || link.hostname !== 'mp.weixin.qq.com' || !/^https?:$/.test(link.protocol)
                    || !(link.pathname.startsWith('/s/') || (link.pathname === '/s' && link.search))
                    || seen.has(link.href)) continue;
                const title = clean(sogou ? link.textContent : link.innerText);
                if (!title) continue;
                seen.add(link.href);
                const text = sogou ? '' : clean(link.parentElement?.innerText);
                const start = text.indexOf(title);
                extracted.push({ title, url: link.href,
                    summary: start < 0 ? '' : text.slice(start + title.length).trim(),
                    publish_time: start < 0 ? '' : text.slice(0, start).match(/\d{4}-\d{2}-\d{2}/)?.[0] || '',
                });
            }
        }
        const rows = extracted.filter((row) => row.title && row.url);

        return {
            blocked,
            empty,
            blankLegacy: hostname === 'weixin.sogou.com' && pathname === '/weixin'
                && navigation?.responseStatus === 200 && navigation.decodedBodySize === 0
                && document.contentType === 'text/plain' && document.readyState === 'complete'
                && !!document.body && !bodyText && !empty && !blocked && !cards.length,
            cardCount: extracted.length,
            invalidCount: extracted.length - rows.length,
            rows,
        };
    })()`;
}

cli({
    site: 'weixin',
    name: 'search',
    access: 'read',
    description: '使用搜狗微信搜索公众号文章；如需导出正文 Markdown，请使用 weixin download 处理公众号文章链接',
    domain: SOGOU_WEIXIN_DOMAIN,
    strategy: Strategy.PUBLIC,
    browser: true,
    args: [
        { name: 'query', positional: true, required: true, help: '搜索关键词；如需正文 Markdown，请使用 weixin download 处理公众号文章链接' },
        { name: 'page', type: 'int', default: 1, help: '结果页码，从 1 开始' },
        { name: 'limit', type: 'int', default: 10, help: '返回条数，最大 10' },
    ],
    columns: ['rank', 'page', 'title', 'url', 'summary', 'publish_time'],
    func: async (page, kwargs) => {
        const query = String(kwargs.query ?? '').trim();
        if (!query) {
            throw new ArgumentError('A search query is required.', 'Pass a non-empty keyword to search Weixin articles via Sogou.');
        }

        const pageNo = normalizePage(kwargs.page);
        const limit = normalizeLimit(kwargs.limit);
        async function readResults(url) {
            try {
                await page.goto(url);
                await page.wait(2);
                return await page.evaluate(buildExtractSearchResultsEvaluate(query));
            }
            catch (error) {
                const detail = error instanceof Error ? error.message : String(error);
                throw new CommandExecutionError('weixin search failed while loading Sogou results', detail);
            }
        }
        let payload = await readResults(buildSearchUrl(query, pageNo));
        if (payload?.blankLegacy) {
            if (pageNo !== 1) {
                throw new CommandExecutionError('Sogou Weixin returned a blank response for this page', 'The homepage form only establishes page one.');
            }
            payload = await readResults(buildFormUrl(query));
        }

        if (!payload || typeof payload !== 'object' || !Array.isArray(payload.rows)) {
            throw new CommandExecutionError('weixin search returned an unreadable browser payload', 'Sogou Weixin may have changed its result page structure.');
        }
        if (payload.blocked) {
            throw new CommandExecutionError('Sogou Weixin blocked this search request (captcha or access restriction)', 'Stop this search and check the verification page in Chrome.');
        }
        if (payload.invalidCount > 0) {
            throw new CommandExecutionError('Sogou Weixin returned article cards without required title or URL', 'The result page structure may have changed; refusing to return a partial result set.');
        }

        const rows = payload.rows;
        if (rows.length === 0 && payload.empty) {
            throw new EmptyResultError('weixin search', 'Try a different keyword or a different page number.');
        }
        if (rows.length === 0) {
            throw new CommandExecutionError('weixin search did not expose article result cards', 'Sogou Weixin may have changed its selectors or returned a transient shell page.');
        }

        return rows.slice(0, limit).map((row, index) => ({
            rank: (pageNo - 1) * 10 + index + 1,
            page: pageNo,
            title: row.title,
            url: row.url,
            summary: row.summary,
            publish_time: row.publish_time,
        }));
    },
});

export const __test__ = {
    MAX_LIMIT,
    normalizePage,
    normalizeLimit,
    buildSearchUrl,
    buildExtractSearchResultsEvaluate,
};
