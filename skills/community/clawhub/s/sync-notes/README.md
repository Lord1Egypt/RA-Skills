# sync-notes

> End-to-end encrypted, bidirectional sync between an entire local notes vault (Obsidian, CloudNotes, plain Markdown) and a **Cloudflare R2** bucket — powered by [`rclone`](https://rclone.org/) `bisync` over an `rclone crypt` remote.

This is an [OpenClaw](https://openclaw.ai) / agent skill, backed by self-contained bash scripts you can also run directly or via `launchd` / `cron`.

[简体中文](./README.zh-CN.md)

---

## Why?

- 🔒 **Zero-trust storage.** Notes are encrypted client-side via `rclone crypt`. Cloudflare only ever sees ciphertext blobs and encrypted filenames.
- 🔁 **Real bidirectional sync.** `rclone bisync` propagates additions, modifications, and deletions in both directions with conflict markers (`conflict1`/`conflict2`).
- 📱 **Mobile-friendly.** Compatible with the [Remotely Save](https://github.com/remotely-save/remotely-save) Obsidian plugin (`filename_encoding = base64`), so mobile devices can share the same R2 bucket.
- 🛡️ **Safe for scheduled runs.** Atomic concurrency locking with stale-PID recovery, pre-flight conflict checks, non-zero error propagation, and rolling local backups.
- 🧰 **Self-contained.** All paths derive from the script location. Just `bash` + `rclone`.

---

## Layout

```
sync-notes/
├── SKILL.md                      # skill manifest & agent instructions
├── README.md / README.zh-CN.md   # user guides
├── config/
│   ├── rclone.conf.example       # template for the rclone remotes
│   ├── rclone.conf               # your real config (gitignored, chmod 600)
│   ├── .env.example              # template for non-rclone settings
│   ├── .env                      # your real settings incl. CLOUD_NOTES_PATH (gitignored, chmod 600)
│   └── filter.txt                # rclone filter rules (excludes .obsidian/, .trash/, .DS_Store, etc.)
├── scripts/
│   ├── setup.sh                  # interactive configuration wizard
│   └── sync.sh                   # main entry point / dispatcher
├── state/                        # bisync workdir & atomic lock (gitignored)
├── logs/                         # per-run + master logs (gitignored)
└── backups/                      # rolling local snapshots (gitignored)
```

---

## Requirements

- `bash` 3.2+ / 4+
- [`rclone`](https://rclone.org/install/) **v1.65+**
- A [Cloudflare R2](https://developers.cloudflare.com/r2/) bucket and an S3-compatible API token scoped to it
- A passphrase (and optional salt) for the `crypt` remote — **back it up offline**

---

## Quick start

```bash
# 1. Run the wizard — fills in CLOUD_NOTES_PATH, rclone.conf, and .env (chmod 600)
./scripts/sync.sh setup

# 2. Sanity check
./scripts/sync.sh status

# 3. Preview local vs remote differences (read-only)
./scripts/sync.sh diff

# 4. Establish the first-time baseline
./scripts/sync.sh init

# 5. Routine bidirectional sync (preview with --dry-run anytime)
./scripts/sync.sh bisync --dry-run
./scripts/sync.sh bisync
```

---

## Subcommands

| Command | Behaviour |
|---|---|
| `sync.sh setup` | Run the interactive setup wizard (writes `config/rclone.conf` and `config/.env` with `chmod 600`). |
| `sync.sh init [--force]` | First-run baseline (`rclone bisync --resync`). Refuses if a baseline already exists unless `--force` is passed. |
| `sync.sh bisync [--dry-run]` | Default. Bidirectional sync with atomic lock, pre-flight conflict check, rolling backup, and strict exit-code propagation. |
| `sync.sh diff` | Read-only check comparing local vs remote plus `bisync --dry-run` plan when a baseline exists. |
| `sync.sh ls [subpath]` | List decrypted remote files (respecting `config/filter.txt`). |
| `sync.sh download <glob> [--dry-run]` | Pull files matching `<glob>` from remote while preserving excludes in `config/filter.txt`. |
| `sync.sh upload <glob> [--dry-run]` | Push files matching `<glob>` to remote while preserving excludes in `config/filter.txt`. |
| `sync.sh status` | Show config validity, vault path, lock state, baseline state, conflict files, backup state, and recent logs. |

---

## Scheduled sync (macOS `launchd` / `cron`)

Because `CLOUD_NOTES_PATH` can live in `config/.env` and `sync.sh` enforces an atomic lock, you can schedule `scripts/sync.sh bisync` every 5 minutes via macOS `launchd` (`StartInterval: 300`) or `cron`.

> ⚠️ **Avoid overlapping sync jobs:** if your vault contains a shared subfolder such as `agents-knowledge-base/`, disable any separate scheduled job targeting that subfolder once whole-vault `sync-notes` scheduling is enabled.

---

## Conflict handling

`bisync` runs with `--conflict-suffix conflict1,conflict2`. If unresolved conflicts exist before a run or are created during a run, `sync.sh` exits with code `2` and lists every conflict file for manual review.

---

## License

MIT-0.
