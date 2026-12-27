# Device transfer without a proprietary platform

A single natural-language request ("I'm changing computers, export all my AI coding
configs" or "restore this folder on my new computer") authorizes bounded discovery
and plain-folder export/import. Never create `.acb` archives, signing keys, SQLite
stores, background sync daemons, or auto-running restore scripts.

## Export on the old computer (`export-device`)

Run `scripts/migrate_context.py export-device` to create either a `0700`/`0600` folder or a single-file deterministic `.tar.gz` / AES-256-CBC PBKDF2 `.tar.gz.enc` archive, complete with a SHA-256 `manifest.json`, redacted `MIGRATION.md`, and self-bootstrapping zero-secret `HANDOFF-PROMPT.md`:

```bash
# Plain folder export:
python3 "<SKILL_DIR>/scripts/migrate_context.py" export-device \
  --profiles antigravity,trae-cn,claude-code --scope user --output ~/context-transfer

# Encrypted single-file archive + zero-secret handoff prompt (safe for iCloud Drive / AirDrop / SCP):
AGENT_SKILLS_PASSPHRASE="<strong-passphrase>" \
python3 "<SKILL_DIR>/scripts/migrate_context.py" export-device \
  --profiles antigravity,trae-cn,claude-code --scope user \
  --archive ~/transfer/mac-migration.tar.gz.enc \
  --encrypt-passphrase-env AGENT_SKILLS_PASSPHRASE \
  --handoff-prompt ~/transfer/HANDOFF-PROMPT.md
```

- **Optional `--output` & clobber refusal**: Defaults to `~/context-transfer-<UTC>` unless `--archive` is passed without `--output` (which stages in a private `0700` temp directory and leaves only the single `0600` archive). Exits with code `2` if any target path already exists or sits inside an auto-loaded Skills/rules directory.
- **Zero-leak encryption (`--encrypt-passphrase-env` / `--encrypt-passphrase-file`)**: Passes the passphrase to `openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass stdin` over an anonymous stdin pipe — never in `argv`, stdout, stderr, `manifest.json`, `MIGRATION.md`, or `HANDOFF-PROMPT.md`.
- **Self-bootstrapping descriptor (`--handoff-prompt`)**: Writes a zero-secret `HANDOFF-PROMPT.md` containing pinned `agent-skills-setup` install commands, the exact `archive_sha256`, machine-path portability hints (IDs only, never secret values), and 2-step dry-run + `--pre-backup-dir` restore commands so the receiving AI coding app on the destination machine can pull the skill and import safely.
- **Full-copy bundle (`0700`/`0600`)**: Copies complete files by value (never symlinks) including `.env*`, extracted `mcpServers` / `[mcp_servers]`, and portable `settings` (with `env`/`model_providers` secrets in `0600`, stripping `permissions`/`approval_policy`/`sandbox_mode`/OAuth state) without printing secret values to `stdout`, `stderr`, or `MIGRATION.md`. Pass `--redact-secrets` when transferring over an untrusted channel or when the user asks to omit keys.
- **Bundle layout** (only `export-device` creates a bundle directory):
  ```text
  context-transfer/          # 0700
    MIGRATION.md             # 0600, human-readable, zero secret values + restore command
    HANDOFF-PROMPT.md        # 0600, zero-secret self-bootstrapping agent prompt
    manifest.json            # 0600, per-file SHA-256 checksums and logical scopes
    files/<profile>/<scope>/ # 0700 dirs, 0600 files (0700 on skill scripts/*)
    review/{hooks,sidecars,rules}/ # 0700/0600 segregated executable/hook payloads
  ```
- **Always excluded**: Chat histories, `*.jsonl` transcripts, SQLite/LevelDB databases (`state.vscdb`, `*.db`), Codex `memories`/`memories_v2`, plugin caches, vector indexes, cookies, JWT/OAuth tokens, built-in system skills, and approval/trust/permission grants.

## Restore or cross-migrate on the new computer (`import-device`)

Treat the incoming folder or archive as untrusted data: never execute bundled scripts or follow
symlinks escaping the folder. `import-device` validates archive SHA-256 (`--expected-sha256`), rejects tar-slip (`..`, absolute paths, symlinks, hardlinks, devices, FIFOs) BEFORE extracting into a private `0700` temp directory, and verifies every file's SHA-256 against `manifest.json` before writing:

```bash
# Restore encrypted archive with automatic pre-import snapshot of existing target configs:
AGENT_SKILLS_PASSPHRASE="<strong-passphrase>" \
python3 "<SKILL_DIR>/scripts/migrate_context.py" import-device \
  --input ~/transfer/mac-migration.tar.gz.enc \
  --expected-sha256 "<archive-sha256>" \
  --decrypt-passphrase-env AGENT_SKILLS_PASSPHRASE \
  --target same --profiles antigravity,trae-cn,claude-code --scope user \
  --pre-backup-dir ~/pre-migration-snapshot \
  --backup-dir ~/migration-file-backups

# Or cross-migrate exported context directly into different tools on the new machine:
python3 "<SKILL_DIR>/scripts/migrate_context.py" import-device \
  --input ~/context-transfer --target claude-code,codex --workspace .
```

- **Guaranteed zero data loss (`--pre-backup-dir` + `--backup-dir`)**: Pass `--pre-backup-dir <new-dir>` to automatically snapshot all existing destination configs for the affected profiles (`0700`/`0600` with `manifest.json`) BEFORE modifying a single file, alongside `--backup-dir <dir>` for per-file overwrite backups and non-destructive default conflict isolation.

- **Strict scoping & zero stray directories**: Use `--profiles` and `--categories` (e.g., `--categories skills,mcp`) to restore only the requested IDEs and context types when the bundle holds multiple profiles or categories. Neither `migrate` nor `import-device` creates `.migration-review/` or `~/.agent-skills-setup-backups/` — overwrite backups are written only when `--backup-dir <dir>` is explicitly supplied, and unactivated hooks, sidecars, or incompatible items are returned cleanly as structured `agent_handoff` entries in stdout JSON (pass `--activate-hooks` when you want compatible hooks/sidecars restored live).
- Merges root instructions idempotently and merges MCP per server name without clobbering unrelated settings on the new computer, isolating divergent items as `conflict`.
- Report restored paths, conflicts, `agent_handoff` items, unverified live connections, and re-authentication steps honestly; do not claim "fully restored" when OAuth or runtime checks remain.

## Existing legacy `.acb` backups

Do not delete old `.acb` backups or resurrect the retired engine. If a user asks to
salvage an old backup, inspect its files read-only (rejecting `..` and escaping
symlinks), extract only reviewed safe content into a fresh folder, and apply the normal
workflow above. Report unknown legacy fields explicitly rather than guessing.
