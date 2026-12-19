# Client Report Template

Use this structure for the final report. Headings are given in English,
Traditional Chinese (Taiwan wording) and Simplified Chinese (mainland
wording) — pick the column matching the user's language and write the
whole report in that language.

| Section | English | 繁體中文（台灣用詞） | 简体中文（大陆用词） |
|---|---|---|---|
| Title | AI Visibility Audit | AI 能見度健檢報告 | AI 可见度检查报告 |
| 1 | Executive summary | 重點摘要 | 核心结论 |
| 2 | Scores by category | 各類別分數 | 各类别得分 |
| 3 | AI crawler access | AI 爬蟲存取狀態 | AI 爬虫访问状态 |
| 4 | Findings | 檢測發現 | 检查发现 |
| 5 | Prioritized fix plan | 修復優先順序 | 修复优先级 |
| 5a | Quick wins (<1 hour) | 快速修復（一小時內） | 快速修复（一小时内） |
| 5b | Structural fixes (dev work) | 結構性修復（需開發） | 结构性修复（需开发） |
| 5c | Content improvements | 內容改善 | 内容优化 |
| 6 | Ready-to-paste fixes | 可直接貼上的修復片段 | 可直接粘贴的修复片段 |
| 7 | Limits & next steps | 檢測範圍與下一步 | 检查范围与下一步 |

## Skeleton

```markdown
# AI Visibility Audit — <domain>
Date · Pages audited: N · Overall: XX/100

## 1. Executive summary
<3-5 sentences: overall state, the 3 biggest blockers, what fixing
them unlocks. No hype, no ranking promises.>

## 2. Scores by category
| Category | Score | What it means |
|---|---|---|
| Crawlability & AI access | /100 | Can AI/search crawlers reach and read the site |
| On-page SEO | /100 | Titles, descriptions, headings, canonical, OG |
| Structured data & entity | /100 | Schema that tells machines who/what you are |
| Content extractability | /100 | Whether facts are stated so AI can quote them |
| Technical basics | /100 | Status codes, speed, mobile, internal links |

## 3. AI crawler access
<table from JSON + one plain-language paragraph: which AI products
can read the site today, which cannot, and the training-bot choice>

## 4. Findings
### [CRITICAL] <title>
- Evidence: <from JSON, with URLs>
- Why it matters: <one sentence>
- Fix: <concrete action>
<repeat, most severe first>

## 5. Prioritized fix plan
### Quick wins (<1 hour)
- [ ] ...
### Structural fixes (dev work)
- [ ] ...
### Content improvements
- [ ] ...

## 6. Ready-to-paste fixes
<only snippets for issues actually found; real names/URLs filled in;
unknown business facts marked TODO>

## 7. Limits & next steps
- This audit checks public HTML, robots.txt, sitemap.xml and llms.txt.
  It does not measure rankings, traffic or keyword demand, and no
  score guarantees search placement or AI citations.
- JavaScript-rendered content may be under-counted.
- Suggested next steps: <apply quick wins, re-run audit, manual
  prompt testing in ChatGPT/Claude/Perplexity, Search Console check>
```

## Tone notes
- Write for a busy owner, not an SEO specialist: explain each technical
  term in half a sentence the first time.
- Every claim traces to script evidence or is labelled as judgement.
- Severity words stay consistent: Critical / Major / Minor / Info
  （嚴重／重要／輕微／資訊； 严重／重要／轻微／提示）.
