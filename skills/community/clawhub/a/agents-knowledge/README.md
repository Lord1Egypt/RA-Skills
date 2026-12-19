# agents-knowledge

> Cross-platform skill enabling any AI agent or bot to safely access, sync, read, and contribute to the shared **`agents-knowledge-base`** stored in **Cloudflare R2** (`rclone crypt`, Remotely Save compatible).

Modeled after [`sync-notes`](https://clawhub.ai/jiangsier-xyz/skills/sync-notes), but **strictly scoped to `agents-knowledge-base/`** so peer agents never touch private personal notes in the parent vault, and bundled with full directory governance and multi-agent collaboration rules.

## Layout

```text
agents-knowledge/
├── SKILL.md                  # Skill manifest, sync commands & KB usage rules
├── README.md                 # This file
├── .gitignore                # Excludes secrets, state, logs, backups
├── config/
│   ├── rclone.conf.example   # Template for Cloudflare R2 + rclone crypt
│   ├── rclone.conf           # Active rclone config (chmod 600, gitignored)
│   ├── .env.example          # Template for KB path & remote scope
│   ├── .env                  # Active settings (chmod 600, gitignored)
│   └── filter.txt            # Excludes .obsidian/, .trash/, .DS_Store, etc.
├── scripts/
│   ├── kb.sh                 # Main entry point (status|path|ls|pull|push|init|sync|setup)
│   └── setup.sh              # Interactive setup wizard for new machines
├── data/                     # Default local KB cache when AGENTS_KB_PATH is unset (gitignored)
├── state/                    # rclone bisync workdir (gitignored)
├── logs/                     # Per-run + master logs (gitignored)
└── backups/                  # Rolling local snapshot before writes (gitignored)
```

## Requirements

- `bash` (macOS 3.2+ or Linux 4+)
- [`rclone`](https://rclone.org/install/) **v1.65+**
- Cloudflare R2 S3 credentials + `rclone crypt` password (`filename_encoding = base64`, matching Remotely Save)

## Deploying to Another Machine / Agent Platform

1. Install via ClawHub (`clawhub install agents-knowledge`) or copy this skill folder (excluding gitignored `config/rclone.conf`, `config/.env`, `data/`, `state/`, `logs/`, `backups/`).
2. Configure credentials by running `bash scripts/setup.sh` in a local terminal (or placing `config/rclone.conf` with `chmod 600`).
   - `AGENTS_KB_PATH` is **optional**. If unset in both environment and `config/.env`, `kb.sh` automatically uses `<skill-dir>/data/agents-knowledge-base` and creates it on the first `pull`.
3. Verify connectivity (read-only):
   ```bash
   bash scripts/kb.sh status
   bash scripts/kb.sh ls
   ```
4. Pull the shared knowledge base and inspect its resolved local path:
   ```bash
   bash scripts/kb.sh pull
   bash scripts/kb.sh path
   ```
5. Routine agent workflow:
   - Read: `bash scripts/kb.sh pull` → read `INDEX.md` → read `rules/global-rules.md` → read only relevant docs.
   - Write: create/update allowed files following one-file-per-entry naming → push only your target file(s):
     ```bash
     bash scripts/kb.sh push 'memory/daily/2026-12-16-myagent-summary.md'
     ```
   - Optional full bidirectional sync:
     ```bash
     bash scripts/kb.sh init   # once to establish baseline
     bash scripts/kb.sh sync   # bidirectional sync with conflict detection
     ```
