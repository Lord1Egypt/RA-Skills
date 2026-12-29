# Full pipeline

Use when the user has an idea, notes, or a topic and wants a finished piece with a durable evidence trail.

## Before starting

- Choose language (`en` or `id`), primary format, primary channel, register, and repurpose targets. Ask only if the answer changes the work.
- Read `AGENTS.md`, `SKILL.md`, and `skills/not-just-x/SKILL.md`.
- Create a workspace:

```text
node tools/kit.mjs init ./campaign --lang en --format article --channel blog --title "Working title"
```

## Stages and gates

| Stage | Run | Output | Gate |
|---|---|---|---|
| 1. Brief | `prompt brief` with `content-director` | `brief.md` | One audience, one core message, evidence known, constraints set. |
| 2. Research | `prompt research` with `research-analyst` | `sources.json`, `research.md` | Every claim verified or user-provided; no unopened source cited. |
| 3. Outline | `prompt outline` with `outline-architect` | `outline.md` | Every section mapped to evidence; opening belongs to this text. |
| 4. Draft | `prompt draft` with `draft-writer` | `draft.md` | Format lint passes; gaps marked, not invented. |
| 5. Edit | `prompt edit` with `humanizer-editor` | `final.md` | `kit edit` check passes; changed facts explained or undone; second pass done. |
| 6. QA | `prompt qa` with `qa-editor` | `qa.md` | Decision is PASS. No blockers. |
| 7. Repurpose | `prompt repurpose` with `repurposer` | `repurpose/<format>.md` | Each target passes its own format check; no new facts. |

## Commands at each gate

```text
node tools/kit.mjs lint <format> draft.md
node tools/kit.mjs edit draft.md final.md --format <format> --mode content
node tools/kit.mjs check final.md --format <format> --mode content
node tools/spelling.mjs final.md
node tools/kit.mjs validate .
```

## Rules

- Do not start drafting before the brief has a core message and the evidence pack has no unverified claim you intend to use.
- Do not skip from draft straight to publish. QA is independent and returns PASS, REVISE, or BLOCKED.
- If QA returns REVISE, fix only the listed blockers, then re-run checks. If it returns BLOCKED, ask the author for the missing fact or approval.
- A human approves any external action: publishing, scheduling, sending, or tagging.

## Handoff

Return the finished `final.md` and `qa.md` first. Add at most three lines for gaps, suspect facts, or decisions. List the repurposed files separately.
