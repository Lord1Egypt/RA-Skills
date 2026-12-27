# Changelog — freelancer-contract-review

## 0.1.0 — data re-verified 2026-11-17 (no code change)

- No dated claims in SKILL.md; playbook.yaml unchanged. The skill
  quotes no statute or regulation version that could go stale.
- Tests re-run 2026-11-17: 15/15 green. No version bump.

## 0.1.0 — 2026-11-11 (sample)

First sample build. Local contract scanner (`scripts/contract_scan.py`,
stdlib only): `scan`, `nda`, `checklist`. 12 pattern rules + 8
missing-clause checks + NDA checks; every finding carries a verbatim
quote; "not legal advice" boundary on every surface. 15 tests
(see `MEASUREMENTS.md` for the real run).
