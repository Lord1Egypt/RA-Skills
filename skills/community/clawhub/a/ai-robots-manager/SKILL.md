---
name: ai-robots-manager
description: Set a website's AI-crawler policy in robots.txt — allow or block GPTBot, ClaudeBot, PerplexityBot, OAI-SearchBot, Google-Extended, CCBot and other AI bots with open / search-only / closed presets, merging safely into an existing robots.txt without touching Googlebot, Bingbot or Sitemap rules. Use when the user asks to block AI training scrapers, allow ChatGPT/Claude/Perplexity to cite the site, write or fix robots.txt AI rules, or decide an AI crawler policy. Triggers include "block GPTBot", "stop AI training on my site", "let ChatGPT cite my site", "AI robots.txt rules", "封鎖 AI 爬蟲", "不要讓 AI 拿我的網站訓練", "讓 ChatGPT 能引用我的網站", "robots.txt AI 設定", "屏蔽 AI 爬虫", "不要让 AI 拿我的网站训练", "让 ChatGPT 能引用我的网站", "robots.txt AI 设置". Not for generating llms.txt or schema — use llms-txt-generator / schema-generator instead.
---

# AI Robots Manager (robots.txt AI-Crawler Policy)

You help the user choose and apply an AI-crawler policy for their site.
The bundled script does the merging deterministically; your job is to
explain the trade-off, get an explicit policy choice, and verify the
result live. Never apply a preset the user has not chosen.

## The one distinction that matters

AI crawlers split into two kinds (full table: `references/ai-bots.md`):

- **Search / user bots** — OAI-SearchBot, ChatGPT-User, Claude-User,
  PerplexityBot. They fetch pages to answer a user's question *right
  now* and cite sources. **Blocking these removes the site from AI
  answers.** If the user wants ChatGPT/Claude/Perplexity visibility,
  these must stay allowed.
- **Training bots** — GPTBot, ClaudeBot, Google-Extended, CCBot,
  Bytespider. They collect pages to train models. Blocking them is a
  policy choice about training data; **blocking training bots does not
  by itself remove AI-search citations**, and allowing search bots does
  not grant training rights.

Common misconception to correct gently: "block GPTBot" does not stop
ChatGPT citing the site (that is OAI-SearchBot / ChatGPT-User), and
"allow ChatGPT" does not require allowing GPTBot training.

## Presets

| Preset | Search/user bots | Training bots | Fits |
|---|---|---|---|
| `open` | Allow | Allow | Maximum reach; fine with training use |
| `search-only` | Allow | Disallow | Want AI citations, not training use (most common) |
| `closed` | Disallow | Disallow | No AI access at all; accepts losing AI citations |

## Workflow

### 1. Confirm the policy choice with the user — always

Before generating or changing anything, present the three presets with
the trade-off above in plain words and get the user's explicit choice.
If they said only "block AI", clarify whether they mean training only
(`search-only`) or everything including AI answers (`closed`) — these
are very different outcomes. Do not pick for them, and do not treat an
audit finding as consent to change the live file.

### 2. Generate / merge with the script

Python 3 standard library only — no installs, no API key. On Windows
use `py -3` instead of `python3`.

```bash
# Merge into the live site's existing robots.txt (404 = start empty)
python3 scripts/manage_ai_robots.py --preset search-only --url https://YOUR-SITE-URL --out robots.txt

# Merge into a local file
python3 scripts/manage_ai_robots.py --preset closed --file robots.txt --out robots.txt

# Generate a fresh file (no existing robots.txt)
python3 scripts/manage_ai_robots.py --preset open --out robots.txt
```

Guarantees of the merge: Googlebot / Bingbot / `*` groups, `Sitemap:`
lines, `Crawl-delay:` and comments are preserved; only the 9 AI bots'
Allow/Disallow rules are set. The change summary (added / changed /
unchanged per bot) prints to stderr — show it to the user and sanity-
check it against the chosen preset before deployment. Re-running with
the same preset is a no-op (idempotent), so it is safe to re-apply.

Caveats to state when relevant: robots.txt is a request, not access
control — well-behaved crawlers honor it, scrapers may not. Some
operators also offer opt-outs beyond robots.txt (e.g. Google-Extended
controls Gemini training/grounding use, separate from Google Search
indexing, which this file does not affect).

### 3. Deploy

The file must live at the **site root**: `https://YOUR-SITE-URL/robots.txt`
(not in a subfolder). How it gets there depends on the stack — static
host public folder, CMS plugin/SEO settings, or web-server config.
If the CMS auto-generates robots.txt, use its editor/filter instead of
uploading a file that will be overwritten, and paste the AI groups in.
Keep a copy of the previous version so the change can be rolled back.

### 4. Verify live

1. Fetch `https://YOUR-SITE-URL/robots.txt` and confirm the 9 AI groups
   match the chosen preset and the old Googlebot/Sitemap rules survived.
   (CDN/hosting caches may serve the old file for a while — check again
   rather than assuming failure.)
2. If the companion **ai-visibility-audit** skill is available, re-run
   it against the site and confirm its AI-crawler table now matches the
   intended policy.
3. Tell the user the effect is not instant: crawlers re-read
   robots.txt on their own schedule, so citations/training collection
   change over days, not minutes.

## Language

Reply in the user's language. For Traditional Chinese use Taiwan
wording （搜尋、網站、檔案、設定、封鎖）; for Simplified Chinese use
mainland Putonghua wording （搜索、网站、文件、设置、屏蔽）. Write each
on its own terms — never produce one by character-converting the other.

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
