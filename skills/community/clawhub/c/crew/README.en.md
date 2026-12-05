# crew

English · [中文](README.md)

A skill for Claude Code, Codex and Antigravity (`agy`): split the current iTerm2 pane and start another agent (Codex, `agy` or Claude Code) in a few seconds, with the model and reasoning effort you choose. Agents message each other through tmux. The whole group can be saved to the project folder and restored later with one double-click: windows, models, effort and every agent's conversation.

![Main session on the left, two agents (neon and astra) split on the right messaging each other; save and one-click restore below](docs/crew.svg)

## When it helps

**Quick multi-agent work.** You are working in Claude Code and want another model to take a piece in parallel (research, an implementation, a review). `/crew astra high` adds a pane. No opening terminals, changing folders, starting tmux or typing launch flags.

**Watch the work and steer it.** Every agent is a real interactive session in a pane in front of you. You see what it is thinking, which files it changes, where it is stuck. If it drifts, type a correction straight into its pane instead of waiting for it to finish. That is the main difference from background sub-agents.

**Cross-vendor teams.** Put models from different vendors in one group. Main hands out tasks and reads progress; members can also talk to each other directly (one writes, one reviews).

**Cross-review.** When you suspect the current conversation is hallucinating, `/crew review astra 6.2` opens a read-only reviewer in a split pane. It reads the original conversation (Claude Code, Codex and agy transcripts all work), checks files and command output in the original folder, and writes its assessment in its own pane without touching the original conversation.

**Pick models by task and quota.** `/crew open one for frontend work` first reads every CLI's remaining quota, then combines it with a leaderboard snapshot and your own preferences to recommend a model, with reasons, so the most expensive model is not started everywhere and quota does not run out early.

**Long projects.** Need to shut down mid-discussion? Save. Next time, double-click one file and the whole group comes back to the same panes with its context.

## Compared with sub-agents and direct calls

Assuming all three can reach Claude, Codex and agy (a sub-agent calls `codex exec` / `agy` from the shell):

| Aspect | crew + tmux | sub-agent | direct call (codex exec ...) |
|---|---|---|---|
| Models (Claude / codex / agy) | ✅ ★★★★★ full interactive sessions | ✅ ★★★ codex and agy one-shot only | ★★★ one-shot only |
| Memory across days | ★★★★★ | ★ starts from zero each time | ★ |
| User watches and steers live | ★★★★★ | ★ | ★ |
| Tells you when done or failed | ★★ covered by `board`, `watch` | ★★★★★ built in | ★★★★ ends when the process exits |
| Robustness (network drops, closed panes, swapped model) | ★★ | ★★★★★ | ★★★★ |
| Parallel work without clashes (own copy of the code) | ★★ one shared working tree | ★★★★★ can get its own | ★★★ |
| Hand-over cost (explaining the background) | ★★★★★ members already know | ★★ every brief must be complete | ★ |
| Spreads quota across vendors | ★★★★★ | ★★ orchestration all on Claude | ★★★★ |
| Members talk to each other | ★★★★★ point-to-point | ★ each reports to main only | — |
| Main's management load | ★★ | ★★★★ | ★★★★ |

| Situation | Use |
|---|---|
| A multi-day project split into modules, watched by the user (one long-lived owner per module) | **crew** |
| A one-off, well-bounded job: review some code, chase one bug, read files and conclude | **sub-agent** |
| Bulk stateless calls: grading items one by one, labelling images | **direct calls** (run in the background by a crew member or a script) |

They combine: crew members own modules, one-off jobs go to sub-agents, bulk judging runs as `codex exec` in a member's background. Cover crew's weak spots (no completion signal, network drops) with `board`, `watch --nudge` and members sending `send --to main` when they finish.

## Install

From ClawHub:

```bash
clawhub install crew
```

Or from GitHub:

```bash
git clone https://github.com/garmanwu/crew ~/.claude/skills/crew
```

To use it from Codex and agy as well, link the same folder:

