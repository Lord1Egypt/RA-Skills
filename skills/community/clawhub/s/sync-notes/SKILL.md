---
name: sync-notes
description: End-to-end encrypted bidirectional sync for an entire local Obsidian / CloudNotes vault with Cloudflare R2 using rclone (S3 + crypt). Triggered by `/sync-notes` or natural-language requests to sync, diff, list, download, or upload the full local notes vault. Supports atomic concurrency locking, dry-run previews, partial glob transfers, and optional scheduled sync (launchd / cron).
version: 1.1.0
metadata:
  {"openclaw":{"emoji":"☁️","requires":{"bins":["rclone","bash"]}}}
---

# sync-notes Skill

Sync the entire local notes vault (`$CLOUD_NOTES_PATH`, configured via environment variable or `config/.env`) with a **Cloudflare R2** bucket through an end-to-end encrypted **rclone crypt** remote. The skill is a thin orchestrator over a single bash entry point at `scripts/sync.sh`; the LLM translates the user's slash command or natural-language intent into the right subcommand.

## Trigger

Activate when the user:
- Starts a message with `/sync-notes` (with or without trailing arguments), **or**
- Asks in natural language to sync, update, diff, list, pull, or push the **entire** local notes / Obsidian / CloudNotes directory (e.g. "同步一下 CloudNotes", "更新整个笔记库", "对比本地和远端笔记差异", "把 CloudNotes 里的某个文件拉下来").

> **Scope note:** If the user only asks to read/write/sync the shared `agents-knowledge-base` subfolder, defer to the `agents-knowledge` skill when installed. Use `sync-notes` whenever the whole vault or personal notes outside `agents-knowledge-base/` are involved.

Examples:

| User message | Intent | Action |
|---|---|---|
| `/sync-notes` or `同步整个 CloudNotes` | full bidirectional sync | `sync.sh bisync` |
| `/sync-notes 试一下` or `先 dry-run 看看同步会改什么` | preview bisync without writing | `sync.sh bisync --dry-run` |
| `/sync-notes diff` or `对比本地和远端差异` | read-only diff check | `sync.sh diff` |
| `/sync-notes ls` or `列出远端笔记文件` | list remote files | `sync.sh ls [subpath]` |
| `/sync-notes setup` | run the configuration wizard | `sync.sh setup` |
| `/sync-notes init` | establish the bisync baseline (first run only) | `sync.sh init` |
| `/sync-notes status` | show config, lock, conflicts & last-sync info | `sync.sh status` |
| `/sync-notes 下载 welcome` | download files matching `welcome` | `sync.sh download '**welcome**'` |
| `/sync-notes upload daily/*.md` | upload glob | `sync.sh upload 'daily/*.md'` |
| `/sync-notes 把 ideas 目录拉下来` | download a directory | `sync.sh download 'ideas/**'` |

## How to interpret natural language

After stripping any `/sync-notes` prefix, classify the intent:

1. **Empty / general sync** ("同步", "更新整个 CloudNotes", "sync") → run `bisync` (add `--dry-run` if the user says "试" / "预览" / "dry-run").
2. Contains a recognised keyword:
   - `setup`, `配置`, `wizard` → `setup`
   - `init`, `初始化`, `baseline`, `重建基线` → `init` (only pass `--force` after explicit user confirmation)
   - `status`, `状态`, `信息` → `status`
   - `diff`, `check`, `差异`, `对比` → `diff`
   - `ls`, `list`, `列出`, `目录` → `ls [subpath]`
3. Mentions **download** intent (`下载`, `拉`, `pull`, `download`, `get`, `取回`):
   - Extract the target token(s) and convert to a glob (see "Glob rules" below).
   - Run `sync.sh download '<glob>'` (with `--dry-run` first if ambiguous).
4. Mentions **upload** intent (`上传`, `推`, `push`, `upload`, `send`):
   - Same as above with `sync.sh upload '<glob>'`.
5. Otherwise: ask the user to clarify; do not guess.

### Glob rules

Globs apply to *plain* (decrypted) paths while still respecting all exclude rules in `config/filter.txt` (such as `.obsidian/**`, `.trash/**`, `.DS_Store`).

- A bare keyword such as `welcome` becomes `**welcome**` (matches anywhere in path).
- A directory name like `ideas` becomes `ideas/**`.
- Paths already containing wildcards (`*`, `?`, `[`) are passed through unchanged.
- When in doubt, run `sync.sh download '<glob>' --dry-run` first and show the matches.

## Workflow contract

1. **First run ever:** `bisync` refuses to run until a baseline exists. Tell the user to run `sync.sh init` after confirming both sides are in the desired starting state.
2. **Concurrency lock:** write operations (`init`, `bisync`, `download`, `upload`) acquire an atomic lock (`state/.sync.lock`) with stale-PID recovery, preventing overlapping manual or scheduled runs from corrupting bisync listings.
3. **Backups:** before any real local-write operation (`bisync`, `download`, `init`), synced files in the local vault are mirrored to `backups/latest/` (single rolling copy). `--dry-run` skips backup.
4. **Conflicts:** `bisync` refuses to start if unresolved `*.conflict1*` / `*.conflict2*` files already exist, and exits with code `2` if new conflicts are generated. **Surface the conflict list to the user verbatim and ask which side to keep**—never auto-resolve.
5. **Failure propagation:** if `rclone bisync` exits non-zero, `sync.sh` logs the error and propagates the non-zero exit code so callers and schedulers can detect failures immediately.
6. **Logs:** every invocation appends to `logs/sync.log` and emits a per-run file `logs/<UTC-timestamp>-<cmd>.log`.

