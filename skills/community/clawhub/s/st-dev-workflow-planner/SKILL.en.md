---
name: dev-workflow-planner
description: "Helps you work through one task step by step: asks a few short clarifying questions, turns requirements into clear steps with a verifiable result, gives a simple test-first checklist, edge cases and a definition of done. Written for people who are just getting started. Keywords: development plan, specification, steps, definition of done, review, TDD."
license: MIT
---

# Plan one task (dev-workflow-planner)

If you are just getting started in development, a normal task looks like a mess:
"make it work". This skill turns it into a clear route of four steps.

## Why

| Step | What happens | Why it helps |
|---|---|---|
| 1. Clarify | the skill asks short questions about the brief (no more than 5) | so you stop guessing and stop doing extra work |
| 2. Plan | requirements become steps S1, S2, S3… with a clear result | so you can see what to do and in which order |
| 3. Check | every step gets one check and the rule "check first, code second" | so you are not afraid to break it and see errors right away |
| 4. Hand over | definition of done and a review checklist | so the task is finished, not "almost" |

## When to use

- you got a new task and do not know where to start;
- the brief is thin — questions must be collected before you start;
- you need a list of steps with a clear result, not a to-do list;
- before handing over, you need a short review checklist.

The skill turns on **on request only**: "make a plan", "break the task into steps",
"what should I ask the client". It does not rewrite your workflow and you do not need to
run it before every task.

## How to use

```bash
python3 scripts/dev_flow.py --spec task.md
```

```bash
python3 scripts/dev_flow.py --text "Goal: ... Requirements: ..." --format json
```

```bash
python3 scripts/dev_flow.py --checklist test-first
```

```bash
python3 scripts/dev_flow.py --spec task.md --out report.md
```

```bash
python3 scripts/dev_flow.py --demo
```

```bash
python3 scripts/dev_flow.py --self-test
```

## Example: from request to a ready step

Request: "I need the manager to upload leads from CSV into CRM without duplicates".

The skill asks (2 questions, not 20):

> 1. [Constraints] What limits it: deadlines, stack, access, budget? (why: so you don't promise what can't be done)
> 2. [Acceptance criteria] How will you know the task is done? (why: so you can hand it over without arguing)

And gives steps:

> ### S1. Uploading a CSV file of up to 1000 rows.
> - type: boundary
> - verifiable result: there is a green check confirming the requirement
> - check: check the boundary: 999, 1000, 1001
> - order: write the check first (it fails), then write the code (it turns green)

The idea: first you write the check "up to 1000 rows works, 1001 does not" and watch it
fail. Then you write the code and the check turns green. If the code is rolled back, the
check fails again. That is "test first".

## What it does

| Feature | Status |
|---|---|
| splits a brief into sections: goal, requirements, constraints, acceptance criteria and others | implemented |
| no more than 5 plain questions about missing required sections (goal, requirements, constraints, acceptance criteria), each with a "why" | implemented |
| splits requirements into steps with a verifiable result and a check | implemented |
| types each requirement: rule, branch, negative, error, boundary, time | implemented |
| test-first checklist: red check first, implementation second | implemented |
| edge cases: from the requirements plus empty input, big input and repeated run | implemented |
| definition of done linked to the sections of the brief | implemented |
| pre-handover review checklist | implemented |
| prints a single checklist on demand: `--checklist test-first\|review\|done` | implemented |
| output formats: markdown (default) and `--format json` | implemented |
| section "If you are already experienced": for big tasks the review checklist is enough | implemented |

## Differences from neighbouring skills

- **test-case-generator** gives ready given/when/then cases for an agreed specification.
  This skill comes first: the questions, the steps, the route of the work.
- **plan-verification-check** reports gaps between requirements and acceptance criteria.
  This skill is about the order of work: clarify → plan → check → hand over.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given by `--out` (the caller chooses it); no other files are created or changed;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success, passport built |
| 1 | bad input or missing file |
| 2 | runtime error (for example, the report could not be written) |
| 3 | unknown checklist in `--checklist` |

## When NOT to use

- you need a review of existing code or a repository;
- you need ready test cases for an agreed specification — use test-case-generator;
- you are working on a big task and know your way around: just take the review checklist.

## Limits

- parsing is textual: sections are recognised by headings and synonyms, not by meaning;
- steps come from the "Requirements" section; if it is missing, the skill asks instead of guessing;
- checks in steps are formulations, not executable code;
- the skill writes no code and runs no tests.

Portfolio block: dev — Dev & quality.
