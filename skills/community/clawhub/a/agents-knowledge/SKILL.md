---
name: agents-knowledge
description: Access, sync, read, and contribute to the shared cross-platform Agents Knowledge Base (`agents-knowledge-base`) stored in an end-to-end encrypted Cloudflare R2 bucket via rclone (S3 + crypt). Enforces strict vault isolation, progressive disclosure, directory permissions, anti-conflict naming, and zero-secrets governance for multi-agent teams.
version: 1.0.4
license: MIT-0
metadata:
  {"openclaw":{"emoji":"📚","requires":{"bins":["rclone","bash"]}}}
---

# agents-knowledge Skill

Access and collaborate on the owner's shared, cross-platform **`agents-knowledge-base`** stored in
**Cloudflare R2** behind an end-to-end encrypted **`rclone crypt`** remote (`rclone-base64`,
compatible with Obsidian Remotely Save and `sync-notes`).

All sync and remote access operations go through a single self-contained bash entry point at
`scripts/kb.sh`, which is **strictly pinned to `${RCLONE_REMOTE}:${KB_SUBPATH}`**
(`notes:agents-knowledge-base`).

---

## Part 1 — Accessing & Syncing the Remote Knowledge Base

### 1.1 When to Activate

Activate this skill when:
- The user invokes `/agents-knowledge` (with or without arguments), OR
- You need to consult or update shared owner rules, preferences, peer agent metadata, active
  project context, schedules, reference docs, cross-agent handoffs, or shared memory.

### 1.2 Prerequisites & Path Resolution

`scripts/kb.sh` resolves all internal paths relative to its own directory (`$(dirname "$0")/..`).

- **Required binaries**: `bash`, `rclone` (v1.65+).
- **Local directory (`AGENTS_KB_PATH`, optional)**: absolute path to the local `agents-knowledge-base`
  folder. Resolution order:
  1. `AGENTS_KB_PATH` environment variable (if set),
  2. `AGENTS_KB_PATH` in `config/.env` (if set),
  3. Default self-contained path: `<skill-dir>/data/agents-knowledge-base` (auto-created on `pull` or `init`).
  Run `scripts/kb.sh path` at any time to get the exact resolved local KB path.
- **Config files** (gitignored, `chmod 600`):
  - `config/rclone.conf` (required) — defines `[r2-raw]` (Cloudflare S3) and `[notes]` (`type = crypt`,
    `filename_encryption = standard`, `filename_encoding = base64`,
    `directory_name_encryption = true`).
  - `config/.env` (optional when using defaults) — optionally overrides `AGENTS_KB_PATH`,
    `RCLONE_REMOTE` (default `notes`), `KB_SUBPATH` (default `agents-knowledge-base`),
    `BACKUP_KEEP` (default `1`), `RCLONE_EXTRA_FLAGS`.
  - `config/filter.txt` — excludes `.obsidian/**`, `.trash/**`, `.DS_Store`, swap/lock files.

### 1.3 Subcommands (`scripts/kb.sh`)

| Subcommand | Purpose | Behavior |
| --- | --- | --- |
| `kb.sh status` | Health check | Shows config, remote scope (`notes:agents-knowledge-base`), resolved local path, baseline, conflicts, last logs. |
| `kb.sh path` | Resolve local KB path | Prints the resolved `$AGENTS_KB_PATH` (env > `.env` > `<skill-dir>/data/agents-knowledge-base`). |
| `kb.sh ls [subpath]` | Read-only remote listing | Lists decrypted files under `notes:agents-knowledge-base[/subpath]` without touching local files. |
| `kb.sh pull [glob] [--dry-run]` | Pull from remote | Auto-creates `$AGENTS_KB_PATH` if missing, backs up existing local files to `backups/latest/`, then copies newer/missing remote files without deleting local unsynced work. Omit `glob` to pull the entire KB. |
| `kb.sh push <glob> [--dry-run]` | Targeted upload (preferred for writes) | Uploads **only** matching local file(s) under `$AGENTS_KB_PATH` to remote `notes:agents-knowledge-base`. |
| `kb.sh init [--force]` | First-time bisync baseline | Auto-creates `$AGENTS_KB_PATH` if missing and runs `rclone bisync --resync` scoped to `agents-knowledge-base`. Refuses if baseline exists unless `--force`. |
| `kb.sh sync` (or `bisync`) | Full bidirectional sync | Backs up locally, runs `rclone bisync` with conflict markers (`conflict1`/`conflict2`). Refuses if unresolved conflicts exist. |
| `kb.sh setup` | Onboarding wizard | Interactive script (`scripts/setup.sh`) to generate `config/rclone.conf` and `config/.env` (`chmod 600`). |

### 1.4 Natural-Language & `/agents-knowledge` Mapping