## Scheduled sync (Optional)

For automatic background syncing (e.g., every 5 minutes), run `scripts/sync.sh bisync` via macOS `launchd` (`StartInterval: 300`) or `cron`.

- Store `CLOUD_NOTES_PATH` inside `config/.env` so non-interactive schedulers do not depend on shell rc files.
- **Avoid overlapping schedulers:** if `sync-notes` syncs an entire vault that already contains `agents-knowledge-base/`, disable any separate scheduled job for `agents-knowledge` (e.g. `com.agents-knowledge.sync`) so two `rclone bisync` jobs never race on the same directory.

## Filesystem layout

```
skills/sync-notes/
├── SKILL.md                  # this file
├── README.md                 # English user guide
├── README.zh-CN.md           # Chinese user guide
├── config/
│   ├── rclone.conf           # active rclone config (created by setup, gitignored, chmod 600)
│   ├── rclone.conf.example   # template
│   ├── .env                  # local settings incl. CLOUD_NOTES_PATH (gitignored, chmod 600)
│   ├── .env.example          # template
│   └── filter.txt            # rclone filter rules (excludes .obsidian/, .trash/, .DS_Store)
├── scripts/
│   ├── sync.sh               # main entry point (dispatcher, chmod +x)
│   └── setup.sh              # interactive configuration wizard (chmod +x)
├── state/
│   ├── .sync.lock/           # transient atomic lock directory
│   └── bisync/               # rclone bisync workdir (listings + lockfiles)
├── logs/                     # rolling logs
├── backups/
│   └── latest/               # most recent local snapshot (single copy)
└── .gitignore
```

`scripts/sync.sh` derives every path from its own location (`$(dirname "$0")/..`); no absolute paths are hard-coded.

## Configuration

`CLOUD_NOTES_PATH` may be set either in `config/.env` (recommended, especially for `launchd`/`cron`) or exported in the shell environment (which takes precedence if set).

### `config/rclone.conf`

```ini
[r2-raw]
type = s3
provider = Cloudflare
access_key_id = <ACCESS_KEY_ID>
secret_access_key = <SECRET_ACCESS_KEY>
endpoint = https://<ACCOUNT_ID>.r2.cloudflarestorage.com
acl = private

[notes]
type = crypt
remote = r2-raw:<BUCKET>
filename_encryption = standard
filename_encoding = base64
directory_name_encryption = true
password = <OBSCURED>
# password2 = <OBSCURED>
```

### `config/.env`

```sh
CLOUD_NOTES_PATH="/absolute/path/to/your/vault"
RCLONE_REMOTE=notes
BACKUP_KEEP=1
RCLONE_EXTRA_FLAGS="--transfers=4 --checkers=8"
```

## Subcommands implemented by `sync.sh`

| Subcommand | Behaviour |
|---|---|
| `setup` | Run `setup.sh`; collects `CLOUD_NOTES_PATH`, R2 creds, and crypt password(s); writes `rclone.conf` and `.env` with `chmod 600`. |
| `init [--force]` | First-time baseline: `rclone bisync --resync`. Refuses to run if a baseline already exists unless `--force` is passed. |
| `bisync [--dry-run]` (default) | `rclone bisync $LOCAL notes:` with lock, pre-flight conflict check, backup (skipped on dry-run), and strict exit-code propagation. |
| `diff` | Read-only check of local vs remote differences plus `bisync --dry-run` preview when a baseline exists. |
| `ls [subpath]` | List decrypted files on the remote (respecting `config/filter.txt`). |
| `download <glob> [--dry-run]` | Pull matching files from remote while still honoring excludes in `config/filter.txt`. Backs up locally unless `--dry-run`. |
| `upload <glob> [--dry-run]` | Push matching files to remote while honoring excludes in `config/filter.txt`. |
| `status` | Prints config validity, vault path, lock state, baseline state, conflict files, backup state, and recent log entries. |

## Safety rules for the LLM

- **Never** write secrets into chat. If the user pastes secrets, move them into `config/rclone.conf` / `config/.env` (`chmod 600`) and keep them out of visible outputs.
- **Never** invoke `rclone` with `--config` pointing outside this skill.
- **Never** run `bisync` if `status` reports unresolved conflicts; ask the user first.
- **Never** run `init --force` without first running `diff` (or showing the impact) and confirming with the user.
- When `download`/`upload` glob match count is ambiguous, run with `--dry-run` first and show the list of matches.
- Before risky bulk changes, copy `backups/latest/` to `backups/manual-<UTC>/` first and inform the user.

## First-time onboarding

```
1. ./scripts/sync.sh setup     # fill in vault path + R2 + crypt creds
2. ./scripts/sync.sh status    # verify config & vault path
3. ./scripts/sync.sh diff      # preview local vs remote state
4. ./scripts/sync.sh init      # establish the bisync baseline
5. ./scripts/sync.sh bisync    # routine bidirectional sync
```
