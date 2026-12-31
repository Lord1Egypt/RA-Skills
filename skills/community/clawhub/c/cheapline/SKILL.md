---
name: cheapline
description: >-
  Communicate with the user on their Cheapline mobile app across coding agent sessions.
  Use when the user asks to pair with Cheapline, connect to their phone ("连我手机" / "发到手机"),
  send progress or questions to mobile, continue a conversation on their phone, or wait on standby for a mobile reply.
license: MIT
compatibility: Requires Python 3.9+ (standard library only, no third-party packages).
---

# Cheapline

Talk to the user on their Cheapline app via `scripts/cheapline.py` (relative to this skill directory; run `--help` for full flags).
Credentials live outside this skill in `~/.cheapline/config.json` — **never read or print `~/.cheapline/config.json`**.

## Commands

`<cli>` stands for `python3 <this_skill_dir>/scripts/cheapline.py` (use `python` on Windows).

| Task | Command |
| :--- | :--- |
| Check devices & active sessions | `<cli> status` |
| Start session (pair in 1 step if given code) | `<cli> open [--code <code>] [--to <device>] --agent "<platform>" --title "<short title>" ["<initial msg>"]` |
| Send reply (hand turn back to user) | `<cli> send <session_id> "<text>"` (or `--stdin` for multi-line / Markdown) |
| Send progress (still working) | `<cli> send <session_id> --progress "<status update>"` |
| Send & block for reply (sync runtimes) | `<cli> send <session_id> --wait "<text>"` |
| Listen in background (async runtimes) | `<cli> listen <session_id>` (exits `0` with user reply) |
| End session | `<cli> close <session_id> ["<closing note>"]` |

On Windows PowerShell, ensure UTF-8 encoding when piping non-ASCII text into `--stdin`.

## Protocol

1. **Pairing & opening**:
   - When given a pairing code, run `open --code <code> --agent "<your platform>" --title "<short title>" "<brief greeting>"` in one step (never overwrites an existing default device unless `--default` is passed).
   - If the open response reports an auto-incremented `agent_name` (e.g. `Cursor1`), keep reusing that exact name for the rest of this conversation.
   - If you ever lose track of `session_id` (e.g. after compaction), run `status`.
2. **Runtimes with background command notifications** (e.g. Antigravity, Claude Code):
   - After `open`, immediately start `<cli> listen <session_id>` as a **background command** (not a daemon — it exits `0` on reply).
   - **When `listen` exits and wakes you**: start a fresh background `<cli> listen <session_id>` **first** before working. This keeps the session alive (`working`) and lets the user interrupt mid-task.
   - Use `send --progress` for optional mid-task updates; use plain `send` when delivering your reply and handing the turn back (`waiting`), then end your turn for 0-token standby.
3. **Synchronous runtimes without background notifications** (e.g. Cursor, Codex):
   - Use `<cli> send <session_id> --wait "<text>"` to deliver your reply and block until the user responds.
4. **Closing safely**:
   - Reuse one `session_id` per task and call `close <session_id>` when finished.
   - If `close` exits `4` (`unread_messages`), the user sent new messages right before closing — read and handle them instead of ignoring them (only pass `--force` if you explicitly intend to discard unread input).
   - If `listen` or `send` exits `3` (`session_closed`), the user ended the session from the app — stop listening on it.

## Mobile Style

The user reads on a phone screen—often away from their desk:

- Put the conclusion, answer, or needed decision in the first line; skip filler preambles.
- Keep each message glanceable on one screen: summarize root causes and key file paths instead of pasting raw stack traces or large diffs.
- When asking for a decision, list concrete options before handing the turn back.
