# GEO scoring rubric (geo-rubric@7)

This file is generated from `lib/rules.js` by `scripts/gen-docs.mjs`. Do not edit it by hand. Run `npm run docs` after changing a rule.

## 1. How the total score is calculated

1. Every rule returns one status: `pass`, `warn` (partial), `fail`, or `skip` (not applicable).
2. A rule's score factor: pass = 1, partial = 0.5, fail = 0, not applicable = 0.
3. Dimension score = `earned weight / applicable weight x 100`, rounded to one decimal place. `skip` leaves the denominator, so an irrelevant check such as "the site has no images" cannot cost points.
4. Total score = `sum of (dimension score x dimension weight) / 100`. The weights are fixed: **Discoverability 25 / Parsability 20 / Citability 25 / Entity and trust 15 / Machine manifest 15**.
5. Grades: A+ >= 90, A >= 80, B >= 70, C >= 55, D >= 40, F < 40.

Scoring is a pure function of `(scan artifact, rule catalog, now)`: it calls no model, reads no system clock, and samples nothing at random. `now` only affects freshness checks, and the caller must pass it explicitly (the CLI's `--now`) to keep results reproducible across days.

## 2. Rule catalog

Effort and root cause are engineering judgement. They only order and group the repair list and never affect any score.

65 rules in total, assigned to three pillars: SEO 30, AEO 16, GEO 19. The pillars are a second view of the same rules and do not change the Core total. Each rule's pass condition, evidence format, and failure threshold live in `evaluate()` in `lib/rules.js`; the evidence is written into the report at run time (`findings[].evidence`), so the report itself explains why a site scored what it did.

### Discoverability (25 points)

| Rule ID | Pillar | Weight | Effort | Root cause | Check | Repair |
|---|---|---|---|---|---|---|
| `disc.robots-present` | SEO | 3 | trivial | `crawler-policy` | robots.txt is reachable | Publish a robots.txt at the site root declaring the Sitemap and your AI crawler policy; it must return 200 and be plain text. |
| `disc.robots-not-blocking-site` | SEO | 4 | trivial | `crawler-policy` | robots.txt does not block the site | Remove the blanket Disallow: / ban; add per-path rules only for paths that genuinely need to stay private. |
| `disc.ai-crawler-policy` | GEO | 3 | trivial | `crawler-policy` | AI crawler policy is explicit | For AI search engines to retrieve your pages, keep OAI-SearchBot (ChatGPT), Claude-SearchBot (Claude), PerplexityBot (Perplexity) and Applebot (Spotlight/Siri/Safari) crawlable; training-only GPTBot / ClaudeBot / Google-Extended / Applebot-Extended can be refused separately without affecting search visibility. OpenAI, Perplexity and Google state that robots.txt changes take effect in about 24 hours (Anthropic and Apple have not published a timeline). |
| `disc.googlebot-accessible` | SEO | 3 | trivial | `crawler-policy` | Googlebot can crawl | Allow Googlebot and Googlebot-Image to crawl public pages in robots.txt; this is a prerequisite for Google Search (including its generative AI features). |
| `disc.ai-crawler-reachability` | GEO | 2 | moderate | `crawler-policy` | AI search crawlers can actually fetch the page | Being allowed in robots.txt is not the same as being able to fetch: Cloudflare "Block AI Scrapers", custom WAF rules or Bot Fight Mode return 403 or a challenge page at the edge. Check firewall logs and allow the search crawlers by their published IP ranges (openai.com/searchbot.json, perplexity.ai/perplexitybot.json, claude.com/crawling/bots.json). |
| `disc.soft-404` | SEO | 2 | moderate | `http-semantics` | Non-existent URLs return a real 404 | Make the server return 404/410 for non-existent paths instead of a 200 "not found" page, an SPA fallback or a redirect to the home page. Crawlers index a soft 404 as a real page, which wastes crawl budget and dilutes quality signals. |
| `disc.host-consistency` | SEO | 2 | moderate | `site-identity` | canonical and sitemap use the production domain | Only the production domain appears in canonical and sitemap. Preview/temporary deployments (*.vercel.app, *.pages.dev, *.netlify.app, localhost and so on) must be noindex and must not be referenced by canonical or sitemap; otherwise search engines credit the preview domain. |
| `disc.sitemap-present` | SEO | 3 | trivial | `sitemap` | XML sitemap is available | Publish /sitemap.xml (or a sitemap index), with every <url> using the final indexable URL, and declare it in robots.txt. |
| `disc.sitemap-declared` | SEO | 2 | trivial | `sitemap` | sitemap is declared | Add Sitemap: <absolute URL> to robots.txt, or declare it in the home page <link rel="sitemap"> / Link response header. |
| `disc.sitemap-covers-pages` | SEO | 2 | moderate | `sitemap` | sitemap covers crawled pages | List every indexable page exposed by internal links or navigation in the sitemap, and remove old URLs that now 404 or redirect. |
| `disc.indexable` | SEO | 3 | trivial | `crawler-policy` | Entry page is indexable | The entry page returns 200; remove noindex/nofollow from meta robots and X-Robots-Tag. |
| `disc.ai-preview-controls` | GEO | 2 | trivial | `ai-preview` | AI snippets are not blocked by display controls | If you want content to enter AI Overviews / AI Mode, do not use nosnippet, max-snippet:0 or a page-wide data-nosnippet on body pages: Google only treats pages that are indexed and allowed to show a snippet as input for generative AI. Mark only the handful of genuinely sensitive passages with data-nosnippet; do not disable the whole page. |
| `disc.canonical` | SEO | 2 | trivial | `metadata` | canonical is self-referencing and absolute | Output <link rel="canonical" href="https://production-domain/page-path"> on every page, exactly matching the current URL (including the trailing-slash policy). |
| `disc.internal-links` | SEO | 3 | moderate | `information-architecture` | Entry page has sufficient internal links | Navigate from the entry page to core pages with real <a href> links (≥5 of them); avoid navigating only inside JavaScript. |
| `seo.url-structure` | SEO | 2 | architectural | `information-architecture` | URL structure is readable | Use short paths with semantic words; avoid uppercase, underscores, overly long query strings and deep nesting (more than 4 levels). |
| `seo.hreflang` | SEO | 1 | moderate | `internationalisation` | Multilingual hreflang | If the site has multiple language versions, mark them as reciprocal with <link rel="alternate" hreflang="...">; single-language sites can ignore this. |

### Parsability (20 points)

| Rule ID | Pillar | Weight | Effort | Root cause | Check | Repair |
|---|---|---|---|---|---|---|
| `parse.title` | SEO | 3 | trivial | `metadata` | <title> length is appropriate | Write a unique <title> for every page, 10–65 characters, including the topic term and the brand name. |
| `parse.meta-description` | SEO | 2 | trivial | `metadata` | meta description is present and appropriate | Output a 50–170 character <meta name="description"> for every page summarising the question that page answers. |
| `parse.lang` | SEO | 1 | trivial | `metadata` | <html lang> is declared | Declare lang on <html> (for example lang="zh-CN") to help retrieval and language matching. |
| `parse.h1` | SEO | 2 | trivial | `page-structure` | A single non-empty main heading | Keep one <h1> per page as the main heading and organise sections with <h2>/<h3>. |
| `parse.heading-order` | SEO | 2 | moderate | `page-structure` | Heading levels are continuous | Organise headings in h1 → h2 → h3 order; do not jump from h1 straight to h4, and give every section an h2. |
| `parse.semantics` | AEO | 2 | moderate | `page-structure` | Semantic body containers | Wrap the body in <main> and standalone content in <article> instead of stacking non-semantic <div> elements. |
| `parse.raw-content` | AEO | 3 | architectural | `server-render` | Body content is readable without JS | Server-render or pre-render the body so that retrieval/citation pipelines which do not execute JavaScript can still read ≥600 characters; Googlebot can render JS, but many AI crawlers cannot. |
| `parse.pages-with-content` | AEO | 2 | architectural | `server-render` | Crawled pages generally contain body content | Make sure list and detail pages output their body content in the raw HTML instead of a loading skeleton only. |
| `parse.duplicate-metadata` | SEO | 2 | moderate | `metadata` | Page titles and descriptions are not duplicated | Write a unique <title> and meta description for every page; duplicate metadata makes it hard for retrieval systems to tell pages apart and also wastes crawl budget. |
| `parse.image-alt` | SEO | 2 | moderate | `media` | Image alt coverage | Write descriptive alt text for all content images; use alt="" and role="presentation" for purely decorative images. |
| `parse.jsonld-syntax` | AEO | 2 | trivial | `structured-data` | JSON-LD syntax is valid | Output application/ld+json with schema.org vocabulary, and check brackets and commas with a validator before publishing. |
| `parse.link-text` | SEO | 1 | moderate | `information-architecture` | Internal link anchor text is descriptive | Replace "click here / learn more" with anchor text that describes the target, for example "GEO scoring methodology". |
| `seo.viewport` | SEO | 2 | trivial | `metadata` | Mobile viewport is declared | Output <meta name="viewport" content="width=device-width, initial-scale=1"> in <head>; without it mobile devices render at desktop width. |
| `seo.image-dimensions` | SEO | 2 | moderate | `media` | Images declare width and height | Add width/height to <img> or use aspect-ratio to avoid layout shift while loading (CLS). |
| `seo.image-lazy` | SEO | 1 | trivial | `media` | Lazy loading below the fold | Add loading="lazy" to images below the fold but not to above-the-fold images, to avoid delaying Largest Contentful Paint (LCP). |
| `seo.schema-fields` | SEO | 3 | trivial | `structured-data` | Structured data fields are complete | Fill in the required properties defined by schema.org: Article needs headline/author/datePublished, Product needs name and offers, Organization needs name and url. |
| `seo.schema-matches-page-type` | SEO | 2 | moderate | `structured-data` | Page type matches structured data | Output Article/BlogPosting for content pages, Product for product pages and FAQPage for Q&A pages; types that do not match the content are ignored. |

### Citability (25 points)

| Rule ID | Pillar | Weight | Effort | Root cause | Check | Repair |
|---|---|---|---|---|---|---|
| `cite.qa-structure` | AEO | 3 | moderate | `content-shape` | Q&A structure | Turn real user questions into h2/h3 headings and mark the question-answer pairs with FAQPage/HowTo structured data. |
| `cite.summary` | AEO | 2 | moderate | `content-shape` | Summary / TL;DR block | Add a 2–4 sentence summary at the start of the body (class="summary" or TL;DR) so that citing systems can take it directly. |
| `cite.numeric-evidence` | GEO | 3 | moderate | `content-shape` | Verifiable numeric evidence | Add concrete numbers with units (percentages, durations, sample sizes, version numbers, dates) instead of adjectives alone. |
| `cite.authority-sources` | GEO | 2 | moderate | `content-shape` | Cite authoritative sources | Link primary sources (standards documents, official documentation, papers, government/education sites) at key claims, and keep the links reachable. |
| `cite.freshness` | GEO | 3 | trivial | `metadata` | Content freshness is determinable | Output datePublished/dateModified (JSON-LD or <time datetime>) and show the "last updated" date in the body. |
| `cite.author` | GEO | 2 | trivial | `metadata` | Author byline is identifiable | Provide the author name, bio and profile page on the page and in Article schema; anonymous content is hard to cite. |
| `cite.anchors` | AEO | 2 | trivial | `page-structure` | Sections are anchor-quotable | Give every h2/h3 a semantic id (for example id="geo-score") so that a specific section can be cited. |
| `cite.structure` | AEO | 3 | moderate | `content-shape` | Structured layout and short paragraphs | Use tables and ordered lists for comparisons and steps, and keep paragraphs within 120 words so models can excerpt them. |
| `cite.snippet-ready` | AEO | 3 | moderate | `content-shape` | Section answers are directly quotable | Follow every h2 with a 30–140 word direct answer, then expand on the details; avoid building up context before stating the conclusion. |
| `aeo.answer-first` | AEO | 3 | moderate | `content-shape` | Give a direct answer at the start of the body | Follow the first h1 with a 2–4 sentence direct answer, then expand on the explanation; voice assistants and snippet surfaces rely more on a self-contained opening paragraph. |
| `aeo.question-density` | AEO | 2 | moderate | `content-shape` | Question-style heading coverage | Use real user questions as h2/h3 ("how do I…", "why does…", "does it…"), one question per section. |
| `aeo.definition-list` | AEO | 1 | moderate | `content-shape` | Terms and key points are extractable | Use <dl>/<table>/<ul> for definitions, comparisons and steps; plain paragraph stacks are hard for answer engines to extract as entries. |

### Entity and trust (15 points)

| Rule ID | Pillar | Weight | Effort | Root cause | Check | Repair |
|---|---|---|---|---|---|---|
| `trust.https` | SEO | 3 | trivial | `transport` | Site-wide HTTPS | Enable HTTPS, 301 redirect HTTP to HTTPS, and send the Strict-Transport-Security (HSTS) header. |
| `trust.org-schema` | AEO | 3 | trivial | `structured-data` | Organisation entity schema | Declare name, url, logo and sameAs with Organization/LocalBusiness JSON-LD to help entity disambiguation and rich results; Google states that generative AI does not require special schema. |
| `trust.contact` | AEO | 2 | moderate | `site-identity` | Contact details are findable | Provide a /contact page, a mailto: address or a schema contactPoint, and keep the details consistent with the entity registration. |
| `trust.about` | AEO | 2 | moderate | `site-identity` | About page verifies identity | Provide an /about page stating the team, the legal entity, the location and contact details. |
| `trust.security-headers` | SEO | 2 | trivial | `transport` | Basic security headers | Configure at least HSTS (HTTPS), Content-Security-Policy, X-Content-Type-Options: nosniff and Referrer-Policy. |
| `trust.privacy` | AEO | 1 | moderate | `site-identity` | Privacy policy is reachable | Add a privacy policy page and link it from the footer, explaining data use and contact details. |
| `trust.sameas` | GEO | 2 | trivial | `site-identity` | External identity endorsement | List official GitHub, LinkedIn, X, Wikidata and similar profiles in Organization sameAs or <link rel="me">. |
| `trust.entity-id-single` | GEO | 2 | trivial | `entity-graph` | One entity has only one canonical @id | Keep a single absolute @id for the same entity (Organization or Person) across the site, for example https://example.com/#organization; other pages reference it with {"@id": "..."} rather than declaring a different @id, otherwise search engines see two entities that are each incomplete. |
| `trust.entity-type-clash` | GEO | 2 | trivial | `entity-graph` | @id does not carry mutually exclusive entity types | Organization and Person must use different @ids (for example #organization and #person). Sharing one @id between company and person makes search engines collapse the two entities into one, and the founder disappears from the graph. |
| `trust.sameas-hygiene` | GEO | 2 | trivial | `entity-graph` | sameAs lists entity profiles only | sameAs should list only authoritative profile pages that are "you or your company" (LinkedIn, GitHub account, X, Wikidata, Crunchbase…). Paper DOIs, PyPI/npm packages and GitHub repositories are works and belong in ScholarlyArticle / SoftwareSourceCode / Dataset nodes, with author or creator pointing at the entity @id. |
| `trust.entity-name-visible` | GEO | 1 | moderate | `entity-graph` | Entity names are visible on the page | Make the name in JSON-LD match the brand name shown on the page, and make sure the brand name appears in the title, H1 or first paragraph. The most common cause is a schema copied from another site that declares an entity name that does not exist on the page at all. |
| `trust.entity-id-resolves` | GEO | 2 | trivial | `entity-graph` | Internal @id references resolve to entity nodes | A {"@id": "…"} in JSON-LD must point to a node that really exists in the site graph. Dangling publisher/founder references stop search engines from linking the author, publisher or parent company to the entity; either declare that node or switch to an inline object. |

### Machine manifest (15 points)

| Rule ID | Pillar | Weight | Effort | Root cause | Check | Repair |
|---|---|---|---|---|---|---|
| `geo.agent-tools` | GEO | 2 | architectural | `agent-integration` | Optional: WebMCP agent tool declarations | Optional capability: if you want agents to call site features directly, add toolname/tooldescription to <form> (W3C WebMCP draft); ordinary content sites do not need it. |
| `manifest.llms-txt` | GEO | 2 | trivial | `machine-manifest` | llms.txt (optional, not required by Google) | Optional: if you need to serve agents/tools outside Google, you can publish llms.txt (# title + ## sections + Markdown links). Google Search explicitly does not use llms.txt, so do not treat it as a Google ranking lever. |
| `manifest.llms-structure` | GEO | 1 | trivial | `machine-manifest` | llms.txt structure is complete (optional) | If you provide llms.txt, include at least 2 ## sections and 3 Markdown links to body content. Note: Google Search does not use this file. |
| `manifest.structured-breadth` | GEO | 2 | moderate | `structured-data` | schema.org type coverage (rich results) | Output schema by page type (Organization/WebSite, Article, FAQPage, BreadcrumbList) for rich results and entity disambiguation. Google explicitly states that generative AI does not require special schema. |
| `manifest.og-cards` | SEO | 1 | trivial | `metadata` | OpenGraph / share cards | Output og:title, og:description, og:image (1200×630) and og:url for every page. |
| `manifest.feed` | SEO | 1 | moderate | `machine-manifest` | Content feed (optional) | Publish an RSS/Atom feed and expose it with <link rel="alternate" type="application/rss+xml">; it serves subscription and distribution but is not a Google AI requirement. |
| `manifest.link-hints` | GEO | 1 | moderate | `machine-manifest` | HTTP Link / Markdown entry hints (optional) | Optional: add Link: </llms.txt>; rel="llms" to response headers, or provide a text/markdown alternate. Google Search does not use these hints. |
| `manifest.entity-id` | GEO | 1 | trivial | `structured-data` | Stable entity @id | Assign a stable @id to Organization/WebSite (for example https://example.com/#organization) and reuse the same @id on every page. |

## 3. Fixtures and baseline scores

Each fixture's baseline score at the fixed reference time `2026-06-15T00:00:00Z` is locked by `test/fixtures.test.js`:

| Fixture | Total | Grade | Pages | What it demonstrates |
|---|---|---|---|---|
| `good-static` | 100.0 | A+ | 5 | All five dimensions pass — a perfect score is reachable |
| `bad-spa` | 35.1 | F | 1 | Body lives only in JavaScript; the crawler sees an empty shell |
| `bad-robots` | 77.2 | B | 5 | Content is readable; blocking third-party AI crawlers raises a warning, but Googlebot still gets through |
| `bad-entity` | 94.7 | A+ | 5 | Structurally sound, but the entity graph is wrong: split @ids, a type collision, work URLs in sameAs, a name the page never shows |
| `bad-preview` | 98.6 | A+ | 5 | Structurally sound, but the entry page opts out of snippets: nosnippet + max-snippet:0 + data-nosnippet |

Any change to a rule or a fixture moves these numbers, and the test fails immediately. To update a baseline, first confirm the change is **intentional**, then update the fixture and the expected value in the test together.

## 4. Boundaries of the scan artifact

- Raw HTML only. Nothing is rendered and no JavaScript runs, so the rules see the same content a retrieval pipeline sees.
- Limits: 6 pages by default, 1.5 MB per response, 10 s per request (overall deadline), 250 ms per host; HTML parse depth is capped at 256 levels.
- robots.txt applies to every request by default, including `/llms.txt`, sitemaps, and **every redirect hop**. A disallowed hop is never requested; if the entry page is disallowed, the scan stops and sets `blockedByRobots`. A robots.txt that returns 5xx or cannot be reached is treated as a full disallow per RFC 9309 (`--no-robots` overrides this explicitly); an empty 200 means the whole site is allowed.
- Cross-site redirects are refused (`FETCH_CROSS_SITE_REDIRECT`). Only same-site upgrades are followed: `http -> https` and bare domain -> `www`. When a same-site redirect is accepted, the target origin's robots.txt is reloaded before the crawl continues.
- Targets must be public http(s): loopback, private, link-local, CGNAT, NAT64, 6to4, Teredo, and metadata addresses are rejected. A hostname is resolved and the connection pinned to the validated IP, with every redirect hop re-validated. Requests go out directly rather than through an environment proxy, so a proxy cannot resolve or connect on our behalf and bypass validation.
- The scan engine returns a JSON artifact and writes no files itself. The tool layer (`geo_scan` / `geo_fix_plan`) and the CLI's `--save` write into the session workspace's `<cwd>/.dsh-geo/`: `latest.json`, `history/`, `report.md`, `fix-plan.md/.json`. Paths are confined to `.dsh-geo/`; anything outside is refused.