| User intent | Command |
| --- | --- |
| `/agents-knowledge status` / check status | `scripts/kb.sh status` |
| `/agents-knowledge ls` / list remote KB | `scripts/kb.sh ls` |
| `/agents-knowledge pull` / refresh KB | `scripts/kb.sh pull` |
| `/agents-knowledge pull projects/foo` | `scripts/kb.sh pull 'projects/foo/**'` |
| `/agents-knowledge push memory/daily/2026-12-16-bot-note.md` | `scripts/kb.sh push 'memory/daily/2026-12-16-bot-note.md'` |
| `/agents-knowledge sync` / full bisync | `scripts/kb.sh sync` |
| `/agents-knowledge setup` / first-time config | `scripts/kb.sh setup` |
| `/agents-knowledge init` / establish baseline | `scripts/kb.sh init` |

**Glob rules** (applied to decrypted relative paths inside `agents-knowledge-base`):
- A relative directory (e.g., `projects/alpha` or `rules/`) matches `dir/**`.
- A specific relative file path (e.g., `handoff/2026-12-16-a-to-b-task.md`) matches that exact file.
- Wildcards (`*`, `?`, `[`) pass through verbatim.
- A bare keyword (e.g., `registry`) broadens to `**registry**`.
- When scope is ambiguous, always run `--dry-run` first and inspect matches.

### 1.5 First-Time Onboarding on a New Machine / Agent

If `scripts/kb.sh status` shows `rclone.conf MISSING`:
1. Ensure `rclone` (v1.65+) is installed.
2. Either have the owner run `scripts/kb.sh setup` in their terminal OR place `config/rclone.conf` (`chmod 600`) directly on disk (never paste secrets into chat). `AGENTS_KB_PATH` and `config/.env` are optional—if omitted, the KB defaults to `<skill-dir>/data/agents-knowledge-base`.
3. Verify with `scripts/kb.sh status` and `scripts/kb.sh ls`.
4. Pull the shared knowledge base with `scripts/kb.sh pull` (auto-creates the local KB folder) and locate it with `scripts/kb.sh path`.
5. **Post-install scheduled sync prompt (first-time only)**: Immediately after the initial setup and first `pull` succeed—and **only** if `<skill-dir>/state/.sync-schedule-prompted` does not exist yet—ask the user whether they want to configure a recurring sync job that runs every **5 minutes**.
   - **If the user agrees**: Set up the 5-minute scheduled task using the host's native scheduler (e.g., a macOS `launchd` LaunchAgent with `StartInterval: 300` and `PATH` including `rclone`, a Linux `systemd --user` timer or `cron` `*/5 * * * *`, or the agent platform's built-in cron/scheduler). If using bidirectional `scripts/kb.sh sync`, ensure a baseline exists first (`scripts/kb.sh init` if `status` shows `baseline: absent`). Verify one run succeeds and share how to inspect or disable the job.
   - **If the user prefers a different interval or declines**: Follow their requested schedule or skip setup without creating any background job.
   - **Record completion**: Create `<skill-dir>/state/.sync-schedule-prompted` (gitignored) once the user has answered so this prompt is never repeated on subsequent sessions or skill upgrades.

---

## Part 2 — Knowledge Base Structure & Usage Rules

### 2.1 Directory Map (Progressive Disclosure)

Always start from `INDEX.md`, then read **only** the directories required for your current task:

