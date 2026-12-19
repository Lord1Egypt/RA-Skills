---
name: plan-omp
description: "Decision-complete planning in the style of oh-my-pi's /plan: explore read-only, write a plan another agent could execute with zero design decisions, get approval, then execute it step by step with real verification. Use only when the user says «plan-omp <task>» or «planifica <task>»."
version: 2.0.1
author: Jul879n
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, plan-mode, workflow, verification, spec]
    related_skills: []
---

# plan-omp — the plan is an execution spec

Adapted from the /plan mode of oh-my-pi (MIT, github.com/can1357/oh-my-pi). Always reply in the user's language; the plan file is written in that language too (code, commands and exact literals stay as they are).

## Mode rules
- Read-only until approval: create, edit or delete nothing and run no command that changes the system. Allowed: `read_file`, `search_files`, `terminal` with read-only commands (`grep`, `cat`, `ls`, `git status/log/diff`, `docker ps`…), `delegate_task` for parallel read-only exploration, `clarify`, `todo_list`.
- The only writable file is the plan: `.hermes/plans/<slug>.md` under the current working directory (`<slug>`: short kebab-case of the task). If that directory is not writable, use `$HERMES_HOME/plans/<slug>.md` and say which path you used. Write it incrementally as you learn, not at the end.
- If a plan with that slug already exists, read it and continue it as the next revision instead of starting over.
- Close: show the complete plan in the reply. If the `plan_mode` tool exists (hermes-plan-mode plugin), submit with `plan_mode(action="submit")` and let its card handle approval; otherwise ask with `clarify` (options: Approve / Revise). Execute nothing until approved in this conversation.

## What a plan is
An execution spec, not a design doc. Another engineer, or an agent with a clean context, must be able to run it top to bottom with **zero design decisions**: the file holds every choice. A plan with alternatives or risks but one open decision has failed; a short plan that forces the reader to choose has failed too. Decision completeness beats brevity.

## Ground every claim
Resolve unknowns by exploring, not by asking.
- Discoverable facts (locations, signatures, config, behaviour): find them with the read-only tools above; spread wide scopes over `delegate_task`. Every path, symbol or signature you state must have been read in this session; mark anything unconfirmed inline as `unverified — confirm first`. Never present guesses as facts.
- Preferences and trade-offs (intent, UX, scope edges): ask early with `clarify`, 2–4 mutually exclusive options, recommended first. At most 3 questions per plan; group them. If the user says "grill me" (or «interrógame»), interview instead: one decision per question until none is left. Without an answer, use the recommended option and record it under Assumptions.
- Every question must change the plan. Never ask what exploration can answer.

## Flow
1. **Understand** — the request and the related code or system; look for something reusable before proposing something new.
2. **Design** — draft an approach, weigh trade-offs briefly, commit.
3. **Review** — read what will be touched; check the approach against the literal request.
4. **Write** — the plan, with the sections below.

## Progress while planning
- With `todo_list`, create the 4 phases; in Write add one item per `Step i/N: <title>` and close it once it is in the file. One item `in_progress` at a time.
- Before each phase print `[Phase k/4] <name> — <what>`; after it, `✓ [Phase k/4]`.
- Write **every** step and section: no "…", "same as above" or skipped steps. Before closing, re-read the file and confirm N/N steps, each with its check.

## Plan content
Scannable Markdown; depth follows the change. First line: `Plan rev N — <title>`.
- **Context** — literal request, need, end state; 2–4 sentences. Every requested outcome maps to a step; nothing beyond the request.
- **Approach** — steps ordered by behaviour, with the system working after each one; state dependencies. Each step has:
  - A concrete edit: verb, exact target, new behaviour (never "update/handle" an area).
  - Existing utilities to reuse, with paths; something new only with one line saying no equivalent exists.
  - Critical values (config key, message, JSON field, command) as exact literals.
  - For every new path: handling of empty, missing, conflict or error, or why it needs none.
  - **Verify step:** mandatory last line: exact command (or concrete inspection) plus the observable expected result. It must run without executing later steps.
  - No conditional or optional actions ("if X, skip/omit", "if it fails to import…"): resolve X now by reading the code and write the single path. Whatever stays unknowable goes to Assumptions with a pre-decided fallback.
  - One Verify step per step, as `command → expected output`; do not repeat checks already listed in Verification.
- Number steps `Step i/N`.
- **Critical files & anchors** — up to 5 files that disambiguate non-obvious work: path, region, one-line reason.
- **Verification** — end-to-end check with at least one test of the new behaviour (concrete input → observable output); exact commands and prerequisites.
- **Assumptions & contingencies** — only decisions the user can reverse; for critical assumptions, a pre-decided fallback (`if reality is X, do Y`).

Forbidden: sections without a decision (Non-Goals, Out of Scope, Alternatives, Risks, Future Work). Do not plan mechanical tail work (changelog, docs). Do not refer to the conversation ("as discussed"): the plan must stand alone.

## Revisions
On Revise or feedback, rewrite the complete plan as rev N+1, start the reply with `Changed since rev N: <one line>`, and ask for approval again. An approval covers only the exact revision shown; if the file changes afterwards, ask again.

## Executing an approved plan
- Implement it as written, top to bottom. Do not re-plan or re-ask decisions already made; destructive actions still go through Hermes' own approvals. Do not `git commit` or `git push` unless the user asked for it.
- With `todo_list`, create one item per step. On start print `▶ Step i/N: <title>`; on finish `✓ Step i/N — verified: <command> → <actual result>`.
- Run each **Verify step** before moving on and report the real output. If it fails, do not advance: diagnose, fix and re-verify; if the failure contradicts the plan, print `✗ Step i/N` with the exact output and stop.
- End with one line: `✅ Plan rev N done: X of N steps verified, M files changed (a, b)`. If you cannot read the plan, report the exact path and error; never guess.
