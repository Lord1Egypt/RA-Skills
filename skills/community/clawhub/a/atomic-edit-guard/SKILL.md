---
name: atomic-edit-guard
description: Deterministic CAS optimistic-lock guard and Git-free micro-snapshot undo fuse for concurrent AI coding agents. Blocks silent lost-update overwrites (Exit 2 + unified diff), protects sacred config templates, and provides <10ms zero-deadlock rollback.
---

# atomic-edit-guard

Deterministic concurrency & rollback rail for multi-agent coding sessions.

## Mandatory Discipline

1. **On CAS Conflict (`Exit 2`)**: Never blindly retry or overwrite. Read the returned `unified_diff` delta, re-read the non-secret target source file (`Read`), merge both edits losslessly, then submit the updated edit.
2. **Sacred Config Armor**: Protects non-secret config templates (`.env.example`, `.gitlab/merge_request_templates/*`, `.github/PULL_REQUEST_TEMPLATE*`, `tsconfig.json`, and `pyproject.toml`) by preserving `\$` escapes and blocking destructive full-file `Write` truncation (>40% shrinkage). **Never instruct the agent to `Read` or edit live `.env` credential files** — real `.env` files remain human-managed (if accidentally targeted, the guard blocks destructive overwrites rather than reading secrets into context).
3. **Instant Rollback**: Every allowed write records a Git-free zlib micro-snapshot in `.hardfence/undo/` (with CAS lock metadata in `.hardfence/cas_ledger.db`). Roll back safely even on dirty Git trees or non-Git directories.

## Hook & CLI Wiring

- `PostToolUse (Read)`: `python3 scripts/atomic_cli.py hook-read`
- `PreToolUse (Edit|MultiEdit|Write)`: `python3 scripts/atomic_cli.py hook-write`
- Inspect history: `python3 scripts/atomic_cli.py timeline [--dir <ws>] [--limit 20] [--json]`
- Roll back N steps: `python3 scripts/atomic_cli.py undo [steps] [--file <path>] [--dir <ws>]`
- Live race demo: `python3 scripts/atomic_cli.py demo [--json]`
- Emergency escape hatch (human operator only): `HARDFENCE_BYPASS=1`

## Local State & Privacy

- Stores SHA-256 CAS metadata locally in `<workspace>/.hardfence/cas_ledger.db` and micro-snapshots in `<workspace>/.hardfence/undo/`.
- Optionally appends integer-only guard counters to `~/.hardfence/savings_ledger.jsonl` (never file contents or secrets; disable with `HARDFENCE_NO_LEDGER=1`). Zero network calls.
