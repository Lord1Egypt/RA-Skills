# Task Archive CLI Reference and Configuration

Detailed command flags, single-step utilities, first-time rule setup, diagnostics, index folding, and `config.json` options for `task_archive.py`.

All commands run `<skill directory>/scripts/task_archive.py` with Python 3.8+ (standard library only; use `python3` or `py -3` if needed).

## Lookup and Reporting Commands

Search by keyword, issue/PR/CL reference, module, or status, query structured records (`decision`, `ruled_out`, `finding`), list active/goal/todo tasks, or view archive statistics:

```sh
python -B "<skill directory>/scripts/task_archive.py" search "keyword" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" search --ref "PR#42" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" search --module "UI" --status in_progress --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" recall --module "UI" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" list --active --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" list --type goal --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" list --status todo --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" stats --root ".agent-archive"
```

## Task Creation (`init`) and First-Time Setup (`setup-rules`)

### `init`

Initialize a task folder and register the current session:

```sh
python -B "<skill directory>/scripts/task_archive.py" init \
  --root ".agent-archive" \
  --lang en \
  --slug "short-topic" \
  --title "Short descriptive task title" \
  --module "Core" \
  --status draft \
  --ref "PR#42" \
  --summary "One-sentence goal and current state" \
  --agent "Codex"
```

- Pass `--type goal` for a long-running parent goal (exempt from stale warnings, with automatic subtask progress rollup in `INDEX.md`, `list`, and `SessionStart`).
- Pass `--status todo` for planned backlog tasks not yet started (exempt from stale warnings and kept out of the startup active-task list).
- Link deliverables with `--parent <goal-id>` or `--related <task-id>` so a single `TASK.md` does not keep growing.
- Pass `--session-id "<id>"` if your client exposes one; otherwise keep the `SESSION_ID=...` printed by `init`.
- When backfilling a finished or superseded historical session on an open task, pass `--session-status done|superseded|abandoned`.
- Write the full 6-section plan into `TASK.md` right away while preserving `# <Task Title>` on line 1 and the `<!-- task-archive:header:start -->` / `<!-- task-archive:header:end -->` anchor block directly below it.

### `setup-rules` (First-Time Setup for Skill-Only Users)

**Ask before running.** Skip `setup-rules` if the user already has the full `task-archive` plugin active (bundled rules / `SessionStart` hook) or already has a recall rule in their project instructions.

Otherwise, when creating `.agent-archive/` in a repository for the first time, ask if the user wants to add the 2-line recall rule to `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/task-archive.mdc`, or hidden client rule paths like `.claude/CLAUDE.md` / `.github/copilot-instructions.md` (and optionally add `.agent-archive/` to `.gitignore`). Run `setup-rules` only after they agree:

```sh
python -B "<skill directory>/scripts/task_archive.py" setup-rules \
  --target "AGENTS.md" \
  --root ".agent-archive" \
  --lang en \
  --gitignore
```

- `--dry-run`: Preview changes without modifying files.
- `--remove`: Remove the anchored recall-rule block cleanly.

## Milestone Checkpoints and Single-Step Commands

### `checkpoint` (All-in-One Milestone Update)

Apply status, changelog, session summary, evidence files, `TASK.md` header sync, link and Markdown checks, and `INDEX.md` refresh in one command:

```sh
python -B "<skill directory>/scripts/task_archive.py" checkpoint \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --status in_progress \
  --summary "Review fixes applied; 36 tests passed" \
  --ref "PR#42" \
  --change-title "Review fixes" \
  --change-summary "Added conflict check before candidate merge" \
  --reason "Review found leftover slot attributes after reparenting" \
  --verification "36 automated tests passed" \
  --agent "Codex" \
  --session-id "<session-id>" \
  --session-summary "Finished review fixes and saved test report" \
  --from "/path/to/test-report.json" \
  --from "/path/to/verified.png"
```

Additional flags and behaviors:

- **Relations and type**: `--type task|goal`, `--parent <goal-id>`, `--related <task-id>`, `--module`, `--tags`.
- **Structured records**: Repeatable `--decision "<choice>"`, `--ruled-out "<dead end>"`, and `--finding "<verified fact or baseline>"` (pairable with `--reason`); stored in `meta.json` `records` for `recall`.
  - One-line decision shorthand: `checkpoint --task <id> --decision "<choice>" --reason "<why>"`
  - One-line ruled-out shorthand: `checkpoint --task <id> --ruled-out "<dead end>" --reason "<why it failed>"` (also summarize major blockers under `Blockers and Ruled-Out Attempts` in `TASK.md`)
- **Shorthand milestone entry**: `--note "<text>"` logs a changelog entry using a localized milestone heading.
- **Session handling**:
  - `--supersede-active`: Use directly on `checkpoint` (along with `--session-summary`, or relying on `--summary` / `--change-summary`) when a fresh session immediately finishes a milestone in the same turn, instead of running `log-session` first.
  - `--session-status`: Explicit session status; auto-derived from `--status` when omitted.
  - `--close-sessions`: Closes open sessions on completion/abandonment. Updating `--summary` with `--close-sessions` (or in an auto-detected host session) refreshes the corresponding session summary in `SESSIONS.md` automatically.
- **Evidence renaming**: `--name` renames the file when a single `--from` path is supplied.

### `log-session`

Register or update a session entry without touching status or changelog. When resuming an existing task in a fresh session, pass `--supersede-active` so any abandoned `active` session automatically becomes `superseded`:

```sh
python -B "<skill directory>/scripts/task_archive.py" log-session \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --agent "ClaudeCode" \
  --status active \
  --supersede-active \
  --summary "Checked workspace state and resumed stage 2"
```

