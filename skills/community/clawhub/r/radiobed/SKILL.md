---
name: radiobed
description: >-
  Communicate with the user on their Radiobed mobile app across coding agent sessions.
  Use when the user asks to pair with Radiobed, send progress or questions to their phone,
  continue a conversation on mobile, or wait on standby for a reply from their phone.
license: MIT
compatibility: Requires Python 3.9+ (standard library only, no third-party packages).
---

# Radiobed

Talk to the user on their Radiobed mobile app via `scripts/radiobed.py` (relative to this skill directory; run `--help` for full flags).
Credentials live outside this skill in `~/.radiobed/config.json` — **never read or print `~/.radiobed/config.json`**.

## Commands

`<cli>` stands for `python3 <this_skill_dir>/scripts/radiobed.py` (use `python` on Windows).

| Task | Command |
| :--- | :--- |
| Check pairing | `<cli> status` |
| Pair with code | `<cli> pair --code <code>` |
| Start session | `<cli> open --agent "<platform>" --title "<short title>" [--message "<text>"]` |
| Send reply | `<cli> send <session_id> "<text>"` (or `--stdin` for multi-line / Markdown) |
| Wait for reply | `<cli> listen <session_id>` (prints user reply to stdout and exits `0`) |
| Send & wait | `<cli> ask <session_id> "<text>"` |
| End session | `<cli> close <session_id> ["<closing note>"]` |

On Windows PowerShell, ensure UTF-8 encoding when piping non-ASCII text into `--stdin`.

## Protocol

1. **Pairing**: When given a pairing code, run `pair --code <code>`, then immediately `open --agent "<your platform>" --title "<short title>" --message "<brief greeting>"` so connectivity appears on the phone.
2. **Send replies to mobile**: When the user is chatting from mobile (e.g. woke you via `listen`), deliver every response via `send`—they may not be at their computer to see terminal output.
3. **0-token standby**: When waiting for a reply or continuing a mobile chat, run `listen <session_id>` as a **background command** (not a daemon—it exits `0` on reply) if your runtime notifies you on command completion, then end your turn. Never poll in a sleep loop. After finishing work and calling `send`, start a fresh background `listen` unless the conversation is over.
4. **One session per task, close when done**: Keep and reuse the same `session_id` across turns of one task; when finished and no longer listening, run `close <session_id>` so the phone marks the session as ended.

## Mobile Style

The user reads on a phone screen—often away from their desk:

- Put the conclusion, answer, or needed decision in the first line; skip filler preambles.
- Keep each message glanceable on one screen: summarize root causes and key file paths instead of pasting raw stack traces or large diffs.
- When asking for a decision, list concrete options before starting `listen`.
