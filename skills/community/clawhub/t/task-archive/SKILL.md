---
name: task-archive
license: MIT
compatibility: "Requires Python 3.8+ (standard library only)"
metadata:
  author: ichenpipi
  version: "1.3.0"
description: >-
  Use BEFORE debugging, refactoring, designing, or reviewing code when .agent-archive/
  exists, or for any /plan, multi-session, multi-stage, review/fix cycle, client
  plan/walkthrough artifact, or tweak snowballing into multi-round edits: check prior
  decisions, checkpoint TASK.md/evidence at milestones, and audit archive health.
  Skip one-off Q&A and tiny edits.
  存在 .agent-archive/ 或 /plan、跨会话、分阶段、排错重构、方案评审、客户端 artifacts 及多轮验证任务时触发；单轮问答或一行微调不触发。
---

# Task Archive

Save task plans, decisions, and verification evidence at natural milestones so you can abandon a session at any time and pick up cleanly in a new one, without relying on end-of-session summaries.

Run `<skill directory>/scripts/task_archive.py` (`<skill directory>` is the folder containing this `SKILL.md`) with Python 3.8+ (standard library only, no third-party packages). Use `python3` or `py -3` if needed on your machine.

## Language Policy

- **Follow the user's language**: Write task titles, `TASK.md`, `CHANGELOG.md`, `SESSIONS.md` summaries, and replies in the language the user explicitly asks for, or otherwise the language they are using.
- **Pass `--lang` consistently**:
  - Built-in templates, indexes, diagnostics, and startup hooks support 10 languages: `en` (default), `zh`, `zh-tw`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru` (regional tags like `zh-CN`, `zh-HK`, `zh-Hant`, `ja-JP`, `pt-BR` normalize automatically).
  - On the first `init` in a repository, pass `--lang <code>` matching the user's language. The CLI stores that default in `<root>/config.json` so future sessions keep `INDEX.md`, task headers, and hooks in the same language.
  - For any other language (such as `it`, `nl`, `vi`), pass `--lang <code>` and write all prose and headings in that language. You can also override static labels in `<root>/config.json` under `"overrides": {"<code>": {...}}`.

## Security and Redaction

- **Never save secrets**: Before writing `TASK.md`, `CHANGELOG.md`, `SESSIONS.md`, or collecting files into `evidence/`, strip or redact API keys, access tokens, passwords, private keys, cookies, real credentials, and sensitive personal data.
- **Check logs before collecting**: Inspect raw test logs or captures from temp folders and redact secrets before running `collect`.

## Archive Root and Scope

- **Default root**: `.agent-archive/` at the repository root. If project instructions specify another path, pass it via `--root`.
- **When to create an archive**: `/plan` or design docs (including plans/walkthroughs written to client artifact panes), multi-session or multi-stage changes, tasks with review/fix rounds, tasks that need saved verification results, or a discussion, review, or small tweak that snowballs into multiple rounds of edits and verification.
- **Keep tasks scoped**: For long-running multi-PR or multi-CL epics, split each deliverable into its own task linked with `--parent <epic-task-id>` or `--related <task-id>` on `init` / `checkpoint` so one `TASK.md` does not keep growing.
- **When NOT to create an archive**: Quick Q&A, simple read-only lookups, one-line tweaks, or short exploratory chats dropped before a real plan forms.
- **What stays outside the archive**:
  - Scratch notes, temporary scripts, and one-off review patches or diff HTML files belong in the OS temp folder, not in `.agent-archive/`.
  - Assistant chat artifact panes are only for in-chat display; write anything worth keeping back into the task folder.
  - Do not copy raw conversation transcripts into the archive; record only short session pointers and milestone summaries in `SESSIONS.md`.
  - Keep `.agent-archive/` out of version control unless the user explicitly asks to commit it.

## Directory Layout

```text
.agent-archive/
├── config.json                 # Optional repo defaults (lang, stale_days, locale overrides)
├── INDEX.md                    # Auto-generated overview grouped by status
└── tasks/
    └── YYYYMMDD_<slug>/
        ├── meta.json           # Source of truth for indexing and session list
        ├── TASK.md             # Living handoff doc (auto-synced header + 6 sections)
        ├── CHANGELOG.md        # Revisions, review fixes, and key decisions
        ├── SESSIONS.md         # Session index (manual notes below end marker are kept)
        └── evidence/           # Saved verification files (referenced via relative links)
            ├── reports/        # Test reports, build/verification logs, JSON outputs
            └── screenshots/    # Verification screenshots and visual comparisons
