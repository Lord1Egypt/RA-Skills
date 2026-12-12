# Complexity Reduction Skill

A measurement-driven, scoped refactoring workflow for reducing cyclomatic or cognitive complexity without introducing helper, wrapper, API, or code-size bloat.

## Features

- **Authoritative Tool First** — Trusts the repository's ESLint, SonarJS, CodeScene, radon, gocyclo, or RuboCop tool; ships a zero-dependency JS fallback (`scripts/measure-js.js`) for approximate cyclomatic triage only.
- **Three Scope Modes** — Supports line-number findings (skipping full-repo scans and verifying line drift), Top-N queues, and bounded whole-module cleanup.
- **Per-Function Verification** — Tests and remeasures each function immediately from real terminal output before moving on.
- **Anti-Bloat Gates** — Prefers in-place restructuring (guard clauses, lookup tables) and rejects score-only 1-line wrappers or shifted warnings.
- **Explicit Blockers & Rollback** — Stops after 3 failed attempts or architecture blockers, reverting only uncommitted changes for the current function.

## Directory Layout

```text
complexity-reduction/
├── SKILL.md                 # Core skill workflow and rules
├── references/
│   └── javascript.md        # JS/TS complexity sources, patterns, anti-patterns, fallback usage
├── scripts/
│   └── measure-js.js        # Zero-dependency fallback cyclomatic analyzer (JS/TS)
└── README.md                # Installation and overview
```

## Installation

### User-Global Installation

Run from the root of your cloned `workhorse-ai-skills` repository:

```bash
cp -r skills/complexity-reduction ~/.agents/skills/
```

### Project-Local Installation

Run from your **target project's root directory**, replacing `<path-to-workhorse-ai-skills>` with the path to your cloned skills repository:

```bash
mkdir -p .agents/skills
cp -r <path-to-workhorse-ai-skills>/skills/complexity-reduction .agents/skills/
```

## Quick Start

1. Invoke the skill on a file, line-number warning, or Top-N complexity report.
2. When no project complexity tool exists for JS/TS, run the bundled fallback script from your target project's root directory (adjust the script path if installed globally under `~/.agents/skills/`):
   ```bash
   node .agents/skills/complexity-reduction/scripts/measure-js.js path/to/file.js --all --breakdown
   ```
3. Refactor one function at a time, running relevant tests and remeasuring after each function.

## Language Support

Works with any language that has an authoritative complexity tool or CI report (JavaScript/TypeScript, Python, Go, Ruby, etc.). The bundled `scripts/measure-js.js` is an approximate cyclomatic fallback for JavaScript/TypeScript only — do not adapt it into an ad-hoc analyzer for other languages without explicit user approval and tests.

## License

MIT — Part of [Workhorse AI Skills](https://github.com/cowcfj/workhorse-ai-skills) by cow chan.
