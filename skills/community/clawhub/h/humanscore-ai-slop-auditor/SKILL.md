---
name: humanscore-ai-slop-auditor
description: Audit articles, newsletters, and copy locally for AI cliches, robotic rhythm, em-dash overuse, and low burstiness—outputting a 0-100 Human Naturalness Score.
---

# HumanScore — AI-Slop & Natural Writing Auditor

Strip robotic AI fingerprints before you publish. HumanScore runs a zero-dependency Python 3 prose analyzer (`scripts/human_score.py`) locally on any `.md` or `.txt` draft to measure AI cliche density, sentence-length burstiness, formulaic transitions, and em-dash overuse.

## When to Use This Skill
- Editing blog posts, LinkedIn articles, newsletters, sales emails, or landing-page copy drafted with AI.
- Fixing stiff, generic prose (`"In today's fast-paced world"`, `"delve into"`, `"tapestry"`) so it reads like a real human expert.
- Checking rhythm and sentence variety before publishing.

## Workflow
1. Run the deterministic prose auditor on the draft file:
   ```bash
   python scripts/human_score.py <draft.md>
   ```
2. Review the **0–100 Human Naturalness Score**, verdict (`SOUNDS_GENUINELY_HUMAN`, `POLISH_FOR_NATURAL_VOICE`, or `HEAVY_AI_SLOP_DETECTED`), `burstiness_std_dev`, and `ai_cliches_found`.
3. Rewrite flagged passages using plain language, varied sentence lengths (mix 5-word punches with 20-word explanations), natural contractions, and concrete specifics—then re-run `human_score.py` until the draft scores **85+**.
