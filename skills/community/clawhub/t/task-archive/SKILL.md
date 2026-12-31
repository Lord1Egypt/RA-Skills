---
name: task-archive
license: MIT
compatibility: "Requires Python 3.8+ (standard library only)"
metadata:
  author: ichenpipi
  version: "1.4.0"
description: >-
  Use before debugging, refactoring, designing, or reviewing when .agent-archive/
  exists, or for /plan, multi-session, multi-stage, review/fix, client artifacts,
  or multi-round edits to check prior decisions, checkpoint TASK.md/evidence, and
  audit archives; skip one-off Q&A or tiny edits (任务归档、跨会话、分阶段、多轮迭代).
---

# Task Archive

Save plans, decisions, and verification evidence at milestones so any session can stop and resume cleanly without end-of-session summaries.

Run `<skill directory>/scripts/task_archive.py` (Python 3.8+, stdlib only; `python3` / `py -3` if needed), where `<skill directory>` contains this `SKILL.md`. For full flags, single-step commands, `setup-rules`, `doctor`, `index` folding, and `config.json` options, see [CLI Reference](references/cli-reference.md).

## Language Policy

- **Follow user language**: Write titles, `TASK.md`, `CHANGELOG.md`, `SESSIONS.md` summaries, and replies in the user's requested or active language.
- **Pass `--lang` consistently**: Built-in locales cover `en` (default), `zh`, `zh-tw`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru` (regional tags auto-normalize). Pass `--lang <code>` on the first `init` to persist `<root>/config.json`; other languages can also pass `--lang <code>` with optional `config.json` label overrides.

## Security and Redaction

- **Never save secrets**: Strip/redact API keys, tokens, passwords, private keys, cookies, credentials, and sensitive personal data before writing docs or saving to `evidence/`.
- **Check logs first**: Inspect raw temp logs/captures and redact secrets before `collect`.

## Archive Root and Scope

- **Default root**: `.agent-archive/` at repo root (override via `--root` if project rules specify another path).
- **Archive when**: `/plan` or design docs (including client artifact plans/walkthroughs), multi-session/multi-stage work, review/fix rounds, saved verification results, or small discussions/tweaks snowballing into multi-round edits.
- **Keep scoped**: Use `init --type goal` for multi-PR/CL epics (exempt from stale warnings; rolls up child progress in `INDEX.md`, `list`, `SessionStart`), linking deliverables with `--parent <goal-id>` or `--related <task-id>`. Use `--status todo` for unstarted backlog items (exempt from stale warnings and startup active list).
- **Skip when**: Quick Q&A, read-only lookups, one-line tweaks, or short chats dropped before a plan forms.
- **Keep outside**: OS temp folder for scratch notes, temp scripts, and one-off patches/diff HTML; chat artifact panes are display-only (persist keepers in the task folder); never copy raw transcripts (log only short pointers/summaries in `SESSIONS.md`); keep `.agent-archive/` out of VCS unless asked.

## Directory Layout

```text
.agent-archive/
├── config.json         # Repo defaults (lang, stale_days, overrides)
├── INDEX.md            # Auto-generated status overview
└── tasks/YYYYMMDD_<slug>/
    ├── meta.json       # Indexing and session metadata
    ├── TASK.md         # Synced header + 6 handoff sections
    ├── CHANGELOG.md    # Revisions, review fixes, key decisions
    ├── SESSIONS.md     # Session index (notes below end marker kept)
    └── evidence/       # Saved files (reports/, screenshots/)
```

Keep `# <Task Title>` on line 1 followed by `<!-- task-archive:header:start -->` / `<!-- task-archive:header:end -->` in `TASK.md` for automatic header sync.

## What Goes in `TASK.md`

Write `TASK.md` so a fresh session with zero chat history can resume safely. Keep all 6 sections current:

1. **Goals and Constraints**: Background, goal, scope boundaries, behavior contracts, acceptance criteria.
2. **Context and Findings**: Modules, call paths, entry points, verified issues with evidence; separate facts, guesses, open questions.
3. **Detailed Plan**: Actionable design, flow, interfaces, error handling, trade-offs (never "follow the earlier plan").
4. **Approvals and Execution Plan**: User-approved items, pending approvals, agent suggestions, ordered steps, stage checks.
5. **Progress and Verification**: Done/in-progress/next items, touched files and VCS state, scoped test results, blockers and ruled-out attempts.
6. **Handoff Guide**: Next concrete step, prerequisites, gotchas, exact reproduce/run/verify commands.