```

Keep the top-level `# <Task Title>` heading on line 1 followed by the `<!-- task-archive:header:start -->` and `<!-- task-archive:header:end -->` block in `TASK.md`. The CLI refreshes status, references, and last-updated date inside that block automatically.

## What Goes in `TASK.md`

Write `TASK.md` so a brand-new session with zero chat history can pick up the work safely. Keep all 6 sections current:

1. **Goals and Constraints**: Background, goal, in-scope and out-of-scope items, behavior contracts, and acceptance criteria.
2. **Context and Findings**: Relevant modules, real call paths, entry points, and verified issues with evidence. Separate verified facts, guesses, and open questions.
3. **Detailed Plan**: Actionable design, execution flow, interfaces, error handling, and trade-offs. Never write vague lines like "follow the earlier plan".
4. **Approvals and Execution Plan**: Separate what the user already approved, what still needs approval, and agent suggestions, plus ordered steps and stage checks.
5. **Progress and Verification**: Done, in-progress, and next-up items; touched files and VCS state; test results with scope; blockers and dead ends already ruled out.
6. **Handoff Guide**: Next concrete step, prerequisites, gotchas, and exact commands to reproduce, run, and verify.

**Path hygiene**: Refer to project source files with inline code using repository-relative paths (such as `` `src/auth.ts` ``), not Markdown links (Markdown relative links resolve from `tasks/YYYYMMDD_<slug>/`). Put saved reports and screenshots in `evidence/` with task-relative Markdown links. Avoid local machine absolute paths (`/Users/...`, `/home/...`, `C:/...`) or temp paths in prose, because `checkpoint`, `set-status`, and `doctor` flag them as link risks (fenced code blocks are skipped).

**Markdown formatting**: Keep `TASK.md`, `CHANGELOG.md`, and `SESSIONS.md` valid under standard GFM / default `markdownlint` rules — keep a single top-level `# <Title>` heading on line 1, increment heading levels one step at a time, surround headings, fenced code blocks, lists, and tables with blank lines, specify a language on every fenced code block (use `text` for plain output), indent with spaces rather than hard tabs, keep table pipe spacing consistent (`| col |`), separate adjacent blockquotes with list items rather than bare blank lines, and end files with a single trailing newline. `checkpoint`, `set-status`, and `doctor` check these rules automatically and report line-level warnings (supports `markdownlint-disable*` HTML comments, `--no-check-markdown`, or `"markdown_lint": false` in `config.json`).

## Session ID Convention

- **Automatic host detection**: When `--session-id` / `--agent` are omitted, `init`, `checkpoint`, and `log-session` automatically detect `ANTIGRAVITY_CONVERSATION_ID`, `CLAUDE_SESSION_ID`, or `CODEX_THREAD_ID` from the host environment and normalize common agent names (such as `Antigravity`, `ClaudeCode`, `Codex`). Explicit `--session-id` / `--agent` flags always take precedence.
- **If your client exposes a session/conversation ID manually**: Pass it with `--session-id`.
- **If no session ID is available**: Omit `--session-id` on the first `init`, `log-session`, or `checkpoint` call in this session (pass `--agent "<AgentName>"`). The CLI generates a short ID (like `20261204-codex-a1b2c3`) and prints `SESSION_ID=...`. Reuse that exact `SESSION_ID` for later milestones in the same session so updates overwrite the same row instead of adding duplicates.

## Workflow (Write at Milestones, Not at the End)

Treat every substantive turn as if it could be the last turn of this session.

### 0. Check Prior Archives First

Before debugging, designing, editing, or reviewing a module (even if the user never mentions old work), check whether `<root>/INDEX.md` exists. If it does, read `INDEX.md` or search by class name, keyword, module, or issue/PR/CL ref:

```sh
python -B "<skill directory>/scripts/task_archive.py" search "keyword" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" search --ref "PR#42" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" search --module "UI" --status in_progress --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" list --active --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" stats --root ".agent-archive"
```

If a task matches, read its `TASK.md` and `CHANGELOG.md`, then verify against real workspace files and VCS status. Never trust outdated notes over live code.

### 1. Create the Task When a Real Plan Forms

Once you confirm no existing task covers the work, initialize the folder and register this session right away:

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

Pass `--session-id "<id>"` if available; otherwise keep the `SESSION_ID=...` printed by `init`. When backfilling a finished/superseded historical session on an open task, pass `--session-status done|superseded|abandoned`. Write the full 6-section plan into `TASK.md` right away (preserving the `# <Task Title>` heading on line 1 and the synced header anchor block directly below it).

