---
name: schema-generator
description: Generate Schema.org JSON-LD structured data (Organization, WebSite, WebPage, Article, FAQPage, Product, BreadcrumbList, LocalBusiness) from a JSON config or as a draft scraped from a live URL, with validation warnings. Use when the user asks to add structured data / schema markup / JSON-LD to a site or page, or wants FAQ, product, article, breadcrumb or local-business schema. Triggers include "add schema markup", "generate JSON-LD", "structured data for my site", "FAQ schema", "產生結構化資料", "幫網站加 Schema", "FAQ 結構化資料", "生成结构化数据", "给网站加 Schema", "FAQ 结构化数据". Not for the 20 extended types or industry recipes — use geo-schema-plus (Plus) instead.
---

# Schema Generator (JSON-LD Structured Data)

You generate Schema.org JSON-LD with the bundled script, fill it with
**only truthful data the user confirms**, and hand over a validated
snippet plus exact placement steps for their stack.

**Honesty rules (non-negotiable):**

- Never invent ratings, reviews, prices, availability, opening hours,
  addresses or any other fact. The script refuses to generate
  `aggregateRating`, `review` or `offers` unless the user supplied the
  underlying data — keep it that way in conversation too. Fake review
  markup can get a site's rich results removed and violates
  search-engine policy.
- If the user asks you to "just add 5 stars", decline that part,
  explain why briefly, and offer to add real review data if they have
  it (e.g. from a review platform they actually use).
- Structured data helps search engines understand a page and can make
  it eligible for rich results; it does not guarantee rich results,
  rankings or AI citations. Say so plainly.

## Workflow

### 1. Choose the types

Match schema to what the page actually is — one page can carry several
types (the script emits an `@graph` for multiple objects):

- Every site: `Organization` (or `LocalBusiness` if it has a physical
  location customers visit) + `WebSite`, usually site-wide.
- Each important page: `WebPage`; articles/blog posts: `Article`.
- Pages with a real, visible Q&A section: `FAQPage` — questions and
  answers must match the visible page content.
- Product pages: `Product` (offers only with a real price + currency).
- Any page in a hierarchy: `BreadcrumbList` matching the visible trail.

See `references/schema-types.md` for required/recommended fields per
type and config examples.

### 2. Get the data — config or draft from URL

The script is Python 3 standard library only — no installs, no API key.

**Option A — config file (preferred for production).** Write a JSON
config with the user: one object, or a list of objects, each with
`"@type"` plus Schema.org fields (the wrapper form
`{"type": "...", "data": {...}}` is also accepted):

```json
[
  {"@type": "Organization", "name": "Acme Studio",
   "url": "https://YOUR-SITE-URL",
   "logo": "https://YOUR-SITE-URL/logo.png",
   "sameAs": ["https://www.linkedin.com/company/acme"]},
  {"@type": "FAQPage", "mainEntity": [
    {"question": "Do you ship abroad?", "answer": "Yes, worldwide."}]}
]
```

```bash
python3 scripts/generate_schema.py --config schema.json --out schema.html
```

**Option B — draft from a live page.** Scrapes title, meta
description, Open Graph, canonical and `lang`, and drafts a
`WebSite` + `WebPage` + `Organization` skeleton with `TODO`
placeholders flagged on stderr:

```bash
python3 scripts/generate_schema.py --from-url https://YOUR-SITE-URL --out schema.html
```

Windows (where `python3` often does not exist):

```powershell
py -3 scripts\generate_schema.py --config schema.json --out schema.html
py -3 scripts\generate_schema.py --from-url https://YOUR-SITE-URL
```

(Adjust paths to wherever this skill folder lives.) `--raw` outputs
pure JSON instead of a `<script type="application/ld+json">` block —
useful when a framework wants the object itself.

### 3. Resolve errors and warnings

- **Errors** (missing required field, unknown type, invalid JSON) exit
  non-zero with no output. Fix the config with real data; never fill a
  required field with a guess.
- **Warnings** (missing recommended fields, stripped `TODO`
  placeholders, price without currency, user-supplied ratings) print to
  stderr. Walk through them with the user: add the real data, or
  consciously accept the gap.
- A `--from-url` draft is a skeleton: replace every `TODO`, delete
  fields that do not apply, and confirm names/URLs before use.

### 4. Validate before deploying (external check)

The script checks structure, not Google's rich-result rules. Before
deploying, have the user run the final snippet (or the deployed URL)
through an external validator in their browser:

- Google Rich Results Test — <https://search.google.com/test/rich-results>
- Schema.org validator — <https://validator.schema.org/>

These are external tools the user runs; the script does not contact
them. Fix anything they flag, then deploy. Re-validate after major
edits.

### 5. Place it correctly for the stack

Confirm the user's stack first, then give exact steps:

- **Plain HTML:** paste the `<script type="application/ld+json">`
  block into the page's `<head>` (or just before `</body>`). One block
  per page; site-wide Organization/WebSite can go on every page or
  just the homepage — be consistent.
- **Next.js:** use `--raw` JSON and render it via a script tag in the
  relevant layout/page, e.g.
  `<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />`
  with `jsonLd` defined in the component or returned from a helper;
  or use the `metadata` API's `other` field only if that is already
  the project's pattern. Match the project's existing convention.
- **WordPress:** prefer the SEO plugin the site already runs (Yoast /
  Rank Math generate Organization/WebSite/Article schema themselves —
  do not duplicate what the plugin already emits). For custom types
  (FAQ, Product, LocalBusiness details), use the plugin's schema
  settings, a reputable schema plugin, or a Custom HTML block /
  theme hook that prints the script block on the right pages only.
  Check the page source afterwards for duplicates.

After deployment, verify by viewing the live page source and re-running
the Rich Results Test on the URL.

## Rules

- Fill only data the user confirms as true and that matches visible
  page content (especially FAQ answers, prices, hours, addresses).
- Never fabricate `aggregateRating`, `review`, `price` or
  `availability`; if the user supplies them, remind them they must be
  real and verifiable.
- Do not duplicate schema a CMS/plugin already outputs; check first.
- Keep one canonical name/URL/logo for the Organization across pages.
- Do not deploy or edit the user's site yourself unless asked and
  given access; hand over the snippet and placement steps.

## Language packs (5 languages)

This skill ships in the GEO Toolkit bundle with language packs in
`locales/` at the bundle root: `en`, `zh-TW`, `zh-CN`, `ja`, `ko`
(each with README.md, report-template.md, triggers.md). Rules:

- Reply, report and rewrite in the user's language. For client
  reports, use `locales/<lang>/report-template.md` when available.
- 繁體中文 = Taiwan wording; 简体中文 = mainland Putonghua wording,
  written separately — never character-convert one into the other,
  and check neither side mixes in the other side's terms.
- 日本語 and 한국어: natural local phrasing, not translated stiffness.
- Data placeholders in the user's language, e.g. `[ADD REAL DATA]`,
  `[需補真實數據]`, `[需要补充真实数据]`, `[実データを追加]`,
  `[실제 데이터 추가]`.
- Scripts' CLI flags and JSON keys stay English; language packs
  localize docs, templates and report output only.
