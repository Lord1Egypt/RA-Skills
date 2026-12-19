---
name: answer-ready-content
description: Rewrite or write web content so AI answer engines (ChatGPT, Claude, Perplexity, Google AI) can extract and cite it — answer-first openings, question headings, scannable chunks, lists/tables, FAQ blocks, entity definitions, author/date signals — in English, Traditional Chinese (Taiwan wording) or Simplified Chinese (mainland Putonghua wording), with an extractability checker script. Use when the user asks to make an article/page more citable by AI, GEO content optimization, rewrite for AI search, add an FAQ, or check why AI answers don't quote their content. Triggers include "make this citable by ChatGPT", "rewrite for AI search", "GEO content", "answer-ready", "讓 AI 能引用我的文章", "改寫成 AI 搜尋好摘錄的格式", "加上常見問題", "让 AI 能引用我的文章", "改写成 AI 搜索好摘录的格式", "加上常见问题". Not for marketing calendars or social drafts — use geo-marketing-starter instead.
---

# Answer-Ready Content (Write So AI Answers Can Cite You)

AI answer engines quote passages, not pages. Content gets cited when a
single chunk directly answers a question, names its entities plainly,
and carries trust signals. Your job: restructure the user's content
into extractable chunks **without changing its facts or inventing new
ones**, then verify with the checker script.

Principles and a before/after example: `references/extractability-guide.md`.

## Workflow

### 1. Get the source and the goal

Ask for the article/page (file, URL, or pasted text) and what it should
be cited *for* — the questions readers actually ask. If the companion
ai-visibility-audit skill already produced findings for this page, use
them instead of re-diagnosing from scratch.

### 2. Check the current state

Python 3 standard library only — no installs, no API key. On Windows
use `py -3` instead of `python3`.

```bash
python3 scripts/check_extractability.py article.md --out before.json --md before.md
python3 scripts/check_extractability.py https://YOUR-SITE-URL/page --md before.md
```

Read the itemized findings; they are your rewrite checklist. Note the
score so you can show before → after.

### 3. Rewrite

Apply, in this order:

1. **Answer-first opening** — the first paragraph states the answer /
   definition / bottom line in 1–3 sentences. Background, story and
   throat-clearing move below it or get cut.
2. **Question headings** — H2/H3 phrased the way people ask
   ("How much does X cost?", 「如何…？」, 「为什么…？」), one question
   per section, each section self-contained enough to be quoted alone.
3. **Scannable chunks** — short paragraphs (roughly ≤150 words / CJK
   chars), steps and options as lists, comparisons as tables. A table
   row or list item should still make sense lifted out of context.
4. **Entity definitions** — define key terms explicitly at first use
   ("X is …", 「X 是…」, 「X 是指…」). Name entities in full instead of
   pronouns where a quoted chunk would lose the referent.
5. **FAQ block** — 3–6 real follow-up questions, each answered in
   1–3 self-contained sentences. Do not pad with questions nobody asks.
6. **Evidence** — real numbers with units, named sources, and links.
7. **Author / date** — visible byline and published/updated date
   (plus meta/schema if the user controls the page template).

Keep the user's voice and facts. Restructuring is the job; silently
changing claims, prices, or conclusions is not — flag anything you
think is wrong instead of fixing it in passing.

### 4. Never fabricate — use marked placeholders

Do **not** invent statistics, citations, quotes, study results, or
customer numbers to make content look evidence-rich. Where a number or
source would strengthen a chunk but the user has not supplied one,
insert a clearly marked placeholder for them to fill with real data:

- English: `[ADD REAL DATA: what is needed, with source]`
- 繁體中文：`[需補真實數據：需要什麼數據與資料來源]`
- 简体中文：`[需要补充真实数据：需要什么数据与数据来源]`

List every placeholder you inserted at the end of your reply so none
ships unnoticed.

### 5. Verify and hand over

Re-run the checker on the rewrite and report before → after score with
the remaining findings. If a finding cannot be fixed without user
input (missing data, no author to name), say so plainly rather than
gaming the checker.

## Multilingual output rules

Write each language version on its own terms — never produce one by
character-converting another:

- **English** — plain, direct; question headings in natural question form.
- **繁體中文 (zh-TW)** — Taiwan wording: 搜尋、網站、檔案、設定、資訊、
  常見問題、擷取. Check no mainland terms slipped in （视频→影片，
  软件→軟體， 默认→預設）.
- **简体中文 (zh-CN)** — mainland Putonghua wording: 搜索、网站、文件、
  设置、信息、常见问题、摘录. Check no Taiwan terms slipped in
  （影片→视频， 軟體→软件， 預設→默认）.

Same facts and structure across versions; idiom, examples and units
adapted per audience. Placeholders use the matching language form above.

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
