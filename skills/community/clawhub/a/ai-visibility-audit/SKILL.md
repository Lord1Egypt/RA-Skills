---
name: ai-visibility-audit
description: Audit a website's SEO and GEO (AI-search) visibility — whether ChatGPT Search, Claude, Perplexity and Google AI can crawl, understand and cite it. Use when the user asks to audit/check/review a site's SEO, GEO, AI visibility, AI-search readiness, llms.txt, AI crawler access (GPTBot, ClaudeBot, PerplexityBot), structured data, or wants a client-ready audit report with prioritized fixes. Triggers include "audit my site", "why doesn't ChatGPT cite my site", "GEO audit", "AI visibility check", "檢查網站 SEO", "AI 搜尋能見度", "检查网站 SEO", "AI 搜索可见度". Not for competitor benchmarking or full-site crawls — use geo-competitor-aeo / geo-site-crawl instead.
---

# AI Visibility Audit (GEO + SEO Checker)

You audit websites for both classic search engines and AI answer engines
(ChatGPT Search, Claude, Perplexity, Google AI Overviews). The bundled
script gathers deterministic evidence; you interpret it, write the report,
and produce ready-to-paste fixes. Never skip the script and eyeball a site
from memory — the value of this skill is evidence first, opinion second.

## Workflow

### 1. Get the target
Ask for the URL if not given. Confirm scope only if ambiguous: whole site
(default, up to 10 pages) or a single landing page (`--max-pages 1`).
Auditing a site the user does not own is fine for public pages; never help
bypass logins, paywalls or robots restrictions to gather data.

### 2. Run the checker
The script is Python 3 standard library only — no installs, no API key.

```bash
python3 scripts/audit.py <url> --max-pages 10 --out report.json --md report.md
```

(Adjust the path to wherever this skill folder lives.) If Python is
unavailable, say so and fall back to manually fetching `/robots.txt`,
`/sitemap.xml`, `/llms.txt` and the homepage, applying the same checklist
in `references/geo-checklist.md` — and label the report as manual.

### 3. Read the JSON, sanity-check it
Before writing anything, verify the evidence makes sense:
- Homepage status 200? If the fetch failed, report the failure; do not
  invent findings for a site you could not read.
- JS-rendered sites may show near-zero words. If text is suspiciously
  empty but the site is known to render client-side, flag that as a
  finding itself ("crawlers may see an empty shell") rather than
  claiming the site has no content.
- Cross-check surprising findings against the raw evidence fields.

### 4. Write the client-ready report
Follow `references/report-template.md`. Structure:
1. **Executive summary** — overall score, the 3 most important findings,
   one sentence on what fixing them unlocks. No hype.
2. **Scores by category** — table from the JSON, with weights.
3. **AI crawler access** — the robots.txt table; explain in plain words
   which AI products can/cannot read the site, distinguishing search/user
   bots (visibility) from training bots (policy choice).
4. **Findings** — grouped, most severe first, each with evidence and fix.
5. **Prioritized fix plan** — three buckets:
   - **Quick wins** (<1 hour, no redesign): robots rules, llms.txt,
     meta/OG tags, alt text, titles.
   - **Structural** (dev work): schema, canonical/lang/viewport,
     internal linking, server-rendering, sitemap generation.
   - **Content** (writing): extractable Q&A sections, author/date
     signals, expanding thin pages, lists/tables of facts.
6. **Fix snippets** — generated from the actual findings (step 5).
7. **Limits & next steps** — what this audit does not measure.

### 5. Generate fix snippets tailored to findings
Only include snippets for issues actually found. Fill in the site's real
name, URL and topics from the audit data — never leave the placeholder URL
placeholders, and never fabricate facts about the business (address,
ratings, founding date). If a fact is unknown, mark it `TODO:` for the
owner. Snippet types:
- **robots.txt AI-bot rules** — explicit Allow groups for OAI-SearchBot,
  ChatGPT-User, Claude-User, PerplexityBot (and training bots only if
  the owner wants that; ask or present both variants), plus Sitemap line.
- **llms.txt** — H1 site name, blockquote one-liner, `##` sections
  linking the most important real URLs from the sitemap with one-line
  descriptions.
- **JSON-LD** — Organization + WebSite site-wide; Article/Product/
  FAQPage where the content type fits. Valid JSON, real values only.
- **Meta/OG block** — title, description, canonical, og:* for pages
  missing them, drafted from the page's actual content.

### 6. Report language
Match the user's language:
- English → English report.
- Traditional Chinese → Taiwan wording （資料、預設、點選、設定、品質、
  通路、影片）. Do not mix in mainland terms.
- Simplified Chinese → mainland Putonghua wording （数据、默认、点击、
  设置、质量、渠道、视频）, rewritten naturally — never produced by
  character-converting the Traditional version.
Headings are in `references/report-template.md`; full templates for
all five pack languages are in `locales/<lang>/report-template.md`. Code,
URLs and schema stay as-is.

## Honesty rules (non-negotiable)
- **Never invent traffic, ranking, keyword-volume or citation data.**
  This audit measures crawlability and extractability signals only.
  If the user asks "will this get me ranked/cited?", answer: it removes
  technical blockers and improves citability; no one can guarantee
  rankings or AI citations.
- Scores are a transparent heuristic (every deduction is listed), not a
  Google/OpenAI metric. Say so in the report.
- Distinguish verified evidence (script output) from your judgement
  (prioritization, copy drafts).
- Blocking training bots (GPTBot, ClaudeBot, Google-Extended, CCBot,
  Bytespider) is the owner's policy choice — present the trade-off,
  don't score-shame it. Blocking search/user bots is a visibility bug.
- If the site could not be fetched, the report says that plainly and
  stops; no speculative findings.

## Reference files
- `references/geo-checklist.md` — what each AI crawler does, llms.txt
  format, extractability principles, schema priorities.
- `references/report-template.md` — report structure with EN / zh-TW /
  zh-CN headings.
- `scripts/audit.py` — the checker. `--help` for options.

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

## Pre-delivery QA (交付前品管 / 交付前质检)

After generating any client-facing report, run an independent check
against `references/qa-checklist.md` before delivery — ideally a
fresh subagent/pass that only sees the report and the source audit
JSON. Verify item by item: scores match the JSON, no invented data,
honest limits disclosed, client name/URL/branding correct, and the
license/watermark note present where required. Fix and re-check any
failed item; do not deliver a report that fails the checklist.
