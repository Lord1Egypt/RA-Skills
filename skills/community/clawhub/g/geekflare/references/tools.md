# Geekflare MCP tool reference

Parameter notes for the hosted Geekflare MCP server (`https://mcp.geekflare.com/{API_KEY}/mcp`). The live tool schema wins if anything here differs. Every tool requires `url` except `search` (`query`), `webScrapeAsync` (`urls`), and `webScrapeAsyncStatus` and `webScrapeAsyncCancel` (`id`).

## Search and content

### `search`

| Parameter | Values | Notes |
| --- | --- | --- |
| `query` | string, ≤2048 chars | Required |
| `limit` | 1–100, default 10 | |
| `source` | `web` (default), `news`, `images` | SERP mode accepts one source |
| `category` | `general`, `code`, `pdf`, `research`, `linkedin`, `wiki` | Ignored in SERP mode |
| `time` | `any`, `h`, `d`, `w`, `m`, `y`, or with a count (`h6`, `d7`) | Recency filter |
| `location` | ISO alpha-2 country code, default `us` | |
| `city` | e.g. `London,England,United Kingdom` | Must match the [supported cities list](https://cdn.geekflare.com/api-assets/geotargets-2026-08-12.json); overrides `location` |
| `device` | `desktop`, `mobile` | |
| `includeDomains` / `excludeDomains` | string arrays | |
| `format` | `json` (default), `markdown`, `html` | Ignored in SERP mode |
| `scrape` / `scrapeLimit` | boolean / 1–10 | Fetch content of top results; ignored in SERP mode |
| `groundedAnswer` | boolean | AI answer grounded in results; ignored in SERP mode |
| `serp` | boolean | Full Google first page: organic results, AI Overview, People Also Ask, related searches, pagination |

### `webScrape`

| Parameter | Values | Notes |
| --- | --- | --- |
| `format` | up to 3 of `markdown` (default), `markdown-llm`, `html`, `html-llm`, `text`, `text-llm`, `json` | `*-llm` variants strip boilerplate |
| `renderJS` | boolean | Omit to let Geekflare decide |
| `waitTime` | seconds | Wait after load for late content |
| `device` | `desktop`, `mobile` | |
| `blockAds` | boolean, default true | |
| `fileOutput` | boolean | Return a download URL instead of inline data (large pages) |
| `aiPrompt` | object, shape by `type` | `prompt` (query), `schema` (schema), `listing` (itemSchema, maxItems), `summary` (style, focus, maxLength), `sentiment` (aspects), `keywords` (maxKeywords, includeEntities). Costs extra credits |
| `extractionMode` | `default`, `cssSchema`, `xpathSchema`, `template` | Returns JSON |
| `extractionSchema` | object | `{ name, baseSelector?, fields: [{ name, selector, type, attribute?, fields? }] }` |
| `template` | `product`, `contact` | With `extractionMode: "template"` |

Example: extract product fields

```json
{ "url": "https://shop.example.com/item/123", "extractionMode": "template", "template": "product" }
```

Example: schema extraction with AI

```json
{
  "url": "https://example.com/pricing",
  "aiPrompt": {
    "type": "schema",
    "schema": { "plans": [{ "name": "string", "monthlyPrice": "string", "features": ["string"] }] }
  }
}
```

### `crawl`

Follows links and sitemaps from `url` and returns every page. If it runs out of time, it returns the pages finished so far, marked as partial. Costs 0.25 credits per page without a browser, 1 with JavaScript rendering, and 4 more with `proxyCountry`.

| Parameter | Values | Notes |
| --- | --- | --- |
| `url` | URL | Required. A sitemap URL crawls every page in it |
| `maxPages` | 1–500, default 500 | Set it lower whenever you can |
| `maxDepth` | default 3 | Links away from the start URL |
| `allowPatterns` / `denyPatterns` | string arrays | e.g. `["/docs/*"]`, `["/tag/*", "/login"]` |
| `includeExternal` | boolean, default false | Follow links to other domains |
| `format` | `markdown` (default), `html` | |
| `renderJS` | boolean, default true | `false` keeps every page at the lower rate; use it for static sites |
| `proxyCountry` | ISO code | Crawls the site as a visitor in that country sees it (local prices, language, regional content) |

Example: read one section of a static docs site

```json
{ "url": "https://docs.example.com/guides/", "allowPatterns": ["/guides/*"], "maxPages": 50, "renderJS": false }
```

### `map`

Lists every URL on a site with its status code and depth, without page content, plus `estimatedCredits`, the minimum cost of crawling the pages that load (0.25 credits each, before JavaScript rendering or proxies). Costs 1 credit per 1,000 URLs. Takes `url`, `maxPages` (1–10,000, default 500), `maxDepth` (0–10, default 3), `allowPatterns`, `denyPatterns`, `includeExternal`, and `timeout` (seconds to look before returning what it has found).

### `webScrapeAsync`

Scrapes 1–10,000 `urls` as one background job and returns a job `id`. Duplicates are removed, and invalid URLs are skipped and listed. Takes every `webScrape` option except `url` and `fileOutput`, applied to all URLs. Each page costs the same as `webScrape`; failed and duplicate URLs are free.

```json
{ "urls": ["https://example.com/a", "https://example.com/b"], "format": ["markdown"] }
```

### `webScrapeAsyncStatus`

Returns the job's status, page counts, credits, and one page of results. Free.

| Parameter | Values | Notes |
| --- | --- | --- |
| `id` | string | Required. From `webScrapeAsync` |
| `offset` | default 0 | Results to skip |
| `limit` | default 50 | Default and maximum are 20 with `includeContent` |
| `includeContent` | boolean, default false | Returns the content instead of a temporary `contentUrl` link |

### `webScrapeAsyncCancel`

Cancels a job that has not finished. Takes `id`. Pages already scraped stay available and are charged.

### `metaScrape`

Title, description, canonical URL, Open Graph, and Twitter Card tags. Options: `format` (`json`, `markdown`), `renderJS` (default true), `device`, `blockAds`, `fileOutput`.

### `brand`

Name, logos, colors, fonts, social profiles, links. `mode`: `standard` or `enriched` (adds company intelligence). `refresh: true` fetches fresh data instead of the cache. Fields can be missing for sites that do not publish them; report them as missing rather than guessing.

### `screenshot`

`fullPage`, `device`, `viewportWidth` (320–3840) / `viewportHeight` (240–2160), `scaleFactor`, `selector` (+ `fallbackToFullPage`), `delay` (0–10 s), `theme` (`light`, `dark`, `auto`), `type` (`png`, `jpeg`, `webp`), `quality`, `hideCookie` (default true), `blockAds`, `disableAnimations`, `removeBackground` (PNG), `highlightLinks` (outline links for vision models), `addTimestamp`, `inline` (image data instead of a hosted URL).

### `url2Pdf`

`format` (`a4` default, `letter`, `legal`, `a0`–`a6`), `orientation`, `margin` (`{top,right,bottom,left}` in mm), `scale` (0–2), `device`, `hideCookie`, `addTimestamp`.

## Website diagnostics

| Tool | Checks | Extra parameters |
| --- | --- | --- |
| `siteStatus` | Up/down and HTTP status | `followRedirect` |
| `dnsRecord` | A, AAAA, CNAME, MX, NS, SOA, TXT, CAA, SRV | `types` (array) |
| `tlsScan` | Supported protocol versions (SSLv2 → TLS 1.3), certificate details and expiry | |
| `redirectCheck` | Full redirect chain | |
| `brokenLink` | Broken links on the page | `followRedirect` |
| `loadTime` | Page load time | `targetCountries` (≤3 ISO codes) for a per-location breakdown |
| `lighthouse` | Performance, SEO, accessibility, best practices | `device`, `followRedirect`, `parameters` (extra Lighthouse CLI flags) |
| `openPorts` | Open ports, optional service detection | `topPorts` (50/100/500/1000/5000), `portRanges` (`80,443,1000-1010`), `detectServices`. Authorized hosts only |

Several diagnostics accept `proxyCountry` (ISO code) to run the check from another country, for example to compare availability by region.
