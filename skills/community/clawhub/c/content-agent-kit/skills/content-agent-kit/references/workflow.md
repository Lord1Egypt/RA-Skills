# Workflow reference

The kit works as a pipeline with explicit files and gates. A small edit can skip the full pipeline, but it cannot skip facts or fact guarding.

## Choose a route

| Situation | Route | Files to read or write |
|---|---|---|
| New idea with notes | Full pipeline | `notes.md` to `brief.md` to `sources.json` and `research.md` to `outline.md` to `draft.md` to `final.md` to `qa.md` |
| Existing draft needs a better version | Quick edit | Input draft, `final.md`, and notes |
| Existing final needs an audit | QA only | `final.md`, `brief.md`, `sources.json`, `qa.md` |
| Approved final needs more formats | Repurpose pack | `final.md`, `sources.json`, `repurpose/*.md` |
| No content yet, only a topic and a goal | Campaign plan | Idea bank, channel mix, calendar, briefs |

## Stage details

### 1. Brief

Write `brief.md` from `templates/<lang>/brief.md`. The brief has nine required sections: Objective, Audience, Format and channel, Language and register, Core message, Evidence and sources, Call to action, Constraints, and Success signal. Each must contain real answers, not template comments or placeholders.

Ask only questions whose answers change the output. If the user cannot answer, state a safe assumption under Constraints or leave one clearly marked gap. One core message beats three.

### 2. Research

Build `sources.json` and `research.md` from `brief.md` and `notes.md`. Use schema version 1. Every source names a clear license and how it was checked: provided, opened, abstract-only, or not-opened. Every claim names its type, status, and supporting source ids.

A claim that is not verified is removed from the claim ledger or marked `unverified`; `unverified` claims block workspace validation. Never cite from memory. See `research.md` and `data-claims.md`.

### 3. Outline

Write `outline.md` with one core point, a structure table mapped to claim ids, an opening that only fits this text, a closing on the last real point, gaps, and format notes. Choose one structure. If the outline needs a section without evidence, cut it or mark a gap.

### 4. Draft

Write `draft.md` using the format contract in `config/formats.json` and the guide in `formats-social.md`, `formats-longform.md`, or `formats-business.md`. Use `not-just-x` writing-from-notes guidance. Mark missing details as gaps. Run `node tools/kit.mjs lint`.

### 5. Edit and humanize

Write `final.md` with `not-just-x` Edit mode. Run the before-and-after check:

```
node tools/kit.mjs edit draft.md final.md --format <format> --mode content
```

Every changed fact needs a reason or must be undone. Every new anti-slop pattern must go. Do the required second pass from `not-just-x`. If the draft was already good, leave it alone and say so.

### 6. QA

Run `node tools/kit.mjs check final.md --format <format>`, `node tools/spelling.mjs final.md`, and the workspace validator. Check every claim against its source and every heading against the evidence under it. Write `qa.md` with a machine-readable decision line. PASS requires no blockers. Use REVISE for fixable defects and BLOCKED when facts, approval, or access are missing.

### 7. Repurpose

For each target format, choose one finding from `final.md` that fits the new format. Write a standalone file under `repurpose/<format>.md`. Do not copy the whole piece, add facts, or change numbers. Run `node tools/kit.mjs check` on each file. See `repurposing.md`.

### 8. Record and learn

When the author reports a correction, store the general rule in their own workspace, not in this public kit. When performance data arrives, treat it as evidence about a specific audience and channel. A few posts are clues, not laws.

## `content.json`

```json
{
  "schema": 1,
  "title": "Campaign or piece title",
  "language": "en",
  "format": "article",
  "channel": "blog",
  "register": "neutral",
  "targets": ["caption", "thread", "newsletter", "email", "script", "carousel"]
}
```

| Field | Allowed values |
|---|---|
| `language` | `en`, `id` |
| `format` | Any key in `config/formats.json` |
| `channel` | Any key in `config/channels.json` |
| `register` | `formal`, `neutral`, `relaxed`, `casual` |
| `targets` | Non-empty array of format keys to produce in `repurpose/` |

`node tools/kit.mjs init` creates this file. Edit it directly if the brief changes.

## Prompt assembly

`node tools/kit.mjs prompt <stage> --workspace <dir>` combines a prompt from `prompts/` with the workspace files, format contract, and channel profile. Use `--format`, `--channel`, `--lang`, `--register`, and `--targets` to override `content.json` for one run. The compiled prompt is portable: paste it into any agent that can write files, or send it to an agent with file tools.

## Campaign planning

Use `workflows/campaign-plan.md` when the user has no single piece yet:

1. List the audience, the decision they face, and the channels where they already spend attention.
2. Pick two or three content pillars tied to proof the author actually has.
3. Write ideas as one-sentence claims, each with a reader, evidence, format, and status.
4. Balance useful pieces, proof pieces, and asks. Choose a cadence the author can sustain.
5. Turn the next one or two ideas into full briefs. Do not plan twenty pieces before one ships.
6. Define one change to measure per experiment. Change one variable at a time.

## Failure modes

| Symptom | Fix |
|---|---|
| Draft feels thin | Return to research. Add one sourced fact or one first-hand detail, or shorten the piece. |
| Sources are all `not-opened` | Stop. Open them or ask the author for the facts. Do not write around a missing source. |
| Format lint fails late | Read the format contract before drafting. Use the template headings. |
| QA passes everything | Re-open the sources around each number and test every heading against its evidence. |
| Repurposed piece repeats the article | Choose one finding per format and rewrite for that reader. |
