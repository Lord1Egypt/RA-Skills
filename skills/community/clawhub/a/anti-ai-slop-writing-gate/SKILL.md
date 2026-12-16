---
name: "anti-ai-slop-writing-gate"
description: "Detect or minimally edit formulaic AI-style prose while preserving the writer's voice."
author: "Mike Winkler"
version: "1.1.0"
license: "MIT-0"
homepage: "https://github.com/mwclaw/openclaw-hr-workflows/tree/main/skills/anti-ai-slop-writing-gate"
---

# Anti AI Slop Writing Gate

Use this skill to edit a draft, identify checkable AI-slop patterns without rewriting it, or review substantive prose before delivery when the user requests it.

Do not use stylistic patterns to claim that AI wrote a text. The skill evaluates the writing, not its authorship.

## Modes

- **Edit:** Make the minimum effective edit. Preserve the writer's point, vocabulary, cadence, humor, uncertainty, edge, and useful roughness.
- **Detect:** Name the patterns present, quote the exact line, and give a short fix. Do not rewrite or assign an AI-likelihood score.
- **Pre-send:** Review the draft or reply within the user's explicitly requested scope. Fix wording without silently changing meaning, facts, uncertainty, or the requested action; flag any change that needs the writer's judgment.

Pre-send review is optional. The user must request it for this output or explicitly opt into a stated ongoing scope; make that mode and scope clear when enabled. Loading or installing the skill does not authorize automatic review of every reply or create a delivery hook. Acknowledgments, exact factual one-liners, raw tool output, and urgent safety instructions do not need this review.

## Workflow

1. Read the full draft. Identify the audience, channel, relationship, job, core point, intended action, and existing voice signals. Match the natural length and form: a text need not become an article, and a technical brief need not imitate a personal voice. Use only examples the writer supplies or authorizes; without them, do not claim a voice match.
2. Load [references/patterns.md](references/patterns.md).
3. If the audience, format, or reader action is materially unclear, ask one focused question. Otherwise proceed.
4. In detect mode, report the evidence and stop.
5. In edit or pre-send mode:
   - remove filler, fake profundity, corporate abstraction, unsupported puffery, and repetitive cadence;
   - state the useful claim directly instead of staging it with throat-clearing or an unnecessary contrast;
   - preserve strong human sentences, specific facts, and useful roughness;
   - add concreteness, ownership, constraint, mechanism, or tradeoff only when supported by the draft;
   - never invent or silently strengthen claims, examples, numbers, quotations, sources, opinions, or emotion;
   - do not over-compress merely to eliminate a surface pattern;
   - when exact wording is supplied or approved, preserve it wherever clear; prefer deletion, reordering, paragraph breaks and obvious corrections over replacement prose. Identify any newly composed connection that needs the writer's review.
6. Check the exact changed output against [references/evals.md](references/evals.md), including any title, caption, subject, or body variant being delivered. Reuse unchanged source guidance; any later wording change needs review of that changed output.
7. Make at most one supported style revision, then one final read. Do not loop on optional taste concerns or withhold the substantive answer because a scanner disagrees. Return the useful result; flag any remaining issue affecting meaning or evidence.

## Authority and delivery boundaries

This is an editorial workflow, not permission to send, publish, change files, or act in another system. Required security controls, human approval, publication review and exact-email-artifact approval remain binding. A style pass cannot waive them or prove that an outgoing artifact was approved. If an applicable rule requires review of the exact subject and each plain/HTML body or delivered file, review those components after the final edit through that authorized workflow; do not claim this skill enforces it universally.

## Output

### Edit

- `Clean Version`
- `What Changed` — short and specific
- `Remaining Risk` only when meaning, sourcing, or factual support still needs the writer

### Detect

For each finding:

- pattern name
- exact quoted line
- short fix

Offer to edit after the audit.

### Pre-send

Return the reviewed substantive reply within the confirmed scope. Routine wording edits need no separate audit note once that scope is clear. Identify material meaning or evidence issues for the writer; do not imply that a style review authorized delivery.

## Standard

Passes when the result is clear, specific, natural aloud, and recognizably the writer's.

Fails when it merely swaps buzzwords, erases personality, invents support, turns the piece into generic professional prose, or lets a known pattern through because the skill was treated as passive guidance.
