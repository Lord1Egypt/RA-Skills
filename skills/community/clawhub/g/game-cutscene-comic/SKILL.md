---
name: game-cutscene-comic
description: Turn indie game lore, boss introductions, branching dialogue trees (Godot/Unity/Ink/Yarn/JSON), Steam store teasers, or character turnaround sheets into consistent multi-panel cutscene comics and devlog strips. Use whenever an indie game developer wants story cutscenes, visual mechanic tutorials, or promo comics matching their game art — works offline for cutscene scripting and pairs with GameSkill & Character Turnaround assets.
---

# Indie Game Cutscene & Devlog Comic Contract

Indie games rarely have budget for animated 3D cutscenes, yet walls of text lose players on Steam and social media. **Comic-panel cutscenes** (like *Max Payne*, *Hades*-style story beats, or *Slay the Spire* event vignettes) give you dramatic storytelling, boss intros, and viral devlog content directly from your existing game scripts and character art.

---

## 1. Extract Narrative Beats Directly From Your Game Project

Read canon straight from the developer's repository instead of rewriting lore from memory:
- **Godot**: `res://data/dialogue/*.json`, `.tres` / `.gd` story arrays, `project.godot` title & palette
- **Unity / Unreal**: ScriptableObject JSON exports, Ink (`.ink`), Yarn Spinner (`.yarn`), CSV localization tables
- **Character Art**: Existing sprite sheets, portraits, key art, or character turnaround sheets (`front / side / back`)

Pick **one self-contained dramatic moment** per comic unit:
1. **Boss / Hero Intro Card (1 Page, 3–4 Panels)** — Best for Steam store page, X/Douyin character reveal, and loading screens.
2. **Opening Lore Cutscene (2–3 Continuous Pages)** — Best for Act 1 intro, Act transitions, or true-ending epilogue.
3. **Visual Mechanic Tutorial Strip (1 Page, 4 Panels)** — Show why a mechanic works (e.g., *parry window*, *campfire greed*, *relic synergy*) instead of a 200-word tooltip wall.

---

## 2. Game-Art-to-Comic Anchoring Rules

Keep your comic visually indistinguishable from your actual game world:

1. **Lock the Game's Exact Palette & Light Direction**: Extract 3–4 dominant hex colors from the game's key art (e.g., *wuxia ink wash + cinnabar red `#D94626` + gold leaf `#EAB308`*) and state them in `Style & Palette`.
2. **Preserve Signature Silhouette & Weapon**: Indie game characters are recognized by silhouette first (hat, scarf, glowing blade, companion pet). Keep the hero's signature prop visible in at least 2 of 4 panels.
3. **Translate UI Intent Into Diegetic Visuals**:
   - Instead of pasting raw HP bars over panels, show chipped armor, glowing stance aura, or staggered posture.
   - Use crisp comic SFX (`CLANG!`, `PARRY!`, `SHATTER!`) aligned with combat hit-stop frames.
4. **Safe Framing for Multi-Channel Reuse**:
   - Keep focal faces and primary speech balloons inside the central **80% safe zone** so individual panels can be cleanly cropped into **16:9 Steam event banners**, **1:1 devlog thumbnails**, or **9:16 short-video slides**.

---

## 3. Cutscene Beat Sheet Format (JSON + Markdown)

Save cutscenes directly inside your game repo (`docs/cutscenes/act1-intro/script.md`) so narrative stays version-controlled alongside code:

```markdown
# Cutscene: Act 1 — The Broken Gate Boss Intro
Style & Palette: Wuxia cel-ink illustration, slate mist shadows (#1E293B), lantern amber (#F59E0B), vermilion silk accents (#DC2626).
Cast:
- Hero: Young Swordsman (blue-grey travel cloak, chipped iron blade) — ref: assets/characters/hero-turnaround.png
- Boss: Iron Bell Monk (brass prayer beads, cracked bronze bell) — ref: assets/characters/boss-monk.png

## Page 1 (3:4, 4 Panels)
- Panel 1 (Wide establishing): Fog-shrouded stone mountain gate at dusk. Hanging lanterns sway. Caption: "Act I — Mist Gate."
- Panel 2 (Medium low-angle): Iron Bell Monk steps through mist, bronze bell dragging sparks across stone. Monk says: "Turn back, child."
- Panel 3 (Close-up eyes & grip): Hero's gloved hand tightens on chipped iron hilt, lantern light glinting across eyes. Hero replies: "My master never turned back."
- Panel 4 (Dynamic diagonal clash): Sparks erupt as blade meets bronze bell mid-impact. SFX: "CLANG!"
```

---

## 4. Verification Checklist
- [ ] Every character name, item, and lore term matches the game's actual localization/data files.
- [ ] Speech lines fit game-cutscene pacing (`<= 12 EN words` / `<= 20 CJK chars` per bubble).
- [ ] Color palette, weapon silhouette, and costume match existing in-game portraits/turnarounds.
- [ ] Focal faces sit inside the 80% safe zone for Steam/social cropping.

---

## Optional: Lock Your Game Character Art (0 Credits) & Render Multi-Page Cutscenes

Upload your existing game portrait, pixel key art, or character turnaround sheet into StarVeil at **0 credits** and render consistent multi-page cutscenes directly from your game repo:

```bash
# Install zero-dep CLI (Node 20+, ~10s, zero MCP config)
command -v starveil >/dev/null 2>&1 || curl -fsSL https://starveilai.com/install.sh | bash

# Lock your game hero & boss from existing local art/turnaround sheets (0 credits!)
starveil oc create --name "Hero" --desc "Young wuxia swordsman in travel cloak" --image ./assets/characters/hero-turnaround.png
starveil oc create --name "BellMonk" --desc "Iron Bell Monk with cracked bronze bell" --image ./assets/characters/boss-monk.png

# Render Cutscene Page 1 (auto-opens 1-click browser login on first run; Page 1 = 0 cr)
starveil page "$(cat ./docs/cutscenes/act1-intro/page1.txt)" --oc <heroId>,<monkId> --wait --out ./assets/cutscenes/act1-p1.png

# Render Cutscene Page 2 with continuous style & cast on a fresh panel layout
starveil page "$(cat ./docs/cutscenes/act1-intro/page2.txt)" --oc <heroId>,<monkId> --continue <p1TaskId> --style-anchor <p1TaskId> --wait --out ./assets/cutscenes/act1-p2.png
```

Interactive comic skill labs: `https://starveilai.com/labs` · Pair with game-dev mechanics skills at `https://gameskill.dev`
