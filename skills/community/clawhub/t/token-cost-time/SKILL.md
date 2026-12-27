---
name: token-cost-time
version: 0.2.2
description: "Estimate LLM task token usage, cost, and duration using rule-based classification and optional local profile data without external dependencies."
homepage: https://github.com/highnoonoffice/hno-skills
source: https://github.com/highnoonoffice/hno-skills/tree/main/token-cost-time
license: MIT-0
---

# token-cost-time

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the token-cost-time skill (ClawHub: highnoonoffice/skills/token-cost-time) to estimate LLM task token usage, cost, and duration.

1. Find the skill. If it is installed, open its folder (usually skills/token-cost-time/ or ~/.openclaw/skills/token-cost-time/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/token-cost-time so I can install it.
2. Read SKILL.md first, including "Safety Rules (always apply)". Do not open other files unless the task needs them.
3. Walk me through it one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language, including what the estimate and confidence number mean.
4. Check things read-only first: whether Node.js is installed, whether the CLI and source files this skill describes (cli/index.js, src/) are present in this install, and whether a local profile exists at ~/.token-cost-time/profile.json (read it, do not change it).
5. Before any write (recording a run, which updates the profile and appends to the execution log), any overwrite, or any delete of profile or log files, show me exactly what will be written and where, and wait for my explicit yes. Estimating and comparing models are read-only and need no confirmation.
6. When you finish, give me a short receipt: the estimate or comparison, the confidence, what was recorded and where (if anything), and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for every estimate, comparison, or recorded run.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Estimate the tokens, cost, and time to summarize this document with Claude Haiku."
   - "Compare three models for building a React component and tell me the cheapest."
   - "Record this finished run so future estimates get more accurate."
2. **Inspect the existing setup, read-only.** Check that Node.js is installed and whether `cli/index.js` and `src/` are present. Check whether `~/.token-cost-time/profile.json` exists and how many runs it holds, since that sets the confidence. If the CLI files are missing from this install, tell the user and point them to the project homepage for the source; do not invent estimates.
3. **Propose a short plan in plain language.** Say which command or function you will run (`calibrate`, `compare`, or `record`), which model or models, and whether anything will be written.
4. **Confirm before any write, overwrite, publish, send, or delete.** `record` writes to `~/.token-cost-time/profile.json` and appends to `~/.token-cost-time/execution-log.jsonl` (or next to a custom `--profile-path`). Show the values to be recorded and the target files, and wait for an explicit yes. Deleting or resetting profile or log files always needs its own yes.
5. **Execute and report a receipt.** Give the task class, estimated tokens, cost, and duration, the confidence, any files written and where, and the next step, for example "Estimated $0.0007 and about 4 seconds on claude-haiku-3, confidence 0.2 (cold start). Want me to record the real run afterward?"

## Safety Rules (always apply)

- **Read-only by default.** `calibrate` and `compare` only read the profile. Do not record a run unless the user asks.
- **Confirm before recording.** Show the model, task class, token counts, duration, and cost that will be recorded, plus the profile and log paths, and wait for an explicit yes.
- **No silent overwrites or deletes.** Never delete, reset, or replace `profile.json` or `execution-log.jsonl` without showing what is there and getting an explicit yes.
- **Keep sensitive text out of local data.** The profile and execution log can hold objective text. Avoid recording sensitive objectives or proprietary task details, especially if those files may be shared or backed up.

---

`token-cost-time` is a lightweight, dependency-free estimator for LLM task token usage, cost, and duration.

It uses rule-based task classification plus baseline priors and optional local profile data.

## Features

- Rule-based task classification (no LLM calls)
- Cost + duration estimation by model
- Confidence ramp from cold-start to learned profile data
- Quality confidence adjusted by retry behavior
- Local execution recording for continuous calibration

## Install / Run

From this module directory (these commands need the CLI and source files from the project repository, https://github.com/highnoonoffice/token-cost-time; if they are not in this install, say so before running anything):

```text
npm test
node cli/index.js calibrate --objective "summarize this document" --model claude-haiku-3
node cli/index.js compare --objective "implement a React component" --models claude-haiku-3,claude-sonnet-4,gpt-4o
node cli/index.js record --model claude-haiku-3 --task-class summarization --input-tokens 1340 --output-tokens 290 --duration-ms 4100 --cost 0.00071
```

## API

- `calibrate(objective, model, profilePath = null)`
- `record(executionData, profilePath = null)`
- `compare(objective, models, profilePath = null, sortBy = 'cost')`

Library usage example:

```text
import { calibrate } from './src/calibrate.js';
const result = calibrate('summarize this architecture memo', 'claude-haiku-3');
// result.taskClass => 'summarization'
// result.estimate.costUsd => estimated dollar cost
// result.confidence => 0.2 cold start, rises to 0.95 with 50+ recorded runs
```

If `profilePath` is omitted, profile defaults to:

- `~/.token-cost-time/profile.json`

Execution log defaults to:

- `~/.token-cost-time/execution-log.jsonl`

## Task Classes

- `summarization`
- `code_generation`
- `code_audit`
- `reasoning`
- `creative`
- `extraction`
- `conversation` (fallback)

## Notes

- ESM modules throughout.
- Node built-ins only.
- File paths are resolved with `os.homedir()` for cross-platform compatibility.

### Changelog

- **0.2.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt, a guided 5-step walkthrough, and Safety Rules at the top of SKILL.md. Fixed the frontmatter version, which read 0.1.3 in the 0.1.4 release; frontmatter and skill card now both say 0.2.0. Estimator behavior, API, and task classes unchanged.

### License

MIT-0. Copyright (c) 2026 @highnoonoffice. No attribution required.

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
