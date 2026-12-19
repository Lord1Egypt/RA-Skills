# llms.txt Format Reference

Summary of the format proposed at <https://llmstxt.org>, plus practical
guidance for deciding what goes in the file. This is a summary, not the
spec — when in doubt, the proposal site wins.

## What it is

`llms.txt` is a Markdown file placed at a site's root
(`https://YOUR-SITE-URL/llms.txt`) that gives AI tools and agents a
curated, human-readable map of the site's most important content. It
complements `robots.txt` (crawl permissions) and `sitemap.xml` (an
exhaustive URL list for search engines); it replaces neither.

Adoption is emerging: some AI tools read it, the major AI search
engines have not committed to using it, and publishing one does not
guarantee citations or traffic. Treat it as a cheap, harmless signal —
not an SEO lever.

## Format

The file is Markdown with a specific structure, in this order:

1. **H1 (required, only one):** the site or project name.
   `# Acme Studio`
2. **Blockquote summary:** a short paragraph — what the site is, who
   it is for, key facts an AI may quote. Keep it factual, 1–3
   sentences.
   `> Acme Studio is a Taipei web-design studio for small clinics...`
3. **Optional free-text paragraphs:** extra context, notes, or
   instructions for AI readers. Keep it brief.
4. **H2 sections with link lists:** each `## Section` contains a
   Markdown list of links in the form
   `- [Page title](https://YOUR-SITE-URL/page): One-sentence description`
   The `: description` part is optional but recommended — it tells the
   reader why the page matters without fetching it.
5. **`## Optional` section (convention):** secondary material that can
   be skipped when context is limited (archives, changelogs, older
   posts).

Rules of thumb from the proposal:

- Link the Markdown version of a page (e.g. `/docs/intro.md`) instead
  of the HTML version when the site publishes one — it is cheaper for
  AI tools to read. The `.md` URLs follow the same link format.
- Use absolute URLs, canonical versions, no tracking parameters.
- Keep the whole file small enough to fit comfortably in an LLM
  context window — dozens of links, not thousands.

## What to include / exclude

Include (the pages you would hand a new hire on day one):

- Homepage, pricing, product/service pages
- Documentation, guides, and reference material
- About / contact / company facts (location, founding, team)
- The handful of articles that best show the site's expertise
- Machine-readable resources you want AI tools to find (API docs,
  OpenAPI spec, RSS feed) if they exist

Exclude:

- Login, account, checkout, cart, search-results and other
  session-specific pages
- Tag/category archives, pagination, author listing pages
- Duplicate, thin, outdated or superseded pages
- Anything behind a paywall or login (AI tools cannot read it either)
- Long tails of near-identical pages (every product variant, every
  city landing page) — link the index page instead

Descriptions: one informative sentence, written for a reader deciding
whether to fetch the page. No keyword stuffing, no unverifiable
superlatives, no prices/ratings that may go stale unless the site
commits to keeping the file updated.

## Example

The business below is fictional and shown only to illustrate format.

```markdown
# Acme Studio

> Acme Studio is a web-design studio in Taipei building booking
> websites for small clinics. Founded in 2019, serving 120+ clinics
> in Taiwan.

## Main

- [Acme Studio](https://YOUR-SITE-URL/): Overview of services and recent work.
- [Pricing](https://YOUR-SITE-URL/pricing): Fixed-price packages and what each includes.
- [About](https://YOUR-SITE-URL/about): Team, location and company history.

## Services

- [Clinic booking websites](https://YOUR-SITE-URL/services/booking): Online appointment booking with LINE reminders.
- [Website maintenance](https://YOUR-SITE-URL/services/maintenance): Monthly updates, backups and security checks.

## Docs

- [Getting started](https://YOUR-SITE-URL/docs/getting-started.md): How a project runs, week by week.
- [FAQ](https://YOUR-SITE-URL/docs/faq.md): Timelines, revisions and payment terms.

## Optional

- [Blog archive](https://YOUR-SITE-URL/blog): Older articles and announcements.
```

## Maintenance

Regenerate or hand-edit the file whenever important pages are added,
renamed or removed, and re-check that every link still returns 200. A
stale llms.txt full of dead links signals neglect to exactly the
readers it was written for.