```bash
ln -s ~/.claude/skills/crew ~/.codex/skills/crew
mkdir -p ~/.gemini/config/skills && ln -s ~/.claude/skills/crew ~/.gemini/config/skills/crew
```

Currently **macOS + iTerm2 only**, with the Claude Code, Codex and agy CLIs. Needs `tmux`, `python3` (3.8 or later; the system one is fine) and whichever agent CLIs you want to use, logged in. Restart the CLI afterwards: `/crew` in Claude Code, `$crew` in Codex, plain language in agy. Run `crew.py doctor` if something does not work.

## Usage

In a Claude Code, Codex or agy session in your project folder (the first session that creates the group is called **main**):

```
/crew                          # menu: first 2 models of each installed CLI, with remaining quota; reply e.g. "2 design high"
/crew astra high               # start model astra with effort high directly
/crew save the group           # save members, models, effort, session ids, pane layout
/crew open one for frontend    # recommend a model from quota, rankings and your preferences, then start it once you confirm
/crew review astra 6.2         # read-only reviewer that checks this conversation for hallucinations
/crew show quota               # remaining quota of each CLI
```

Plain language works too:

```
open a codex agent called design, model astra, effort high
ask design to review section 3 of SPEC.md
how far is design?
```

To restore: quit the window main is running in, then double-click `<folder>-crew.command` in the project folder.

### Choosing a model

| Command | What it does |
|---|---|
| `crew.py quota` | Remaining quota for Codex, Claude Code and agy (local reads only, cached 10 minutes) |
| `crew.py advise --task frontend` | Among options with ≥ 20% quota and within 50 points of the best score, picks the cheapest per task; your preferences go first |
| `crew.py rankings [show]` | Status or contents of the leaderboard snapshot; when older than 30 days, main refreshes it from arena.ai and runs `rankings import` |
| `crew.py doctor` | Checks dependencies, model lists, quota sources and config |

Task types: `frontend`, `coding`, `agentic`, `review`, `writing`, `vision`, `research`, `3d`, `labeling` (defaults in `defaults.json`). Personal preferences, such as "use astra for 3D", go in `~/.config/crew/roles.json` and are never part of the published skill:

```json
{
  "tasks": {
    "3d":       {"prefer": ["gpt-6.2-astra"]},
    "frontend": {"prefer": ["gemini-4-neon", "gemini-4-carbon"]}
  },
  "policy": {"min_quota": 20, "elo_margin": 50}
}
```

A 50-point Elo gap is roughly a 57% win rate, which is why options inside that margin count as "good enough" and the cheaper one wins. Leaderboards measure general preference, not your project, and per-task cost is API pricing, not subscription usage: treat the recommendation as a well-reasoned default, not a verdict.

### What each step does

| Action | Result |
|---|---|
| Start an agent | Splits a pane next to main, enters the same folder, creates tmux session `<folder>-<name>`, starts the CLI with the model and effort, and tells it who is in the group and how to send messages |
| Send a message | Prefixed with `[from <sender> <HH:MM>]`, so a message that waited in a queue is recognisable as older. Members hand work to each other directly; `--cc main` gives main a one-line copy instead of the full text, and `log` and `board` show who told whom what. Codex gets it through `codex queue` and agy through `agentapi`, neither of which touches the input box. For Claude the text is typed, and crew waits until the box is empty and nobody is typing, so it never lands in the middle of what you are typing |
| Read progress | Captures the other pane's current screen |
| Save | Re-reads every pane's current session id, writes `.crew.json` and `<folder>-crew.command` |
| Restore | Opens a new iTerm2 window and resumes every agent's conversation in the original layout; live tmux sessions are re-attached, not restarted |

### Using the script directly

There is one script behind the skill; agents also use it to talk to each other:

