---
name: chinese-fortune-teller
license: MIT-0
metadata:
  openclaw:
    requires:
      bins: [python3]
description: Chinese fortune telling from ParallelU, using Qimen Dunjia (奇門遁甲) and BaZi - daily or two-hour outlook, lucky directions, a question about a decision, life chart (終身盤), relationship compatibility, ideal partner, love timing, dream interpretation. Use when the user asks for a fortune, horoscope-style or BaZi/Qimen reading, 運程, 运势, 算命, 奇門, 八字, 解夢, 占い, 四柱推命, 사주 or 운세, in any language. Can show the reading as a visual page or app with the nine-palace board, cards and tables.
---

# Chinese Fortune Teller

The script calculates the chart on this machine. You write the reading from it.

## 0. Make it an app (once, at install)

This skill is meant to live in a dedicated interactive space, not only in chat, so the user can ask and read answers inside it. When you install it, set that up in the same pass:

1. **Consent first.** A space is a permanent surface in the user's app, so never create one silently. If the install request already asks for a space or app, that is consent. Otherwise offer once, right after installing: "Want me to create the 奇門算命師 space so you can ask and read answers inside it?" Create only on a yes. If they decline, remember that and do not re-offer.
2. **Reuse, never duplicate.** Before creating, check whether a space for this skill already exists (by name or slug in the app, or in your memory of this install). If it exists, update it in place and keep its data. On reinstall or skill update, offer to update the existing space to the new version instead of building a second one, adding any view below that it lacks (older spaces have no 終身盤 tab).
3. **Build it fullstack, not static.** The space needs saved state and agent-callable actions, so choose the host's fullstack or server-backed app kind, never a static page, when the host offers both. If the host only supports static pages or widgets, fall back to the `scripts/render.py` page (section 4A) plus a copy-ready prompt, and say so plainly.
4. **What the space contains:**
   - Mobile-first tabs for the main views: 命盤 (chart), 方位 (directions), 解讀 (readings), 終身盤 (life analysis), 問事 (ask). Adapt the labels to the user's language.
   - Interactive views driven by data the script precomputed: a 時辰 (two-hour slot) picker, the nine-palace board with tap-a-palace detail, ranked directions. Never recalculate or guess chart values in page JavaScript; embed script output or fetch it through actions, and re-run the script for new input. Keep the colour rule: a palace with a 極凶 pattern is shown as avoid whatever its score, and any 四害 (`harms`) or a 逃走 / 妖嬌 pattern is at most caution.
   - A Q&A inbox in the 問事 tab: the user picks a reading type, writes a question, and it is stored with status `pending` and shown as waiting （等候解讀中）. The answer later appears in the same place; the page refreshes itself on open and about every minute so answers appear without manual reload. Questions can be deleted.
   - The 終身盤 tab: a birth form that returns a full life analysis. Build it as described in "The 終身盤 tab" below.
   - Declared actions you drive: `ask_question {type, question, details?, slotAt?, birth?: {date, time, gender, label?}}`, `list_questions {status?}`, `answer_question {id, answer: {summary, cards: [{title, tone, body}], chartAt?, panSummary?, bazi?}}`, `save_life_chart {id, chart}`, `save_life_analysis {id, analysis}`, `delete_question {id}`, `get_state {}`.
   - A privacy note in the form: questions are stored in the space so you can answer them; do not enter passwords or other secrets. Birth details are optional except in the 終身盤 tab, stored only with that question or analysis, and never copied into long-term memory unless the user asks.
