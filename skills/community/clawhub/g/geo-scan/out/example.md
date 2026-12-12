# Answer-engine readiness — https://self-attention.org

**Score 76.1/100 · grade B** · geo-scan 1.2.11 · 2026-12-07 09:20 CET · 10 requests

| axis | score | status | evidence |
|---|---|---|---|
| Crawler access (robots.txt) | 20.0/20 | open | robots.txt HTTP 200 · 8/8 search/retrieval agents may fetch the root and 2 sampled paths · training crawlers blocked (not scored): none |
| Machine readability | 14.0/15 | ok | /sitemap.xml: 230 page URLs (from 3 of 4 child sitemaps), 230 with <lastmod> · llms.txt present (77,241 bytes) |
| Snippet permissions | 10.0/10 | ok | 3/3 pages may be indexed and quoted (meta robots, X-Robots-Tag) |
| Page structure | 19.8/25 | ok | 3/3 pages carry article-level schema.org markup · 2/3 have exactly one <h1> · median word count 303 |
| Quotability | 5.3/20 | thin | 0 definitional phrases, 2 hard figures, tables on 0/3 pages · phrase lists: English + German |
| Freshness | 7.0/10 | ok | median sitemap <lastmod> (230 URLs; no page-level dates): 36 days old |

## Actions

- **medium** — Add a 40-60 word definitional answer plus one hard figure or comparison table near the top of each page — that is the block engines quote.

## Pages

| url | words | h1 | schema | figures | quotes | robots directives |
|---|---|---|---|---|---|---|
| https://self-attention.org | 429 | 0 | ImageObject,Organization,Person,WebSite | 0 | 0 | max-image-preview:large |
| https://self-attention.org/essays/ | 250 | 1 | ImageObject,Organization,Person,WebSite | 0 | 0 | max-image-preview:large |
| https://self-attention.org/ai-research/ | 303 | 1 | ImageObject,Organization,Person,WebSite | 2 | 0 | max-image-preview:large |

_Weights are geo-scan's judgement, not validated against observed citations. CDN/WAF bot blocking and JS rendering are invisible to this tool._
