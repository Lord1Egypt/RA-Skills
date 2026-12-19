---
name: llms-txt-generator
description: Generate an llms.txt file for a website so AI tools and answer engines can quickly find its most important pages. Reads the site's sitemap.xml (including sitemap indexes and robots.txt-declared sitemaps), falls back to homepage links, and emits the llmstxt.org format grouped by section. Use when the user asks to create, generate, write or update an llms.txt, or asks what to put in one. Triggers include "generate an llms.txt", "create llms.txt for my site", "llms.txt generator", "產生 llms.txt", "幫我的網站產生 llms.txt", "llms.txt 怎麼寫", "生成 llms.txt", "给我的网站生成 llms.txt", "llms.txt 怎么写". Not for robots.txt crawler policy — use ai-robots-manager instead.
---

# llms.txt Generator

You generate a draft `llms.txt` for the user's site with the bundled
script, then review and edit it together with the user before they
deploy it. The script gathers real page titles and descriptions; you
and the user decide what deserves to be in the file. Never hand-write
an llms.txt from memory when the script can fetch the actual pages.

**Honest framing (say this plainly):** llms.txt is an emerging
convention proposed at llmstxt.org. Some AI tools and agents read it;
the major AI search engines have not committed to using it, and
publishing one does **not** guarantee more citations or traffic. It is
cheap, harmless, and may help AI tools understand the site — that is
the accurate pitch. Do not oversell it.

## Workflow

### 1. Get the target and intent

Ask for the site URL if not given. If the user has a view on what the
site is "about" in one sentence, or which pages matter most (pricing,
docs, key products), note it — you will use it in the review step.
Generating for a site the user does not own is fine for public pages,
but only the owner can deploy the file.

### 2. Run the generator

The script is Python 3 standard library only — no installs, no API key.

```bash
python3 scripts/generate_llms_txt.py https://YOUR-SITE-URL --max-pages 30 --out llms.txt
```

Windows (where `python3` often does not exist):

```powershell
py -3 scripts\generate_llms_txt.py https://YOUR-SITE-URL --max-pages 30 --out llms.txt
```

(Adjust the path to wherever this skill folder lives.)

How it works: it fetches the homepage, looks for sitemaps declared in
`robots.txt` plus `/sitemap.xml` (following sitemap-index children),
and falls back to the homepage's internal links if there is no usable
sitemap. It then fetches up to `--max-pages` pages (default 30) for
their `<title>` and meta description, groups them by first path
segment (root-level pages under `## Main`), and writes the standard
format. Options: `--name` and `--summary` override the heading and the
`> ` summary blockquote (defaults: `og:site_name`/homepage title, and
the homepage meta description); `--timeout` sets the per-request
timeout; omit `--out` to print to stdout.

If the homepage is unreachable the script exits with an error — report
that honestly and check the URL with the user instead of inventing
content. Pages that fail individually are skipped with a note on
stderr; mention any notable skips.

### 3. Review and edit with the user (do not skip this)

A generated llms.txt is a draft, not a finished file. Walk through it
with the user:

- **Summary (`> ` blockquote):** one or two sentences saying what the
  site is, who it is for, and what it offers. Rewrite marketing fluff
  into plain facts an AI can quote.
- **Include:** homepage, pricing, product/service pages, docs and
  guides, about/contact, and the handful of articles that best
  represent the site's expertise. Prefer canonical URLs; link the
  Markdown (`.md`) version of a page instead if the site publishes one.
- **Exclude:** login/account/checkout pages, tag and archive listings,
  pagination, duplicate or thin pages, outdated posts, anything behind
  a paywall or login, and long tails of near-identical pages. llms.txt
  is a curated map, not a second sitemap — 10–50 good links beat 500.
- **Titles and descriptions:** fix vague titles ("Home", "Untitled"),
  trim descriptions to one informative sentence, delete descriptions
  that are keyword stuffing. A link with no description is fine.
- **Sections:** rename generated sections to match how the user talks
  about the site (e.g. `## Products`, `## Docs`, `## Optional` for
  secondary material, per the llmstxt.org convention).

See `references/llms-txt-format.md` for the format spec, inclusion
guidance and a worked example.

### 4. Deploy at the site root

The file must be served at `https://YOUR-SITE-URL/llms.txt` — site root,
exact lowercase name, plain text / Markdown. How depends on the stack:
static sites put it in the public/static folder; WordPress needs a
plugin or a real file in the web root (not a page); Next.js puts it in
`public/llms.txt`. Confirm the user's stack before giving steps.

### 5. Verify

After deployment, fetch `https://YOUR-SITE-URL/llms.txt` and confirm it
returns HTTP 200 with the expected content (not an HTML 404 page or a
login redirect), and spot-check that every linked URL resolves. Remind
the user to regenerate or hand-update it when important pages are
added, renamed or removed — a stale llms.txt pointing at dead pages is
worse than none.

## Rules

- Only list pages that exist and are publicly reachable. Never invent
  URLs, titles or descriptions.
- Keep descriptions truthful; do not add claims ("the #1…", ratings,
  prices) that are not on the linked page.
- State the adoption caveat honestly: emerging convention, no
  guaranteed effect on AI citations.
- Do not deploy or upload anything yourself unless the user asks and
  has given you a way to do it; hand over the reviewed file and the
  exact placement steps.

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