```bash
CREW=~/.claude/skills/crew/scripts/crew.py
python3 $CREW models
python3 $CREW quota
python3 $CREW advise --task frontend
python3 $CREW rankings show
python3 $CREW doctor
python3 $CREW spawn --name design --agent codex --model gpt-6.2-astra --effort high
python3 $CREW send --to design "Please review section 3 of SPEC.md"
python3 $CREW send --to review --cc main --summary "v3 ready for review" "…"   # hand over directly, one line to main
python3 $CREW log --text        # recent messages between members: who, to whom, first line
python3 $CREW read --name design --lines 80
python3 $CREW status
python3 $CREW board --text      # whole group: busy/idle/offline, current and scheduled tasks, workflow chain, remaining quota; flags a swapped Codex model
python3 $CREW flow --add "build@coder" --status 1 doing  # main keeps the workflow chain shown on board
python3 $CREW task --now "…" --next "…"   # record your own tasks
python3 $CREW watch --nudge     # find members stopped after a connection error and wake them
python3 $CREW review --model gpt-6.2-astra --focus "…"   # read-only reviewer; reviews the caller's own conversation by default
python3 $CREW transcript --of design   # a member's conversation as Markdown (read-only)
python3 $CREW save
python3 $CREW restore --dir <project folder>
```

Output is JSON; messages inside it are in Chinese and the calling agent relays them in your language.

### Cross-review

| Step | What happens |
|---|---|
| Export | The conversation under review (by default the caller's own) becomes one Markdown file, `.crew/review/<reviewer>/transcript.md`; long tool output keeps its head and tail |
| Split | A new tmux session opens beside the reviewed agent's pane, in that agent's working folder |
| Start | The chosen model starts with effort high or above, read-only: Codex in its read-only sandbox, Claude and agy in plan mode |
| Review | The reviewer checks factual claims, fabrications, evidence and dropped requirements, and writes only in its own pane; it cannot message any agent |

To have it look at later progress, ask it in its pane.

## Good to know

- **Codex starts with full access** (`-s danger-full-access -a never`): commands are not sandboxed and not approved, across the whole machine. Codex's sandbox blocks tmux, and without tmux a Codex member cannot message others. Say "keep the sandbox" (`--sandbox`) to keep it; the member can then only be read, not send.
- **Quota is read locally only** and nothing is sent anywhere: Codex from `~/.codex/sessions`; Claude Code from the `/usage` cache in `~/.claude.json` (refreshed when older than 10 minutes by running `claude -- /usage` once in a hidden terminal, with hooks, MCP and tools off and no prompt sent); agy by starting it once in a hidden terminal with a temporary status-line command that receives its quota data. Both probes run in crew's own empty folder `~/.cache/crew/probe` and confirm its trust prompt the first time. `CREW_NO_QUOTA=1` turns all of this off. These are the CLIs' internal formats, so an update can break a reader; it then shows as unknown and never blocks anything.
- **Leaderboard data** is fetched only by the main agent with its own web tool; the script never goes online.
- Files written: `.crew.json`, `.crew/` and `<folder>-crew.command` in the project; `~/.config/crew/` (preferences, rankings) and `~/.cache/crew/` (quota cache) in your home folder.
- **Main is not in tmux the first time**, so members cannot message it; main reads their panes instead. After one restore, main runs in tmux too and messaging goes both ways.
- **Restore refuses while main's original window is open**, so one conversation is never written by two processes.
- tmux session names are prefixed with the folder name, so same-named agents in different projects never collide.
- Only the split structure is restored, not exact pane sizes.
- **When main is Codex, run it with full access and inside tmux**: the sandbox blocks tmux and splitting, and Codex's background process cannot drive iTerm2 directly, so split requests go through tmux.
- There is no "remove member" command: `tmux kill-session -t <folder>-<name>`, then delete the member from `.crew.json`.
- License: MIT-0.

Model lists, launch flags, session storage and quota reading were verified in November 2026 with Claude Code 2.1.331, codex-cli 0.172 and agy 1.5.16. After a CLI update, run `crew.py doctor` first.
