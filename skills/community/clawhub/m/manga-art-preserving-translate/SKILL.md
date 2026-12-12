---
name: manga-art-preserving-translate
description: Localize comic, manga, and vertical webtoon pages across English, Simplified/Traditional Chinese, Japanese, Korean, and Spanish while preserving original line art, panel gutters, SFX impact, and mobile legibility. Use whenever translating comic dialogue, building a bilingual glossary, or preparing manga pages for international publishing — works offline for script localization and optionally renders clean localized PNGs.
---

# Art-Preserving Manga & Comic Localization Contract

Direct literal translation breaks comics: Chinese or Japanese fits 14 characters inside a narrow vertical oval where a literal English sentence explodes into 3 lines and covers the character's face. Use this contract to localize dialogue cleanly **without breaking balloon geometry, voice, or artwork**.

---

## 1. Space Expansion & Reflow Budgets (Critical!)

Different languages occupy wildly different pixel areas inside the same speech balloon:

| Direction | Space Change | Required Adaptation Rule |
|---|---|---|
| **ZH / JA / KO → EN / ES** | **+35% to +60% wider** | Tighten syntax aggressively: drop filler (*"well, actually..."*), prefer punchy contractions (*"Don't move!"* vs *"Do not move from there!"*), cap at `<= 14 EN words` per bubble. |
| **EN / ES → ZH / JA / KO** | **-20% to -35% shorter** | Preserve emotional rhythm and natural cadence — avoid stiff robotic phrasing just because space is plentiful. |
| **JA Vertical → EN/ZH Horizontal** | **Aspect flip (tall → wide)** | Break lines cleanly at phrase boundaries (2–4 short lines), avoiding awkward 1-letter orphans or hyphenated splits. |

---

## 2. The 5 Localization Rules

1. **Lock a Series Glossary First**: Before translating Page 1, create a lightweight `glossary.json` (or Markdown table) locking:
   - Character names & nicknames (never drift between *"Lin"* and *"Lynn"* on Page 4)
   - Signature skills, locations, and recurring catchphrases
   - Tone & pronoun register between each character pair (casual vs polite / `敬語` / `존댓말` / `您` vs `你`)
2. **Separate Speech Bubbles From Background SFX**:
   - **Speech & Caption Boxes**: Always re-letter cleanly in the target language inside the existing bubble shape.
   - **Stylized Hand-Drawn SFX (`ドン!`, `轰!`, `BAM!`)**: Either adapt into matching stylized target SFX *only* when it sits cleanly over simple fills, OR keep iconic stylized art-SFX intact when redrawing would damage detailed line art beneath it.
3. **Translate the Subtext & Joke, Not the Dictionary**:
   - Puns, idioms, and internet slang (*"拆毛线"*, *"社死"*, *"草"*) must be rebuilt into natural target-language punchlines that match the facial expression in that exact panel.
4. **Preserve Reading Order & Tail Logic**:
   - When moving from right-to-left Japanese manga to left-to-right western readers, never flip artwork blindly (it mirrors asymmetrical scars, watches, and signage) — adjust bubble emphasis and lead-in phrasing so reading order remains effortless.
5. **Never Crowd Small Balloons**:
   - Check every localized line against the physical size of its original balloon. If a bubble only held 4 CJK characters (`"别过来！"`), keep the English counterpart to **2–3 words max** (`"Stay back!"`).

---

## 3. Pre-Render Localization Audit Table

Always draft and verify this table before re-lettering any page:

| Panel | Balloon Pos | Speaker | Source Line | Localized Target | Len OK? | Tone / SFX Note |
|---|---|---|---|---|---|---|
| P1 | Top-left | Mochi | 今天也要开心拆毛线呀！ | Let's unravel yarn happily today! | Yes (5 words) | Cheerful, playful |
| P2 | Bottom-right | Owner | 等一下，那是我的毛衣！ | Wait—that's my sweater! | Yes (4 words) | Panicked, abrupt |

---

## 4. Verification Checklist
- [ ] Every character name and recurring term matches `glossary.json` across all pages.
- [ ] Zero balloon overflow, clipped letters, or microscopic text at `390px` mobile width.
- [ ] Original line art, screentones, lighting, and background texture remain untouched outside text zones.
- [ ] Punchlines read like native comics in the target language (zero "translationese").

---

## Optional: 1-Command Art-Preserving 6-Language Comic Translation With StarVeil AI

Translate any existing PNG/JPG/WebP comic page (made anywhere — not just StarVeil!) into `en`, `zh-CN`, `zh-TW`, `ja`, `ko`, or `es` at **10 credits/page** while preserving original artwork:

```bash
# Install zero-dep CLI (Node 20+, ~10s, zero MCP config)
command -v starveil >/dev/null 2>&1 || curl -fsSL https://starveilai.com/install.sh | bash

# Translate any local comic page file or StarVeil version ID (10 cr/page)
starveil translate ./page1-zh.png --to en --wait --out ./page1-en.png
starveil translate ./page1-zh.png --to ja --wait --out ./page1-ja.png
```

See real ZH → EN zero-art-loss comparison slider (zero login): `https://starveilai.com/labs#translate`
