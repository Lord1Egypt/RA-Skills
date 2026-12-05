# Changelog

## 2.1.0 — 2026-12-04

- Members are meant to talk to each other directly, with main seeing conclusions instead of relaying every message. The spawn intro now says so: hand-offs, findings, reproductions and fixes go straight to the member responsible; conclusions main needs go to it as a one-line copy; decisions that belong to the user or main still go to main first.
- `send --cc <member>` (repeatable) and `--summary "<one line>"`: after delivering the message, each copied member gets `[cc from <sender> <HH:MM> → <receiver>] <one line>` (the summary, or the message clipped to 200 characters). Copies go through the same route as any message (queue, agentapi or guarded typing). A copied member that is not in tmux is reported as `not_in_tmux` in the result's `cc`; the message itself is still delivered. An unknown name in `--cc` stops before anything is sent.
- The sender prefix carries the time sent: `[from <sender> <HH:MM>]`. A message that waited in a Codex queue or the outbox can be told apart from newer ones; the intro tells members that the newer message wins when two disagree.
- Every `send` appends one line to `<project>/.crew/messages.jsonl`: time, sender, receiver, copies, route and the first line of the message (or the summary), at most 200 characters; the file keeps the newest 2000 lines. `log [--n N] [--with <member>] [--text]` prints them; `board` lists the last five.

## 2.0.0 — 2026-11-29

- Removed the anonymous panel (`panel start / status / wait / next / reveal`) and its docs. `crew panel` is now an unknown command. Existing `.crew/panel/` folders in projects are left untouched; delete them by hand if no longer needed.
- `review --model <m> [--effort] [--of <member>] [--focus "…"]`: opens a read-only reviewer beside the reviewed agent's pane, in that agent's working folder, with effort high or above (lower requests are raised). It gets the conversation as `.crew/review/<reviewer>/transcript.md` and writes its assessment in its own pane. Read-only means Codex `-s read-only -a never`, Claude `--permission-mode plan` with Edit/Write/NotebookEdit/ExitPlanMode disallowed, agy `--mode plan`; `send` refuses reviewers. Reviewers are members, so `save` / `restore` keep them, still read-only.
- `transcript [--of <member> | --agent <cli> --session-id <id>] [--from N]`: any conversation as Markdown on stdout, without writing anything. Readers for Claude Code (current branch of the message tree, parallel tool calls and pre-compaction history kept), Codex (raw response items, so refused commands are not lost) and agy (`brain/<id>/.system_generated/logs/transcript_full.jsonl`).
- `spawn` and `review` share the group setup and pane launch code; `restore` reopens a member in its own `cwd` when it has one; `board` marks reviewers.

## 1.4.1 — 2026-11-27

- Claude to Claude: `send` delivers itself again (typed only when the receiver's input box is empty and the keyboard idle, otherwise queued) instead of returning `use: SendMessage` for the sender to act on. Sessions that had not reloaded the skill could take the `ok: true` result as sent and lose the message. `send --typed` is still accepted and does nothing extra.

## 1.4.0 — 2026-11-27

- Messages no longer land in the middle of what someone is typing. `send`, panel rounds and `watch --nudge` pick a route per receiver: Codex through `codex queue` (its own message queue), agy through `agy agentapi send-message`, Claude from Claude through the SendMessage tool (`send` returns `use: SendMessage`). None of these touch the input box. The result's `via` field names the route.
- When a message has to be typed, crew first checks the receiver's input box (Claude Code, Codex and agy layouts, placeholders ignored) and the time of the last key pressed in that pane (tmux `client_activity`). If the box has text or someone typed in the last 8 seconds, the message waits in `.crew/outbox/<member>/` and a background `flush` delivers it in order once the box is clear (up to 30 minutes, then `expired/`). The tmux status bar of that pane says a message is waiting.
- agy members record their language-server address on every crew.py run (`~/.cache/crew/agy/`, mode 600); the spawn intro asks them to run `whoami` once, and `restore` asks again when the address is stale.
- `send --typed`: Claude to Claude, type the message (guarded) instead of asking for SendMessage.
- `doctor` checks that `codex queue` and `agy agentapi` are available.
- `flow --add/--status/--remove/--clear`: main keeps the group's workflow chain (key steps from now to delivery, each with an owner) in `.crew/flow.json`; `board` shows the open steps as one arrow chain (▶ under way, ⏸ blocked) with finished steps on a line below.

## 1.3.3 — 2026-11-26

- The crew / sub-agent / direct-call comparison is now a Markdown table with ★ ratings and short notes.

## 1.3.2 — 2026-11-26

- README, README.en and SKILL.md: when to use crew, a sub-agent or direct `codex exec` calls, with a rating table.

## 1.3.1 — 2026-11-26

- `watch [--nudge]`: finds members stopped at their prompt after a connection error and, with `--nudge`, tells each to resume its registered task. `board` reads a wider pane tail for the busy state.

## 1.3.0 — 2026-11-26

- `board [--text]`: every member's state (busy / idle / offline, read from the pane) with its current and scheduled tasks.
- `board` reads the model shown in each Codex pane and flags it when it differs from the configured one (`⚠ 模型被换了`).
- `task --now/--next/--done/--clear-next [--for NAME]`: members record their own tasks in `<project>/.crew/tasks.json`; main may record for others.

## 1.2.1 — 2026-11-25

- Point-to-point messaging documented: any member may `send` to any member directly, including members of another group with `--dir <their project>`.
- Cross-group `send` now names the sender as `<group>/<member>` and appends how to reply (`crew send --dir <sender project> --to <member>`), instead of `guest`.

## 1.2.0 — 2026-11-24

- `quota`: remaining quota for Codex (session logs), Claude Code (`/usage` cache, refreshed in a hidden terminal) and agy (its own status-line data). Local reads only; `CREW_NO_QUOTA=1` turns them off.
- `advise --task <type>`: recommends a model from quota, a leaderboard snapshot and personal preferences, with reasons.
- `rankings`: status / show / import / schema for `~/.config/crew/rankings.json`; the main agent refreshes it from arena.ai when older than 30 days.
- Personal preferences in `~/.config/crew/roles.json` (task → preferred models, thresholds, Claude menu).
- `models` shows remaining quota per option and lists only installed CLIs; `spawn` warns when the chosen model's quota is below 20%.
- `doctor`: checks dependencies, model lists, quota sources and config.
- Leaderboard matching compares dotted versions correctly (4.6 < 5) and never lets an older model stand in for the one an alias starts.
- agy menu no longer hides any family; the menu is simply each CLI's first two models.
- Bilingual: English + Chinese description, an English overview at the top of SKILL.md (agents reply in the user's language), full English README (`README.en.md`).
- Scope stated plainly: macOS + iTerm2; Claude Code, Codex and agy.
- ClawHub metadata (`metadata.openclaw`), permissions and privacy section, MIT-0 license.

Verified with Claude Code 2.1.331, codex-cli 0.172.0, agy 1.5.16 on macOS (python3 3.9 and 3.13).
