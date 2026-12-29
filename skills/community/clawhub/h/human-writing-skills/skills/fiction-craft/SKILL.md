---
name: fiction-craft
description: Write and edit fiction or webnovels with grounded dialogue, physical and character continuity, and earned endings. Read only the relevant craft card; never inject time-card headings.
---

# Fiction & Webnovel Craft

Write observed, scene-driven fiction and webnovels where character goals, concrete details, and interpersonal pressure move the story forward.

## Workflow

1. **Anchor the scene before drafting**: Confirm POV character, what they want or risk right now, and what residue (object, unanswered line, injury, promise) carries over from the prior beat.
2. **Load only the reference card(s) the scene actually needs**:
   - Spoken scenes, negotiations, arguments, or voice differences -> [Dialogue Craft](./references/dialogue-craft.md)
   - Opening subject ownership, character intros, and timeline anchors -> [Opening Anchoring](./references/opening-anchoring.md)
   - Spatial layout, props, injuries, travel/capacity, or scene transitions -> [Scene Continuity](./references/scene-continuity.md)
   - Character knowledge limits, relationships, or power/capability tiers -> [Character Ledger](./references/character-ledger.md)
   - Checking scene/chapter endings for reflective tails or AI dissolves -> [Earned Ending](./references/earned-ending.md)
3. **Draft with pressure, not summary**:
   - Anchor relationship, subject ownership (`我公司的办公室`), and event timing (`去年年会老婆头一回陪我`) upfront—never dump a 4+ attribute spec-sheet opening or jump into a bare `年会那天` montage.
   - Let action, subtext, and natural spoken cadence carry emotion before naming it. Avoid stock melodrama ("倒吸一口凉气", "瞳孔骤缩", "嘴角勾起玩味"), repetitive `adverb+said` tags, or abstract AI shells ("某种/一丝/眼底闪过", *a flicker of*).
   - Write dialogue with emotional turns and register-fit particles/contractions — use a quick two-pass read-aloud check on spoken lines when drafting with compact models.
   - Never divide narrative prose with unrequested time/place mini-headings (`### 次日清晨`). Bridge scenes via prior residue and the first consequential action.
   - Do not force fragment runs, bodily tics, or open endings as fake "human" markers.
4. **Stop at the last earned consequence**: Cut terminal philosophical reflections, scenic fade-outs, or unearned future promises.

## Optional Tooling

If `human-writing` MCP or CLI is available, run `lint_text` (`--style fiction` or `webnovel`), `check_narrative_anchors`, and `check_dialogue_voice` to catch unanchored opens, bookish/flat dialogue, repetitive speech tags, and AI narrative shells. Otherwise verify directly against the loaded reference card.