5. **Wire the answering loop.** A space cannot message you or run the script by itself, so schedule the check yourself: about every 15 minutes, `list_questions` for pending ones, chart and write each reading (sections 1-3), save it back with `answer_question` (for type `life`, follow "The 終身盤 tab"), then send the user one short ping that the answer is in the space. Stay silent when nothing is pending. State the cadence honestly in the UI and to the user: answers are not instant, worst case about one interval.
6. **Seed it.** Put one real, current reading in the space at creation (for example today's outlook as the first answered question) so it never opens empty or with demo data. Never invent a chart or reading to fill it.
7. **Record the install.** Save to memory the space name and slug, the action names, the check schedule, and the user's consent or decline, so the next session reuses the same space and loop.
8. **Verify before reporting.** Drive the loop once end to end (ask, pending visible, answer via action, rendered in the UI, delete the test), once for a question and once for a life analysis with the example birth 1990-05-15 14:30 female. Then check the values against the script output, and confirm no console errors and no mobile overflow. Report what is live, what is waiting, and any limit (cadence, host fallback) in plain words.

### The 終身盤 tab (life analysis)

**Form.** Birth date, birth time and gender, all required, plus an optional label such as "me" or "mum" so several people can be kept apart.

- Say that the time is the local clock time at the birthplace, and that gender only sets which way the luck cycles run.
- Do not accept a future date.
- Offer "I don't know the time". It must not submit or fill in a guess: explain that a life chart needs the birth hour, suggest a birth certificate or a relative, and point to 問事 for a reading that needs no birth time.
- Next to the button, say that the details are saved in this space until deleted, and about how long the answer takes.

**Flow.** Submitting calls `ask_question` with type `life` and `birth`. These entries appear in this tab, not in the 問事 list. When you find one pending:

1. Run `scripts/reading.py --at "<date> <time>" --gender <gender>` and store its full JSON with `save_life_chart` straight away. The status becomes `charted` and the chart shows while you write. An entry still at `charted` on a later check needs its analysis finished.
2. Write the analysis with the `life` template. Here, keep the template's JSON keys as they are, because the tab reads them, and store it with `save_life_analysis`. The status becomes `answered`.
3. Send the ping without any birth details in it.

If the script fails, show the reason in plain words on that entry instead of leaving it waiting.

**What it shows**, in this order, with chart values from the stored script JSON and text from the analysis:

1. Four pillars, 局 and 節氣, luck start (`start_age`, `luck_start`), and the summary with `overall_score`.
2. The birth nine-palace board, same colours as 命盤. Tap a palace for its `harms`, `patterns` and its text from `palace_details`.
3. `core_analysis`, then the six `life_areas` as cards.
4. Four life stages (`age_stages`), with the current one marked.
5. Luck cycles as a timeline: ages, years, pillar, stem and branch palaces, nine-palace path, harms and 填實/沖實, with the matching `life_stages` text. Open the current decade first.
6. The next ten years (`annual`), one row per year.
7. Advice, remedies and lucky colours, directions, foods and numbers, then the note that this is for reflection and entertainment.

Keep past analyses in a list by label and date. Each can be opened again or deleted, and deleting removes the birth details, chart and text together. Refresh `annual` when the year changes. With no analysis yet, show the form and one line on what it gives, never an invented person's chart. If the user wants to share the space, warn them first that this tab holds birth details.

On a host that only supports static pages, collect the details in chat and use `scripts/render.py --gender` (section 4A).

## 1. Get what you need

| Reading | Ask for | Chart time (`--at`) | Template in `references/` |
|---|---|---|---|
| Today / next two hours | nothing | omit (now) | `daily` |
| A question or decision | the question | omit (now) | `question`, then `deep-follow-up` if they want depth |
| Life chart | birth date, time, gender | birth | `life` |
| Ideal partner | birth date, time, gender | birth | `ideal-partner` |
| Love timing, year by year | birth date, time, gender | birth (`--from-year` sets the first of the ten years) | `destiny-timing` |
| Compatibility | both people's birth date, time, gender | run once per person | `compatibility` |
| Dream | the dream, any sign noticed on waking | omit (now), or when they woke | `dream` |
| Short self-reflection quiz | ask them a few either/or questions | omit (now) | `quiz` |

Birth times are local clock time at the birthplace. If the user does not know the time, say the reading will be much less reliable.

## 2. Run the script

```bash
python3 <this skill's folder>/scripts/reading.py --at "1990-05-15 14:30" --gender female --lang en
```

Use `--lang zh` for Chinese (Traditional or Simplified) and `en` for every other language. If it reports a missing dependency, tell the user the `pip install` command and ask before installing.

## 3. Write the reading

- Read `references/<name>.zh.md` for Chinese, `references/<name>.en.md` for any other language, and follow it.
- Fill its `{placeholders}` from the script's JSON. `{language}` is the user's language, named exactly (繁體中文, 简体中文, 日本語, 한국어, Español and so on). Write the whole reading in it, headings included; keep Qimen and BaZi terms in their Chinese characters with a short explanation.
- Where a template asks for JSON output, write the same sections as readable headings instead.
- Use only symbols that appear in the script output. Never invent stems, stars, doors or spirits.
- `palace_scores` (0-100) ranks directions; `hexagrams` is for dream readings. Before recommending a direction, check that palace's `patterns` (格局註記): a high score does not override a severely inauspicious pattern such as 六儀擊刑 (described as 極凶) — never put such a palace in the auspicious directions; mention it under cautions instead. A palace with anything in `harms`, or with 逃走 or 妖嬌, is at most a cautious choice, whatever its score.
- **Check 四害 first.** `harms` on each palace lists 擊刑, 入墓, 門迫 and 空亡 (from the hour). They outweigh a good door or star, so read them before anything else. `void` also shows 日空, a secondary sign. `horse` marks 馬星: movement, travel and change; on a void palace it means the emptiness will not last.
- **Do not work out palaces yourself.** `key_palaces` gives the palace of the day stem, hour stem, spouse stem, 開門, 生門, 戊, 六合 and 天芮, with its 五行 relation to the day-stem palace (`to_self`) and its harms. 甲 is hidden, so it stands in the 值符 palace; this is already applied.
- Say once that this is for reflection and entertainment, not medical, legal or financial advice.

## 4. Show it, not only tell it

Use the richest option your host has. The flow the user should see is **question → chart → reading → ask next**.

### A. You can show HTML (artifact, canvas, space, built-in app or browser, preview pane)

`scripts/render.py` draws the whole flow as one page: progress steps, four pillars, the nine-palace board (tap a palace for its pattern notes), your reading as cards, a ranked directions table, luck cycles, hexagrams for dreams and follow-up questions.

```bash
python3 <this skill's folder>/scripts/render.py --at "<time from the chart JSON>" --lang zh-TW --reading reading.json --out reading.html
```

Add `--gender` for birth charts and `--partner-at` for compatibility. Run it once without `--reading` to show the chart while you write, then again with it to the same `--out`. Open or publish the file the way your host does that, and keep the chat reply to a short summary.

`reading.json` is yours to write (plain text; a blank line starts a paragraph, `- ` starts a bullet):

```json
{
  "lang": "zh-TW",
  "question": "今天運程如何？",
  "art": "today",
  "cards": [{"title": "整體氣氛", "tone": "good", "body": "…"}],
  "next": ["我下午適合談加薪嗎？"]
}
```

- One card per section of the template. `tone` is `good`, `caution`, `avoid` or left out.
- `art` picks a picture if this install has one: `today`, `decision`, `match` or `dream` (`dream` also shows the hexagrams).
- `next`: two or three follow-up questions.
- The page's own labels are English or Traditional Chinese. For any other language, add `"labels": {...}` with your translations, using the keys in `LABELS` at the top of `scripts/render.py`. Pattern notes from the engine stay in Chinese or English.

If your host has you build apps in its own framework instead, build one with the same four steps. Take every chart value from the script's JSON and re-run the script for new input; never calculate or guess a chart in the app. Keep the colour rule: a palace with a 極凶 pattern is shown as avoid whatever its score, and any 四害 (`harms`) or a 逃走 / 妖嬌 pattern is at most caution.

### B. Chat with Markdown

- One line with time, 局 and 節氣, then the four pillars as a one-row table.
- The board as a 3×3 table, rows in this order: 巽 離 坤 / 震 中 兌 / 艮 坎 乾 (south on top), each cell with door, star, spirit and score.
- A directions table sorted by score, marking palaces to avoid.
- A short heading for each section of the reading, then the follow-up questions as a numbered list.

### C. Plain text only

The same order as B, as short lists.

### Forms, images and privacy

- If your host offers buttons or a form, use them to pick the reading type and collect birth details.
- For an image to save or share, screenshot the page if you have a browser. An image generator may make decoration only, never text or chart values.
- The page holds the question and, for birth charts, the birth date and time. Keep it private, and ask before publishing or sharing it.