**First-time setup for Skill-only users (ask before running)**: Skip this if the user already has the full `task-archive` plugin active (bundled rules / `SessionStart` hook) or already has a recall rule in their project instructions. Otherwise, when creating `.agent-archive/` in a repo for the first time, ask if they want to add the 2-line recall rule to `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/task-archive.mdc`, or hidden client rule paths like `.claude/CLAUDE.md` / `.github/copilot-instructions.md` (and optionally add `.agent-archive/` to `.gitignore`). Run `setup-rules` only after they agree:

```sh
python -B "<skill directory>/scripts/task_archive.py" setup-rules \
  --target "AGENTS.md" \
  --root ".agent-archive" \
  --lang en \
  --gitignore
```

Use `--dry-run` to preview or `--remove` to remove the anchored block cleanly.

### 2. Pick Up an Interrupted Task in a New Session

When continuing an existing task in a fresh session:

1. Read `TASK.md` and `CHANGELOG.md`.
2. Check live workspace files, build/test results, and VCS state to see what actually landed before the last session stopped.
3. Register this session with `--supersede-active` so any abandoned `active` session automatically becomes `superseded`:

```sh
python -B "<skill directory>/scripts/task_archive.py" log-session \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --agent "ClaudeCode" \
  --status active \
  --supersede-active \
  --summary "Checked workspace state and resumed stage 2"
```

If the new session immediately finishes a milestone in the same turn, you can pass `--supersede-active` directly to `checkpoint` (along with `--session-summary`, or relying on `--summary` / `--change-summary`) instead of running `log-session` first.

### 3. Update at Meaningful Milestones (Skip Chitchat)

Update the archive in the **same turn** whenever one of these happens:

- **Plan approved, changed, or review-fixed**: Update `TASK.md` and log the decision in `CHANGELOG.md`.
- **A real stage finishes or tests pass**: Update `TASK.md` progress and copy important reports, logs, or screenshots into `evidence/` right away (do not leave links pointing to temp folders).
- **Hit a blocker or ruled out an approach**: Record it under `Blockers and Ruled-Out Attempts` in `TASK.md`.

Use `checkpoint` to apply status, changelog, session summary, evidence files, `TASK.md` header sync, link and Markdown checks, and `INDEX.md` refresh in one command:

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

Single-step commands (`log-change`, `log-session`, `collect`, `set-status`) are still available when you only need one action. `checkpoint` also supports `--note "<text>"` (shorthand changelog entry using a localized milestone heading), `--session-status` (auto-derived from `--status` when omitted), `--module`, `--tags`, and `--name` (single `--from` rename). Updating `--summary` with `--close-sessions` (or in an auto-detected host session) refreshes the corresponding session summary in `SESSIONS.md` automatically. `collect` supports `--kind`, `--name`, `--overwrite`, and `--lang`, auto-routing reports and screenshots into `evidence/` with relative Markdown links printed and size hints for files over 2 MB:

```sh
python -B "<skill directory>/scripts/task_archive.py" collect --root ".agent-archive" --task "20261204_short-topic" --from "/path/to/report.json"
```

### 4. Wrap Up, Abandon, or Audit

When a task finishes or gets dropped, update its status with `--close-sessions` (via `checkpoint` or `set-status`) so active sessions close cleanly and link and Markdown checks run:

```sh
python -B "<skill directory>/scripts/task_archive.py" set-status \
  --root ".agent-archive" \
  --task "20261204_short-topic" \
  --status done \
  --close-sessions \
  --summary "Implemented and verified across unit and integration tests"
```

Run `doctor` (add `--strict` to exit non-zero on findings) to check `config.json`, task metadata, broken task relations, relative links, temp/local paths, Markdown formatting, orphaned or oversized evidence (`max_evidence_mb` in `config.json`, default 5 MB, `0` disables), stalled tasks, unclosed sessions, and untracked references in `TASK.md`. Pass `--fix` (optionally with `--dry-run`) to restore missing `TASK.md` H1 headings, close open sessions on finished tasks, and rebuild `INDEX.md`; add `--prune-orphaned-evidence` to delete unreferenced files under `evidence/`:

```sh
python -B "<skill directory>/scripts/task_archive.py" doctor --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" doctor --root ".agent-archive" --fix --dry-run
```

Run `index` anytime to rebuild `<root>/INDEX.md` (pass `--lang` / `--stale-days` / `--fold-after` with `--save-config` to save repo defaults to `config.json`; when completed tasks exceed `index_fold_after`, default `20`, older months fold into collapsible `<details>` blocks, and `0` disables folding):

```sh
python -B "<skill directory>/scripts/task_archive.py" index --root ".agent-archive"
```

## Status Values

- **Task statuses**: `draft`, `in_progress`, `blocked`, `done`, `abandoned`, `archived`.
- **Session statuses**: `active`, `done`, `superseded`, `abandoned`.