- **Path hygiene**: Cite repo files as inline code (`` `src/auth.ts` ``), not Markdown links; link `evidence/` via task-relative Markdown links; avoid local absolute paths (`/Users/...`, `/home/...`, `C:/...`) or temp paths in prose (flagged by `checkpoint`/`set-status`/`doctor`; code fences skipped).
- **Markdown formatting**: Keep archive docs valid GFM / default `markdownlint` (single H1 on line 1, single-step headings, blank lines around blocks, fenced language tags, spaces over tabs, trailing newline); auto-checked by `checkpoint`, `set-status`, and `doctor` (details in [CLI Reference](references/cli-reference.md)).

## Session ID Convention

- **Auto-detection**: When `--session-id`/`--agent` are omitted, `init`, `checkpoint`, and `log-session` detect `ANTIGRAVITY_CONVERSATION_ID`, `CLAUDE_SESSION_ID`, or `CODEX_THREAD_ID` and normalize `Antigravity`/`ClaudeCode`/`Codex`. Explicit flags win.
- **Manual/generated**: Pass `--session-id` if exposed; else omit it on the first call (with `--agent "<AgentName>"`), note `SESSION_ID=...` (e.g. `20261204-codex-a1b2c3`), and reuse it in the same session.

## Workflow (Write at Milestones, Not at the End)

Treat every substantive turn as if it could be the last turn of this session.

### 0. Check Prior Archives First

Before debugging, designing, editing, or reviewing, check `<root>/INDEX.md` or query tasks and records:

```sh
python -B "<skill directory>/scripts/task_archive.py" search "keyword" --root ".agent-archive"
python -B "<skill directory>/scripts/task_archive.py" recall --module "UI" --root ".agent-archive"
```

Read matching `TASK.md` and `CHANGELOG.md`, then verify against live code and VCS state.

### 1. Create the Task When a Real Plan Forms

Initialize the folder, register this session, and write the 6-section `TASK.md` right away:

```sh
python -B "<skill directory>/scripts/task_archive.py" init --root ".agent-archive" \
  --lang en --slug "short-topic" --title "Short title" --module "Core" --status draft \
  --summary "One-sentence goal and state"
```

Add `--type goal`, `--status todo`, `--parent`, `--related`, `--ref`, `--agent`, `--session-id`, or `--session-status` as needed. Skill-only users creating `.agent-archive/` for the first time (no plugin or existing recall rule) must ask before running `setup-rules`.

### 2. Pick Up an Interrupted Task in a New Session

1. Read `TASK.md` and `CHANGELOG.md`, then verify live files, build/test state, and VCS status.
2. Register this session with `--supersede-active` via `log-session` (or directly on `checkpoint` if finishing a milestone in the same turn) so abandoned `active` sessions become `superseded`.

### 3. Update at Meaningful Milestones (Skip Chitchat)

Update in the **same turn** on plan changes/review fixes (`--decision` + `--reason`), verified stages/root causes/tests (`--finding` + save evidence), or blockers/dead ends (`--ruled-out` + `--reason`, also noted in `TASK.md`). Use `checkpoint` for status, changelog, session summary, `--from` evidence, header sync, lint/link checks, and `INDEX.md` refresh in one call:

```sh
python -B "<skill directory>/scripts/task_archive.py" checkpoint --root ".agent-archive" \
  --task "20261204_short-topic" --status in_progress --summary "Review fixes; 36 tests passed" \
  --change-title "Review fixes" --change-summary "Added conflict check" --from "/path/to/report.json"
```

### 4. Wrap Up, Abandon, or Audit

Close finished or dropped tasks with `--close-sessions` (`set-status` or `checkpoint`) to close active sessions and run lint, link, and completion checks:

```sh
python -B "<skill directory>/scripts/task_archive.py" set-status --root ".agent-archive" \
  --task "20261204_short-topic" --status done --close-sessions --summary "Implemented and verified"
```

Run `doctor` (`--task <id>` repeatable to scope checks/fixes, `--strict`, `--fix`, `--dry-run`, `--prune-orphaned-evidence`) to audit/repair, and `index` to rebuild `<root>/INDEX.md` or save defaults. For full flags, `setup-rules`, `log-session`, `log-change`, `collect`, completion hints, `doctor` checks, and `index` folding, see [CLI Reference](references/cli-reference.md).

## Status, Type, and Record Values

- **Task types**: `task` (default), `goal` (exempt from stale warnings; rolls up child progress).
- **Task statuses**: `todo` (backlog; exempt from stale warnings), `draft`, `in_progress`, `blocked`, `done`, `abandoned`, `archived`.
- **Structured records**: `decision`, `ruled_out`, `finding` (`meta.json` `records` via `checkpoint --decision/--ruled-out/--finding` or `log-change --kind`; queried via `recall`).
- **Session statuses**: `active`, `done`, `superseded`, `abandoned`.
