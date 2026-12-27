---
name: agent-skills-setup
description: >-
  Audits, diffs, migrates, exports, restores, or syncs AI coding IDE/CLI context —
  rules, Agent Skills, MCP servers, prompts, commands, workflows, agents, hooks,
  plugins, portable settings, user-authored memory, and `.env` secrets — across 90+ tools
  or machines via full-file copy, encrypted transfer archives + handoff prompts,
  `--redact-secrets`, and `0700`/`0600` secret handling without exposing values to LLM
  context. Always use when moving/backing up IDE setups across computers, restoring
  bundles with pre-import snapshots, checking config drift (`diff`), auditing workspaces
  for Git-tracked `.env`/MCP/manifest secrets, dangerous permissions (`bypassPermissions`,
  `danger-full-access`), credential helpers (`apiKeyHelper`), unreviewed hooks, broken
  symlinks, malformed JSON/TOML, or invalid `SKILL.md` (`doctor`), or adapting/syncing IDE
  configs (not for building new MCP servers, rewriting Git history, authoring new Skills,
  or writing fresh `AGENTS.md`/rules from scratch).
license: MIT
metadata:
  version: "0.19.0"
---

# Migrate AI Coding Context Safely

Use this skill with `python3 -B "<SKILL_DIR>/scripts/migrate_context.py"` and the per-IDE
reference files (`references/products/<id>.md`) indexed in [products.md](references/products.md)
so you can audit, diff, and migrate between any of 90+ AI coding tools cleanly without searching external docs.
When troubleshooting or auditing a workspace, run `doctor` first (it safely reports malformed JSON/TOML without exiting early).

## 1. Core workflow & invariants

1. **Full copy by default**: Always copy complete files and folders by value — never
   create symlinks unless the user explicitly asks for symlinked management.
2. **Verify the latest stable release before use**. Check the pinned commit SHA or archive
   digest against a trusted release record for `Luckycat133/skills-repo` and confirm
   `metadata.version`. For an unverified checkout, stop without opening or migrating secrets.
   Use the verified helper's `--help` for supported options. Never open the secret files
   (`.env*`, MCP configs or client credentials) in LLM context. The helper transfers values
   on disk, checks native ACLs on Windows, and uses private directories and files on POSIX.
3. **Strict scope & zero stray directories**: Never touch IDEs outside the user's
   requested source/target/profiles, and (outside `export-device`) never create staging
   or default backup directories (`.migration-review/`, `~/.agent-skills-setup-backups/`).
   Pass `--backup-dir <dir>` only when backups of overwritten targets are wanted.
4. **Progressive per-IDE loading**: For any task `A -> B`, look up canonical IDs in
   [products.md](references/products.md) and read ONLY `references/products/<a>.md` and
   `references/products/<b>.md` first (do NOT load all 90 files). Major multi-surface IDEs
   link category sub-files (`references/products/<id>/<topic>.md`) from `<id>.md` — open
   only the sub-file matching the category being translated. Use `inspect --list-profiles`
   to see all declarative built-in profiles supported by `migrate`, and combine generic
   `sync-skills`, `patch-mcp`, and `copy-files` for every other cataloged client.
5. **Script for lossless, Agent for lossy**: Use `--dry-run` for previews. Preview requests make no target changes. Whenever stdout reports `agent_handoff` items
   (non-1:1 rule triggers, restricted/TOML agents, hooks, incompatible commands), read the
   non-secret source plus [instructions.md](references/instructions.md) /
   [other-context.md](references/other-context.md) and adapt semantically yourself.

## 2. Generic script primitives

| Task | Command (`--dry-run` previews without writing; `--redact-secrets` replaces keys with env refs) |
| --- | --- |
| **List built-in profiles** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" list-profiles` (also `inspect --list-profiles`) |
| **Inspect inventory** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" inspect --workspace . --profiles all --summary` |
| **Doctor diagnostics (read-only)** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" doctor --workspace . --scope all --summary` (`--fail-on-issues`, `--format pretty|markdown|sarif`) |
| **Diff profiles (read-only)** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" diff --source <src> --target <dst> --workspace . --scope all` (`--fail-on-drift`) |
| **Migrate declarative profiles** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" migrate --source <src> --target <dst> --workspace . --scope all` |
| **Export computer** (folder or `--archive` + `--encrypt-passphrase-env` + `--handoff-prompt`) | `python3 "<SKILL_DIR>/scripts/migrate_context.py" export-device --profiles all --scope all --workspace . --output ~/context-transfer` |
| **Restore computer** (folder/`.tar.gz`/`.tar.gz.enc`; `--pre-backup-dir` snapshots target first) | `python3 "<SKILL_DIR>/scripts/migrate_context.py" import-device --input ~/context-transfer --target same --profiles <list> --pre-backup-dir ~/pre-snapshot --workspace .` |
| **Generic copy any Skill folder** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" sync-skills --src-dir <dir> --dst-dir <dir>` (or `--src-profile <p>`) |
| **Generic patch any MCP map** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" patch-mcp --src-file <f> --src-key-path <k> --dst-file <f> --dst-key-path <k>` |
| **Generic full-copy files/dirs** | `python3 "<SKILL_DIR>/scripts/migrate_context.py" copy-files --src <file_or_dir> --dst <file_or_dir>` |

## 3. References (1-hop)

- **Product catalog (90 per-IDE entry docs + progressive category sub-files)**: [products.md](references/products.md) -> `references/products/<id>.md` (and `references/products/<id>/<topic>.md` when present).
- **Generic semantics**: [instructions.md](references/instructions.md), [mcp.md](references/mcp.md), [other-context.md](references/other-context.md), [device-transfer.md](references/device-transfer.md), [discovery.md](references/discovery.md), [verification.md](references/verification.md), [CLI workflow](references/cli-workflow.md), [Registry v2](references/registry-v2.md).
- **Report templates**: [device-readme.md](assets/device-readme.md), [migration-report.md](assets/migration-report.md).
