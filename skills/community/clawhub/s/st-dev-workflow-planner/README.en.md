# Development workflow planner (dev-workflow-planner)

**Helps you work through one task step by step: asks a few short clarifying questions, turns requirements into clear steps with a verifiable result, gives a simple test-first checklist, edge cases and a definition of done. Written for people who are just getting started. Keywords: development plan, specification, steps, definition of done, review, TDD.**

Category: **agent-infra**. Version: 0.1.0. License: MIT.

## Demo

```bash
python3 scripts/dev_flow.py --demo
```

A full input/output example is in `examples/demo.md`.

## When to use

- you got a new task and do not know where to start;
- the brief is thin — questions must be collected before you start;
- you need a list of steps with a clear result, not a to-do list;
- before handing over, you need a short review checklist.

The skill turns on **on request only**: "make a plan", "break the task into steps",
"what should I ask the client". It does not rewrite your workflow and you do not need to
run it before every task.

## The route of one task

| Step | What happens | Why it helps |
|---|---|---|
| 1. Clarify | short questions about the brief, no more than 5 | so you stop guessing and stop doing extra work |
| 2. Plan | requirements become steps S1, S2… with a clear result | so you can see the order of work |
| 3. Check | one check per step, rule "check first, code second" | so you see the error right away |
| 4. Hand over | definition of done and a review checklist | so the task is finished, not "almost" |

## When NOT to use

- a review of existing code or a repository is needed;
- ready test cases for an agreed specification are needed — use `test-case-generator`;
- you are working on a big task and know your way around: just take the review checklist.

## Differences from neighbouring skills

| Skill | What it does |
|---|---|
| `test-case-generator` | given/when/then cases for a ready specification |
| `plan-verification-check` | requirements from a brief and gaps against acceptance criteria |
| `dev-workflow-planner` | task passport: questions → steps → test first → review → handover |

## Inputs and outputs

| Input | Type | Description |
|---|---|---|
| `--spec` | path | file with the brief or specification |
| `--text` | string | the brief text passed as an argument |
| `--demo` | flag | built-in example, no external files |
| `--format` | `md`\|`json` | output format, `md` by default |
| `--checklist` | `test-first`\|`review`\|`done` | print a single checklist |
| `--out` | path | write the report to this file |
| `input` | string | main skill input |

Output: a human-readable report (markdown, or json with `--format`); through the adapter — a JSON object with `data`, `warnings` and `errors`. Exit code 0 — success, 1 — input error, 2 — runtime error, 3 — unknown checklist.

## Example run

```bash
python3 scripts/dev_flow.py --spec task.md --out passport.md
```

## Output structure

| Section | Content |
|---|---|
| Clarifying questions | no more than 5 short questions about missing required sections: goal, requirements, constraints, acceptance criteria — each with a "why" |
| Steps | S1, S2… taken from requirements: type, verifiable result, check, order "check first, code second" |
| Test-first checklist | 9 points: red check → implementation → green check |
| Edge cases | numeric boundaries, branches, negatives, empty and big input, repeated run |
| Definition of done | tied to the sections that are filled in |
| Review checklist | 9 points before handover |
| If you are already experienced | one sentence: for big tasks, just go through the review checklist |

## Limits

- parsing is textual: sections are recognised by headings and synonyms, not by meaning;
- steps come from the "Requirements" section; if it is missing, the skill asks instead of guessing;
- checks in steps are formulations, not executable code;
- the skill writes no code and runs no tests.

## Safety

- writing is allowed only to the file given in `--out`; no other file is changed;
- `network: false` — network calls are blocked;
- secrets and keys are never read and never logged;
- `--dry-run` (a platform flag, not a script flag) writes nothing: report writing is disabled;
- system directories are never read, a path with `..` is rejected.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given by `--out` (the caller chooses it); no other files are created or changed;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Eval

- golden test: `tests/golden/dev-workflow-planner.json` (stdout sha256, exit code, stderr, runtime);
- smoke configuration: `evals/smoke.yaml`;
- current score: see https://st-skills.ru/trust/

## Install

```bash
# npm package @szhmi/st-skills@0.15.1
npx -y skills add Stason1985/st-skills --skill dev-workflow-planner -a claude-code
```

## Free and forever

The free tier is open to everyone, forever — no key and no card. A star and a review are not a
pass, but a bonus on top:

| Action | What you get |
|---|---|
| ⭐ A star on GitHub | +1 month of Pro |
| 📝 A review in the catalogue | Lifetime −50 % (promo code 19 950 ₽) |
| 🐛 A case or bug report | Pro forever |

Get the bonus: https://st-skills.ru/reward/

## License

MIT. See the `LICENSE` file.
