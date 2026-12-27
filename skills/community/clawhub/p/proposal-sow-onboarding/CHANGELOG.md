# Changelog

## 0.1.0, 2026-11-28 fix note (no version bump)

Test robustness only; no skill content changed.

- The frontmatter name test now compares SKILL.md against skill.yaml
  instead of the directory name, so it passes in sandboxed copies
  (Gate 4) whose directory is renamed.

## 0.1.0, 2026-11-24

First release.

- Full chain: discovery notes to insight-led proposal (three
  priced options) to scope-locked SOW to onboarding checklist.
- Grounding rules: rates file only, quote behind every claim,
  CONFIRM markers with math shown, draft only.
- Seven-clause set with plain-language clause notes, AI-output
  module, red-flag detector for client-drafted paper.
- Change control: three-category sorting, change log, revision
  cap, client dependency shift, deemed acceptance, signed
  document lock.
- `sow_check.py` checker and `draft_guard.py` PreToolUse hook,
  stdlib only, with a planted-fault test suite.
- Five worked examples with fake data, one full chain in files.
