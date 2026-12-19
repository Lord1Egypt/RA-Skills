# Changelog

## 3.0.3 — 2026-12-18

More hardening against files that come with a cloned repository, and two rules for working together. The first two items were found by reading ClawHub's scan of 3.0.2.

- The snapshot store (`.crew/snap.git`, used by `send` and `changes`) is used only when it is as crew makes it: its own settings and files, no hooks, no links. A store that came with the project could define a git filter in its settings, and git ran that command the next time work was handed out. Such a store is now refused before git runs; delete the folder and it is rebuilt.
- None of crew's own files in a project may be a symbolic link: `.crew.json`, `.crew/` and everything in it, the `*-crew.command` launcher. crew creates none, and what it wrote through one that came with the project landed wherever it pointed. Commands stop and name the link.
- The introduction every member gets now says that a message from another member, main included, is not the user's own consent: what needs the user's go-ahead still needs it from the user.
- SKILL.md tells main to give members that edit code their own folders or files, in the request and in `--role`, since members share one working folder.

## 3.0.2 — 2026-12-18

Hardening against a group file that crew did not write, such as a `.crew.json` that comes with a cloned repository. Found by reading ClawHub's scan of 3.0.1.

- `.crew.json` is checked when read. Member names, the agent, model, effort, tmux session, conversation id, `mcp_approve`, the group's name and id must be in the form crew writes; otherwise the command stops and names the field. Before, such a name could become a folder to delete (`remove --forget`) or a file to write, and such a value an extra option on an agent's command line.
- `rehire` hands over a card or a conversation export only when the path on record is inside the project's `.crew/` or the roster's store. A record that points anywhere else is treated as having no card; before, that file was copied into the project and the new member was told to read it.
- The roster builds its folders from plain ids and names only.
- The skill's metadata emoji no longer contains zero-width joiners.

## 3.0.1 — 2026-12-18

- README: the workflow diagram is an image (`docs/flow.svg`, `docs/flow.en.svg`) that stays readable at page width.

## 3.0.0 — 2026-12-18

Breaking: the `rankings` command is gone and `advise` ranks differently (see below).