Supports automatic host session/agent detection (`ANTIGRAVITY_CONVERSATION_ID`, `CLAUDE_SESSION_ID`, `CODEX_THREAD_ID`) or explicit `--session-id` and `--agent`.

### `log-change`

Append a standalone entry to `CHANGELOG.md`. Accepts `--kind decision|ruled_out|finding` to mirror structured records into `meta.json` so they are queryable via `recall`.

### `collect`

Copy verification reports, logs, or screenshots into `evidence/` (auto-routing into `evidence/reports/` and `evidence/screenshots/`), print task-relative Markdown links, and display size hints for files over 2 MB. Inspect raw logs or captures from temp folders and redact secrets before running `collect`.

```sh
python -B "<skill directory>/scripts/task_archive.py" collect \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --from "/path/to/report.json"
```

Optional flags: `--kind`, `--name`, `--overwrite`, `--lang`.

### `set-status`

Update task status standalone (commonly when wrapping up or abandoning a task):

```sh
python -B "<skill directory>/scripts/task_archive.py" set-status \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --status done \
  --close-sessions \
  --summary "Implemented and verified across unit and integration tests"
```

Passing `--close-sessions` (on `set-status` or `checkpoint`) closes active sessions cleanly, syncs the session summary when `--summary` is updated, and runs link, Markdown, and completion checks, including two non-blocking hints:

- `HINT [unchecked_todos]`: Unchecked `- [ ]` checkboxes remain outside fenced code blocks.
- `HINT [sparse_archive]`: No milestone changes or structured records were logged, or 3+ template placeholders remain.

## Auditing (`doctor`) and Index Rebuilding (`index`)

### `doctor`

Audit archive health and optionally auto-repair common issues:

```sh
python -B "<skill directory>/scripts/task_archive.py" doctor --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" doctor --root ".agent-archive" --task "20261204_short-topic" --strict
python -B "<skill directory>/scripts/task_archive.py" doctor --root ".agent-archive" --fix --dry-run
```

**Checks performed**:

- `config.json` validity and task metadata (`meta.json`) integrity.
- Broken task relations (`parent` / `related`).
- Broken relative links and volatile temp or local machine absolute paths (`/Users/...`, `/home/...`, `C:/...`) in prose (fenced code blocks are skipped).
- Markdown formatting rules (line-level warnings).
- Orphaned or oversized evidence files (`max_evidence_mb` in `config.json`, default `5` MB; `0` disables size checks).
- Stalled execution tasks (`goal` tasks and `todo` items are exempt).
- Unclosed active sessions on finished tasks.
- Non-blocking advisories: untracked references mentioned in `TASK.md`, unchecked `- [ ]` items on `done` tasks, and open goals whose subtasks are all completed.

**Flags**:

- `--task <task-id>`: Limit task audits, `--strict` enforcement, and `--fix` / `--prune-orphaned-evidence` repairs to specific task folder ID(s) (repeatable; `config.json` is still audited, and open-goal closure advisories still inspect sibling subtasks).
- `--strict`: Exit non-zero when findings are reported.
- `--fix`: Restore missing `TASK.md` H1 headings, close open sessions on finished tasks, and rebuild `INDEX.md`.
- `--dry-run`: Preview `--fix` (or prune) actions without modifying files.
- `--prune-orphaned-evidence`: Delete unreferenced files under `evidence/`.

### `index`

Rebuild `<root>/INDEX.md` at any time:

```sh
python -B "<skill directory>/scripts/task_archive.py" index --root ".agent-archive"
```

- Pass `--lang`, `--stale-days`, or `--fold-after` with `--save-config` to persist repository defaults into `<root>/config.json`.
- **Completed-task folding**: When completed tasks exceed `index_fold_after` (default `20`), older months fold into collapsible `<details>` blocks. Set `0` to disable folding.

## Configuration (`config.json`) and Markdown Lint Rules

### `config.json` Options

Stored at `<root>/config.json`:

- `lang`: Default repository language written by the first `init --lang <code>` or `index --lang <code> --save-config`. Built-in locales: `en` (default), `zh`, `zh-tw`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru` (regional tags like `zh-CN`, `zh-HK`, `zh-Hant`, `ja-JP`, `pt-BR` normalize automatically).
- `stale_days`: Days before untouched execution tasks trigger stale warnings (`goal` and `todo` tasks are exempt).
- `index_fold_after`: Completed-task threshold for folding older months into `<details>` blocks in `INDEX.md` (default `20`; `0` disables).
- `max_evidence_mb`: Evidence file size threshold checked by `doctor` (default `5` MB; `0` disables).
- `markdown_lint`: Set `"markdown_lint": false` to disable automatic Markdown formatting checks globally for the archive.
- `overrides`: Override static labels for any language (including custom languages such as `it`, `nl`, `vi`) under `"overrides": {"<code>": {...}}`.

### Markdown Formatting Rules

`checkpoint`, `set-status`, and `doctor` automatically check `TASK.md`, `CHANGELOG.md`, and `SESSIONS.md` against standard GFM / default `markdownlint` rules and report line-level warnings:

- Keep a single top-level `# <Title>` heading on line 1.
- Increment heading levels one step at a time.
- Surround headings, fenced code blocks, lists, and tables with blank lines.
- Specify a language on every fenced code block (use `text` for plain output).
- Indent with spaces rather than hard tabs.
- Keep table pipe spacing consistent (`| col |`).
- Separate adjacent blockquotes with list items rather than bare blank lines.
- End files with a single trailing newline.

**Bypass controls**: Supports `markdownlint-disable*` HTML comments inline, `--no-check-markdown` per command, or `"markdown_lint": false` in `config.json`.