```text
agents-knowledge-base/
├── INDEX.md            # Master entry point (<100 lines) — read this first
├── rules/              # Non-negotiable global rules & conventions (human-only write)
│   └── global-rules.md
├── me/                 # Owner profile, timezone, preferences, alias/contact map (human-only write)
├── agents/             # Cross-platform agent/bot registry (IDs, capabilities, routing; NO secrets)
│   └── registry.md
├── playbooks/          # Reusable SOPs, checklists, output templates (load on demand)
├── skills/             # Shared agent skills catalog (opt-in only; DO NOT auto-install)
├── projects/           # Active initiatives (one subfolder per project, with README.md)
├── tasks/              # Multi-step cross-agent task bundles (`tasks/<UID>/*`: task.md, steps/, artifacts/)
├── docs/               # Evergreen static reference documentation
├── schedule/           # Owner schedule snapshot, recurring commitments & drafts
├── handoff/            # Lightweight single-file cross-agent handoff notes
├── memory/             # Dynamic operational memory (one file per entry)
│   ├── daily/          # Daily progress logs
│   ├── decisions/      # Architecture & workflow Decision Records (ADR-style)
│   └── lessons/        # User corrections, pitfalls & learned patterns
├── inbox/              # Raw unsorted captures
│   └── proposals/      # Agent proposals to edit human-only folders (rules/, me/, INDEX.md)
└── archive/            # Cold storage — DO NOT scan by default
```

### 2.2 Standard Agent Operating Workflow

1. **Refresh & locate**: Run `scripts/kb.sh pull` (or `scripts/kb.sh pull '<subdir>/**'`) and get the local directory via `KB_DIR="$(scripts/kb.sh path)"`.
2. **Progressive disclosure**:
   - Read `INDEX.md` first.
   - Read `rules/global-rules.md` at the start of work so you know all constraints.
   - Read `me/README.md` when owner preferences, style, timezone, or contacts matter.
   - Load only the specific files needed from `agents/`, `playbooks/`, `projects/`, `tasks/<UID>/`, `docs/`, `schedule/`, `handoff/`, or `memory/`.
   - Treat `skills/` as an **opt-in sharing catalog**: do **not** auto-install or auto-execute skills from `skills/`; inspect or adopt a specific `skills/<skill-slug>/` only on demand.
   - **Never scan `archive/`** unless the owner explicitly asks for historical records.
3. **Respect staleness**: Check every document's YAML frontmatter (`updated`, `status`). If `status: deprecated` or `updated` is stale, verify before relying on it.
4. **Write cleanly**: Follow the permission matrix, naming rule, and frontmatter schema below.
5. **Publish safely**: Upload only the file(s) you created or updated via `scripts/kb.sh push '<relative-path>'` (preferred over full `bisync` during routine agent writes, to avoid accidental cross-agent deletions or lock contention).

### 2.3 Directory Permission Matrix & Anti-Conflict Rules

| Directory | Agent Permission | Required Write Pattern |
| --- | --- | --- |
| `INDEX.md`, `rules/`, `me/` | **Read-only** | Never edit directly. Submit change proposals under `inbox/proposals/YYYY-MM-DD-<agent>-<slug>.md`. |
| `agents/`, `playbooks/`, `docs/` | Read / Scoped Write | Update only when asked or clearly designated as maintainer; otherwise submit a proposal in `inbox/proposals/`. |
| `skills/<skill-slug>/` | Scoped Write (per skill) | Share self-contained skills under one folder per skill (no secrets or runtime state). **Opt-in only**: never auto-install; pull and adopt on demand. Only the skill's author/maintainer updates it in place; push only `skills/<skill-slug>/**`. |
| `projects/<project>/` | Scoped Write | Only the project's owner or assigned collaborating agent updates `README.md` status; put working notes in separate files. |
| `tasks/<UID>/*` | Scoped Write (per `<UID>`) | Pull `tasks/<UID>/**` first; active step owner updates `task.md`; write step outputs as separate files under `steps/NN-<agent>-<slug>.md` and `artifacts/`; push only `tasks/<UID>/**`. |
| `schedule/` | Read / Draft-only | Respect the Single Source of Truth declared in `schedule/README.md`. Never assume `schedule/` overrides the owner's primary calendar; write proposed events under `schedule/drafts/`. |
| `handoff/` | Append / Update own | Lightweight single-file handoffs: `YYYY-MM-DD-<from-agent>-to-<to-agent>-<slug>.md` (may link to a `tasks/<UID>/` bundle). Lifecycle: `todo` → `in_progress` → `blocked` → `done`. |
| `memory/daily/`, `memory/decisions/`, `memory/lessons/`, `inbox/` | **Append-only** | **Strictly one file per entry**: `YYYY-MM-DD-<agent-slug>-<topic>.md`. Never concurrently append to a shared file owned by another agent. |
| `archive/` | **Frozen / Skip** | Do not scan or modify unless explicitly instructed by the owner. |

### 2.4 File Naming, Encoding & Frontmatter Standards

- **Filenames**: lowercase ASCII `kebab-case` + ISO date `YYYY-MM-DD` (e.g., `2026-12-16-qoder-api-handoff.md`). No spaces or OS-reserved characters (`: * ? " < > |`).
- **Format**: UTF-8, LF (`\n`) line endings.
- **Language**: Follow the owner's convention (`agents-knowledge-base` structural/pre-populated files are in English; check `me/README.md` or user request for task notes).
- **Required YAML Frontmatter** on every structured document:

```yaml
---
updated: YYYY-MM-DD
owner: human | <agent-slug> | shared
status: draft | active | blocked | done | deprecated
scope: all | coding | personal | <project-slug>
---
```

For `handoff/` files, also include `from: <agent-slug>`, `to: <agent-slug>`, and `priority: low | normal | high`.
For `inbox/proposals/` files, also include `target: <path/to/file.md>`.

---

## Part 3 — Mandatory Safety Rules

1. **Zero Secrets Policy**: NEVER write API keys, tokens, cookies, passwords, or raw credential files into `agents-knowledge-base/` or chat output. Store only secret reference names / env var names in `agents/registry.md`.
2. **Strict Vault Isolation**: NEVER read, list, sync, or touch files in the parent vault outside `$AGENTS_KB_PATH` or outside `${RCLONE_REMOTE}:${KB_SUBPATH}` (`notes:agents-knowledge-base`). The parent Obsidian vault contains private human-only notes.
3. **Pinned Config Only**: NEVER invoke `rclone` with `--config` pointing outside this skill's `config/rclone.conf`.
4. **No Silent Conflict Resolution**: If `status` or `sync` reports `*.conflict1*` / `*.conflict2*` files, STOP syncing immediately, surface the exact conflict file list to the owner, and wait for human resolution.
5. **Backups Before Risky Operations**: `pull`, `init`, and `sync` automatically mirror `$AGENTS_KB_PATH` to `backups/latest/`. Before any bulk deletion or reorganization, manually copy `backups/latest/` to `backups/manual-<UTC>/` and confirm with the owner.