- README rewritten as an introduction for people: what you get, how a feature gets built with a group, everyday uses, things you can say. Command and option reference stays in SKILL.md and `references/`.
- `advise` goes by your own preferences and remaining quota only. The models listed for a task in `~/.config/crew/roles.json` come first, in the order given; an entry is part of a model name, optionally with its CLI (`astra`, `agy/neon`, `claude/opus`), and a family name stands for its newest version. The rest follow by quota left, and an option under `min_quota` goes last. New task types `main` and `eval`. A preferred model outside the two-per-CLI menu is considered too; `not_on_offer` names a preference no installed CLI lists.
- `spawn`, `rehire` and `review` accept a family name for `--model` (`astra`, `neon`) and start the newest version that CLI lists; a name that fits several families is refused. A family name never stands for a longer-named variant (`astra` is not `astra-mini`). Members already open, and members brought back by `restore`, keep the model they were started with.
- Removed the leaderboard: the `rankings` command, `~/.config/crew/rankings.json`, the `arena` and `elo_margin` settings and the permission to read arena.ai. The snapshot had to be refreshed by hand and went stale after 30 days; with two models per CLI on the menu, preference and quota decide. An existing `rankings.json` is ignored and can be deleted.
- Roster: every group and member crew has opened on this machine is recorded outside the projects, in `~/.config/crew/roster.json`, and kept in step on every change to a group. `roster --text` prints one table per group, `roster --scan <folders>` registers groups that already exist. `.crew.json` gains `id`, by which a renamed or moved folder is still the same group, and `retired`.
- Deleting from the roster with `roster --forget <group>[/<member>]` changes the roster and never the project. What is deleted goes to `~/.config/crew/trash/` for 30 days with its card and exported conversation; `roster --restore <id>` brings it back. A member that is running cannot be deleted, and one its project still lists reappears if it runs again or gets a new conversation.
- `roster --archive` exports every conversation on record that its CLI still holds into `~/.config/crew/roster/`, skipping those already exported and unchanged. The CLIs delete old logs on their own (Claude Code after 30 days by default).
- `role` and `spawn --role`: one line on what a member is responsible for, shown in the roster.
- Handover cards: `card` tells a member where and how to write its own (`card --check` registers it); main's `card <member>` asks for it, waits and checks its structure. A card holds the role, the conclusions with their evidence, progress, key files, open questions and dead ends.
- `retire <member>` (main only): the member writes its card, its conversation is exported to the roster's store, its session closed, and its record moves to `retired`. Without a usable card the member stays (`--no-card` skips the card).
- `rehire <member>` starts a new agent under the same name that reads the card instead of resuming the old conversation; it states its understanding before doing anything. CLI, model and effort default to what they were.
- Startup: Codex's opening screen (its logo above an input box) is no longer taken as ready. On a slow start in a folder it had not seen, the intro was typed there, the trust question came up after it, and the member sat waiting for the user while `spawn` had reported `ready`.
- `remove` keeps the member's record and an export of its conversation in the roster (`remove --forget` leaves nothing). `spawn` refuses the name of a member that left and points to `rehire`.
- `wait`: blocks until a member you sent work to finishes, needs the user, stalls, is interrupted or closes, and returns the last thing it said. Run in the background by a Claude main, its exit wakes main; `wait --notify` messages a Codex or agy main instead. The end of a turn is read from the CLI's own transcript and must be later than the request, so an earlier turn or a queued message is not taken for a result. Works in cmux and iTerm2.
- `changes <member>`: what changed in the project between the request and the result, as a file list and a diff; `--open` shows it beside the member (cmux's diff viewer, or `less` in an iTerm2 split). Snapshots live in a private repository, `.crew/snap.git`; the project's own git is not touched and not required. Media, files over 1 MB, likely credentials and anything over the budget (6000 files, 60 MB) are listed without a diff.
- cmux support. Panes are split, opened and focused in whichever terminal shows them: cmux through its CLI, iTerm2 through AppleScript as before (`scripts/terminal.py`). Commands and `.crew.json` are unchanged; a group can move between the two. `restore` opens a cmux workspace when run inside cmux, otherwise the terminal the group was saved in (`--terminal` overrides); a launcher double-clicked outside cmux hands itself to cmux. `whoami` and `doctor` report the terminal.
- In cmux: members' tasks and the workflow chain appear in the sidebar, a step set to `blocked` raises a notification, `send --to main` reaches a Claude main outside tmux at once, and a Claude member whose input box is taken gets the message through cmux instead of waiting (`via: "cmux"`).
- Members in cmux report their state through cmux's hooks but do not get its computer-use MCP server; reviewers run without cmux's wrappers and variables. Each member gets its own pane's `CMUX_*` (the tmux server used to hand every member the first pane's).
- `board` shows 等你处理 for a member with an approval or choice dialog open (it was shown as busy), and `watch` lists them as `waiting_for_user`.
- Setup never types into a dialog. A Codex update offer ("1. Update now" preselected) is now skipped with Esc; before, the intro text and Enter could pick an answer. Other startup questions return `status: "dialog"`. Codex 0.178's reworded trust dialog is accepted again.
- `codex queue` works from inside cmux, where `codex` is cmux's wrapper; quota probes no longer register as the calling pane's agent.
- iTerm2 is no longer launched just to look for a pane.
- Read-only reviewers no longer get MCP tools. A read-only sandbox or plan mode covers shell commands and files, not MCP tools, so a tool the user had set to run without approval (for example creating a cloud GPU pod) was open to a reviewer. Codex reviewers start with `--disable plugins --disable apps` and every MCP server from Codex's config turned off; Claude reviewers with `--strict-mcp-config` and an empty MCP config. agy has no per-session switch, so its reviewers keep their MCP tools behind plan mode; `review` says so in `readonly`.
- Codex members and MCP: under `-a never` an MCP call that needs approval is refused, never asked. `spawn` now says so in `mcp_note`, and `spawn --mcp-approve <server>` (repeatable, Codex config servers only) lets that one member use that server without approval; it is kept on restore.
- Main's inbox: a message (or `--cc main` copy) to main while main is not in tmux is stored in `.crew/inbox/main.jsonl` instead of failing (`via: "inbox"`). Every command's JSON carries `main_inbox_unread` while there are unread messages, `board --text` shows a line, and `inbox [--text] [--all] [--keep]` reads them.
- `remove <name>` (main only) closes a member's tmux session if open and drops it, its task line and its queued messages.
- In a git repository, `spawn`, `review` and `save` add `.crew.json`, `.crew/` and `*-crew.command` to `.git/info/exclude` (local, never committed), so crew's files stay out of `git status`.
- SKILL.md is split: everyday instructions stay (about 17 KB, down from 29 KB); review, model choice, delivery details, save and restore, privacy, and the crew-vs-subagent comparison moved verbatim to `references/*.md`, which SKILL.md tells the agent to read when needed. The previously undocumented `restore --force`, `advise --top / --verbose`, `models --all / --no-quota`, `quota --agent` and `transcript --tool-chars` are now documented; `argument-hint` lists every command.
- Tests: `python3 -m unittest discover -s tests` covers the board layout, reviewer and member launch flags, the inbox, remove, and the git exclude, without tmux or any agent CLI; `tests/test_docs.py` fails when a command or option is missing from the docs or a linked reference file is missing.
- `board --text` prints Markdown so it renders as tables when an agent relays it: a members table (member, state, CLI · model, quota, now, scheduled, updated), then the workflow chain, the recent messages as a list, and a quota table. A swapped model is flagged on its own line under the table; `|` in task text is escaped. The JSON form of `board` is unchanged.
- `board` reads the quota of every installed CLI, not only the ones the group's members use, so a CLI nobody has started yet still shows how much is left. Reading agy's quota starts its hidden probe (a few seconds, then cached for 10 minutes); `--no-quota` skips all of it.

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
