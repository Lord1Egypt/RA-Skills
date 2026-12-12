---
name: colocation-audit
description: Audit JavaScript and TypeScript project colocation boundaries. Use when Codex needs to validate colocation rules, or explain where shared files should move in a Node single-package repo or monorepo.
---

# Colocation Audit

Audit JavaScript and TypeScript project colocation boundaries by scanning local import graphs, detecting reach-ins across unrelated modules, and finding files that are placed broader up the tree than their real importer set requires. Use when Codex needs to validate colocation rules, review folder structure drift, run a reusable colocation lint check, or explain where shared files should move in a Node single-package repo or monorepo.

Run the bundled scanner before making structural recommendations about JS/TS file placement.

## Quick Start

From the skill root, run:

```bash
node scripts/scan-colocation.mjs
```

Typical examples:

```bash
node scripts/scan-colocation.mjs apps/mobile-bff/src/routes/auth
node scripts/scan-colocation.mjs apps/mobile-bff --format json
node scripts/scan-colocation.mjs . --fail-on error
```

Use collocated paths when referring to bundled resources:

- `./scripts/scan-colocation.mjs`
- `./scripts/scan-colocation-lib.mjs`
- `./references/rule-model.md`

## Workflow

1. Run the scanner against the package root or subtree you care about.
2. Read findings in two buckets:
   - `illegal-reach-in`: a file is too narrow for the importer set that uses it
   - `over-hoisted`: a file is broader up the tree than its importer set requires
3. Use the reported `requiredScope` and `suggestedMove` to decide the nearest valid home.
4. When wiring this into validation or linting, prefer `--format json`.

## Rule Model

The scanner validates colocation in both directions.

- Import legality:
  - a local file must not be imported from outside the scope that owns it
  - a local path must not escape the detected package root
- Placement minimality:
  - a file with one importer belongs next to that importer
  - a file with multiple importers belongs at the narrowest common scope of those importers
  - root modules that already live at the source root such as `src/*.ts` are allowed to stay there
  - nested modules under `lib`, `shared`, and `features` are treated as valid stable domains instead of being forced back toward route trees
  - private descendant folders such as `-components`, `-layout`, `-create`, and `-list` are owned by their parent scope

By default, test files do not count toward ownership decisions. Include them with `--include-tests` when you want test-only usage to influence placement.

## Config

Pass `--config <path>` to extend the defaults with a JSON file. The scanner supports:

- `projectSharedRoots`
- `privateDirPrefixes`
- `subtreeSharedDirNames`
- `subtreeSharedFilePrefixes`
- `promoteToProjectSharedAt`
- `ignore`
- `aliasOverrides`

See [rule-model.md](./references/rule-model.md) for the exact algorithm and config shape.

## Output Guidance

When summarizing results for the user:

- report the highest-signal `error` findings first
- collapse repeated findings by shared target file
- explain scope in plain language:
  - “used only by this route”
  - “shared only inside this subtree”
  - “shared across the package”

If the scan returns no findings, say so plainly and mention whether tests were excluded.
