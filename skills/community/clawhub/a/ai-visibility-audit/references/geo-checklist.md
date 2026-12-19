# GEO Checklist — AI crawler access, llms.txt, extractability

Background knowledge for interpreting audit results. Crawler behaviour
changes over time; treat this as a working model, and check vendor docs
when a client decision depends on a detail.

## The AI crawlers that matter

| Crawler | Owner | Role | If blocked |
|---|---|---|---|
| OAI-SearchBot | OpenAI | Indexes pages for ChatGPT Search | Site cannot appear in ChatGPT Search results/citations |
| ChatGPT-User | OpenAI | Fetches a page live when a user asks | ChatGPT cannot open your pages during a chat |
| GPTBot | OpenAI | Training data collection | Content not used for future model training (policy choice) |
| Claude-User | Anthropic | Fetches pages on behalf of Claude users | Claude cannot read your pages in chat |
| ClaudeBot | Anthropic | Training data collection | Policy choice, as GPTBot |
| PerplexityBot | Perplexity | Indexes pages for Perplexity answers | Site cannot be cited by Perplexity |
| Google-Extended | Google | Controls use in Gemini training/grounding products | Does **not** affect classic Google Search ranking; policy choice |
| CCBot | Common Crawl | Open web corpus, feeds many models/datasets | Policy choice |
| Bytespider | ByteDance | Training/data collection | Policy choice |

Key distinction for clients: **search/user bots = visibility** (allow
them unless you actively want invisibility); **training bots = consent**
(the owner decides; explain the trade-off — familiarity in future models
vs. control of content).

Note: robots.txt is advisory. Reputable AI vendors document that they
honour it; it is not a security mechanism.

## robots.txt pattern (allow AI visibility)

```
User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: Claude-User
Allow: /

User-agent: PerplexityBot
Allow: /

# Training crawlers — owner decides. Uncomment to opt out:
# User-agent: GPTBot
# Disallow: /
# User-agent: ClaudeBot
# Disallow: /
# User-agent: Google-Extended
# Disallow: /

Sitemap: https://YOUR-DOMAIN/sitemap.xml
```

## llms.txt format

A Markdown file at `/llms.txt` that gives AI systems a curated map of
the site (proposed standard, adopted by a growing number of doc/product
sites; not required by any engine, but cheap and increasingly read).

```markdown
# Site or Product Name

> One or two sentences: what this is, who it is for, what makes it different.

Optional short paragraph with key facts (pricing model, location,
founding, core features) stated plainly.

## Main pages
- [Page title](https://YOUR-SITE-URL/page): one-line description.
- [Pricing](https://YOUR-SITE-URL/pricing): plans and what each includes.

## Docs / Guides
- [Getting started](https://YOUR-SITE-URL/docs/start): ...
```

Rules of thumb: real URLs only, most important pages first, descriptions
written as facts an AI can quote, keep under ~100 links, update when
pages move. A `llms-full.txt` with full text of key docs is an optional
extension for documentation sites.

## Extractability principles (what makes AI quote you)

1. **State facts plainly and early.** First paragraph answers "what is
   this / who is it for / how much / where". AI systems lift
   self-contained statements.
2. **Question-shaped headings.** H2s phrased as the questions users ask
   ("How much does X cost?") match prompts and get extracted with the
   answer paragraph beneath.
3. **Structured facts.** Lists, tables, specs, prices, dates, steps.
   Structured content is extracted more reliably than prose.
4. **Entity clarity.** Consistent name, Organization schema with
   `sameAs` links to profiles, an About page that says who runs this.
   AI systems cite entities they can resolve.
5. **Authorship and freshness.** Named authors, visible publish/update
   dates, Article schema. Undated anonymous text reads as untrustworthy.
6. **Server-rendered text.** If the HTML shell is empty until JS runs,
   many crawlers see nothing. Main content must be in the initial HTML.
7. **One topic per page, descriptive titles.** Pages that answer one
   question completely beat pages that mention everything briefly.
8. **FAQ where genuine.** Real questions with concise answers, marked
   up as FAQPage. Do not fabricate Q&A for schema stuffing.

## Schema priorities

1. `Organization` (or `LocalBusiness`/`Person`) + `WebSite` — site-wide.
2. `Article`/`BlogPosting` for content, `Product`/`SoftwareApplication`
   for offerings, `Service` for agencies/freelancers.
3. `FAQPage` on genuine Q&A, `BreadcrumbList` on deep sites.
4. `sameAs` links to verified profiles; `logo`, `url`, `name` exact.

## What this audit cannot tell you
Rankings, traffic, keyword demand, backlink quality, or whether an AI
product will cite you. It verifies the technical preconditions:
crawlers can reach you, machines can parse you, and your facts are
stated extractably. Pair with Search Console / analytics / manual
prompt testing for the outcome side.
