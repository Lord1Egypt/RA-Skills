# Changelog

## 0.1.0 - 2026-11-28 fix note (no version bump)

- Tests no longer trust the shipped sample files' modification times:
  keeper selection is newest-by-mtime, and copies/ZIP extraction reset
  mtimes, so the suite now stamps canonical mtimes on a temp copy.
  No behavior change. SKILL.md documents the mtime dependence.

## 0.1.0 - data re-verified 2026-11-17 (no code change)

- No dated external claims in the skill; lane re-checked, no new
  dedicated duplicate-cleaner skill found. Config unchanged.
- Tests re-run 2026-11-17: 27/27 green. No version bump.

## 0.1.0 - 2026-11-12

First release.

- CLI near-duplicate document finder: scans a folder for .txt, .md and
  .docx, groups documents by 5-word-shingle Jaccard similarity (default
  threshold 0.6), reports exact SHA256 groups separately.
- Keep recommendation per group with a stated reason (newest, longest,
  shortest path).
- Quarantine with a JSON receipt, never delete; one-command restore
  that refuses to overwrite.
- Chain grouping: a file joins a group through any member, even when
  its direct similarity to the keeper is below the threshold.
- Files under 50 words skipped; unreadable files listed, never crashing.
- Fabricated sample folder (12 files) with hand-computed similarities.
- 27 tests, hand-computed expectations, all green.
