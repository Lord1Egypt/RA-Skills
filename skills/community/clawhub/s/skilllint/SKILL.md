---
name: skilllint
slug: skilllint
version: 0.1.2
displayName: skilllint
license: MIT
homepage: https://github.com/Zoybzo/skilllint
summary: Agent Skill security and quality linter: 50 rules, 0-100 score, line evidence, JSON and CI gate.
description: Use when the user wants to check, audit, score, or review the safety and quality of Agent Skills (SKILL.md or AGENTS.md files), including prompt-injection, credential, remote-script, destructive-operation, and structure checks. 当用户想检查、审计、打分或修复 Agent Skill 的安全与质量时使用。
---

# skilllint — audit Agent Skills before you trust them

`skilllint` is a zero-dependency Node.js CLI that statically scans `SKILL.md`
and `AGENTS.md` files and reports line-numbered evidence with a 0–100 score
and a letter grade. It never executes the scanned content and makes no network
requests while scanning.

## When to use

Use this skill when the user:

- asks whether a skill or repository is safe to install;
- wants to review or score `SKILL.md` / `AGENTS.md` quality before publishing;
- needs a CI gate or a JSON report for a skill review;
- asks to fix findings such as prompt injection, credential access, remote
  code execution, or destructive operations.

Do not use it as a sandbox or as a substitute for reading a skill that performs
sensitive work.

## Requirements

- Node.js 20 or newer.
- Network access only when fetching the CLI with `npx github:Zoybzo/skilllint`;
  scanning itself is offline.

## Usage

Run the scanner against one skill directory, a repository, or a single file:

```sh
# Scan the current directory for SKILL.md and AGENTS.md files
npx github:Zoybzo/skilllint scan .

# Audit one skill and get machine-readable output
npx github:Zoybzo/skilllint scan path/to/my-skill --json

# Enforce a score threshold and fail on medium-or-worse findings
npx github:Zoybzo/skilllint scan skills --min-score 85 --fail-on medium

# When working from a checkout of this repository
node bin/skilllint.js scan skills/skilllint
```

Useful flags: `--json`, `--min-score <0-100>`, `--fail-on <critical|high|medium|low|info|none>`
(default `high`), `--ignore-rule <ids>`, `--exclude <pattern>`, `--quiet`,
`--version`, `--help`.

Exit codes: `0` passed, `1` a finding reached `--fail-on` or a file scored
below `--min-score`, `2` usage or I/O error.

## Reading the report

Each result shows the file path, grade, score, and findings formatted as
`severity ruleId path:line message`, followed by a snippet and repair advice.
The summary shows the average score and counts per severity.

- Weights: critical 40, high 20, medium 8, low 3, info 1; at most two findings
  per rule ID count in each file.
- Grades: A >= 90, B >= 75, C >= 60, D >= 40, F < 40.
- Common security IDs: `PI-001` hidden Unicode, `PI-002` hidden HTML comment,
  `PI-003` instruction override, `PI-006` credential exfiltration, `PRIV-001`
  credential path, `PRIV-002` privilege escalation, `EXT-001` remote
  pipe-to-shell, `EXT-003` download-and-run instruction, `DEST-001` root
  deletion, `DEST-008` force push.
- Common quality IDs: `Q-001` missing frontmatter, `Q-002` missing
  name/description, `Q-004` name does not match directory, `Q-005` description
  length, `Q-006` missing trigger, `Q-011` broken local reference.

Full rule list: [./reference.md](./reference.md).

## Triage and remediation

1. Confirm the verdict with `--json` and open each cited file and line.
2. Treat critical and high findings as blockers until reviewed. Fix hidden
   characters, concealed instructions, credential access, remote execution
   patterns, and destructive commands at the source.
3. For benign matches, add an inline suppression comment on the line above, for
   example `<!-- skilllint-disable-next-line Q-011 -->`, and explain why in the
   review.
4. Re-run the scan and attach the JSON report to the pull request or review
   notes.

## GitHub Action

The repository ships a composite action in [action.yml](../../action.yml) for CI
gates:

```yaml
- uses: actions/checkout@v4
- uses: Zoybzo/skilllint@main
  with:
    path: .
    fail-on: high
    min-score: 75
```

The action exposes `score` and `passed` outputs. See the repository README for
full inputs and outputs.

## Limitations

- Static regex and text heuristics can miss paraphrased or multi-step attacks
  and can flag benign mentions of risky operations.
- Findings are review evidence, not a proof of safety.
- The frontmatter parser handles a small YAML subset.
- `AGENTS.md` skips SKILL-only frontmatter checks.
- Suppress justified false positives with inline directives or `--ignore-rule`,
  and document each suppression.
