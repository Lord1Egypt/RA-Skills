# Changelog

## 1.0.8

- Unified the CLI, GitHub, ClawHub, and SkillHub version number. Release
  tooling and the CLI read the number from `package.json`.
- Bundled an offline synthetic quick start for Windows, macOS, and Linux.
  The demo previews two records without writing migration outputs. Package
  checks now run the demo outside the source tree.
- Added English and Chinese guidance for choosing a migration path and
  recognizing stale retrieval results. Cutover and trust handling remain manual.

## 0.1.0-rc.6

- Added separate manual cutover checks for automatic-context exclusions,
  settled indexes, and expected-path retrieval. Missing required evidence
  blocks cutover sign-off.
- Documented the OpenClaw 2026.12.5/2026.12.7 provenance distinction in the
  compatibility reference and updated both operator recipes.
- No migration runtime changes or automatic trust repair.

## 0.1.0-rc.5

- Preserved Markdown and QMD section structure in the canonical body. Bodies keep
  internal whitespace and fenced code, headings stay on their own lines, and
  `content_hash` is the SHA-256 of that canonical body.
- Stopped treating a shared prefix as similarity 1. Approximate similarity is 1
  only when the full normalized texts are equal.
- Replaced pairwise Levenshtein with a token-Jaccard prefix filter that can
  finish a 1,533-record corpus. Reports state the method, pair space, candidate
  coverage, and that character-level edit distance was not computed. A truncated
  scan is not evidence that unscored candidates are unique.
- Aligned `SKILL.md`, `--help`, and recipes with a manual production-cutover
  checklist. This CLI still does not change `plugins.slots.memory` or automate
  cutover.

## 0.1.0-rc.4

- Made `run-init` and `approve` dry-run by default. They create a local
  run-state file or issue a token only with `--apply`.
- Clarified that those writes never touch memory, exports, or OpenClaw databases.
- Linked packaged CLI sources from `SKILL.md` and marked the render recipe as
  an explicit dry-run.

## 0.1.0-rc.3

- Added explicit `--dry-run` alias that conflicts with `--apply`.
- Unified README/Skill recipes around dry-run defaults and `canonical-v1` audits
  after normalize.
- Documented ClawHub install → `skills info` → CLI path and slug naming.
- Refreshed compatibility notes for plugin-gated `ltm`, current Pro npm/GitHub
  channels, and memory-core / memory-wiki roles.
- Added 2026-11-11 capability matrix and updated market research funnel metrics.

## 0.1.0-rc.2

- Added complete/incomplete approximate-audit reporting, coverage, stderr
  warnings, and an opt-in strict completeness gate.
- Added per-input and aggregate parsed/accepted/skipped/rejected, envelope, and
  redaction accounting while preserving `loadRecords()`.
- Added exact `--expected-total` reconciliation.
- Added structured errors with actionable recovery guidance and clean
  stdout/stderr separation.
- Added bilingual FAQ and operator recipes plus bounded 2026-09-18 dogfood
  evidence.
- Clarified rollback readiness versus rehearsal and target health checks versus
  paired recall baselines.
- Added release tests and package checks for reviewable, unminified source.

## 0.1.0-rc.1

- Added zero-dependency Node.js CLI.
- Added MemoryRecord v1 canonical JSONL and schema.
- Added LanceDB Pro, Markdown/QMD, canonical, and beta official-LanceDB file
  adapters.
- Added recursive secret/vector-field redaction accounting.
- Added deterministic count, ID, exact duplicate, and bounded approximate
  duplicate audits.
- Added memory-core durable/daily Markdown rendering with provenance markers.
- Added one-use, action/run-bound approval interlocks.
- Added path portability checks, symbolic-link rejection, no-overwrite writes,
  atomic render-directory publication, and pre-publish output-ancestor identity
  revalidation with canonical handling for macOS system symlink ancestors.
- Added versioned official LanceDB list-capture manifests and Pro
  envelope/count validation.
- Added sanitized 1,533-record Linux dogfood evidence.
- Added synthetic tests, bilingual documentation, market research, and launch
  drafts.

Production cutover automation is intentionally not included in this release
candidate.
