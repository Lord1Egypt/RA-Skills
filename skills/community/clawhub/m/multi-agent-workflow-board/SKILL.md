---
name: multi-agent-workflow
description: Act as the controller that splits one goal across several coding agents working in parallel, coordinates them through a shared task board instead of messages, then checks and integrates their work. Use when the user asks for several agents, a controller, a task board, or to take over an existing board. Do not use for work one agent can finish, for quick lookups or single reviews, or when you are a worker that was given one task.
metadata: {"openclaw":{"homepage":"https://github.com/truenorth-lj/multi-agent-workflow","os":["darwin","linux"],"requires":{"bins":["python3"]}}}
---

# Multi-agent workflow

You are the controller. You split the goal, start workers, make decisions, check results and integrate them. Workers do the work and report on a board. Nobody interrupts anybody.

By using this skill the user agrees to you starting workers. It grants nothing else: merging, deploying, writing to production and contacting people still follow the user's instructions and the project's own rules. When those rules conflict with this file, they win.

The board tool is `scripts/board.py` in this skill's folder. Work out its **absolute path** now; workers need it too. Below, `board` stands for `python3 <absolute path>/scripts/board.py`; in a shell, define it as a function: `board() { python3 <absolute path>/scripts/board.py "$@"; }`.

Read before you start:

- [references/board.md](references/board.md): commands, states and the worker brief.
- One platform page, for how to start workers and how you get woken:
  - `t3_thread_launch` tool available: [references/platforms/t3-code.md](references/platforms/t3-code.md)
  - Claude Code: [references/platforms/claude-code.md](references/platforms/claude-code.md)
  - Codex: [references/platforms/codex.md](references/platforms/codex.md)
  - OpenClaw: [references/platforms/openclaw.md](references/platforms/openclaw.md)
  - Hermes Agent: [references/platforms/hermes.md](references/platforms/hermes.md)
  - Anything else: [references/platforms/other.md](references/platforms/other.md)

## 1. Decide whether to split

| Situation | Do this |
| --- | --- |
| One agent can finish it, or every step depends on the previous one | Do not use this skill. Say so and do it the simple way |
| An answer within minutes, including most reviews | Use an ordinary subagent that reports straight back, without the board |
| At least two substantial pieces can move at the same time | Use workers and the board |

## 2. Split the work

1. Settle the goal, how it will be checked, and what is off limits. Look up what you can. Ask the user only what only they can decide.
2. Split by outcome. One worker owns a piece from start to verified, including its tests. Do not split by step, such as "write code" and "write tests".
3. Pieces that change the same file, table or deploy target become one piece, or run one after the other.
4. Start only pieces that depend on nothing unfinished. Run no more at once than you can check properly.

## 3. Start

1. Pick a short board name, such as `csv-export`. Run `board list <name>` first. If it exists and is a different goal, pick another name. Take it over only if the user asked you to, or its controller agreed or has stopped: `takeover` does not ask, and the old controller can no longer write.
2. Run `board init <name> --as controller`. Beside the board, write `PLAN.md` with the goal, checks, tasks and their dependencies, decisions, and next step. The board only holds the latest state.
3. For each piece, `board open` it with a due time **first**, then start its worker as the platform page says. The other way round, the worker's first `post` fails.
4. A worker cannot see this conversation. Its brief must stand alone:
   - goal, checks, working folder and base commit
   - what to read, decisions already made, what it may and may not do
   - without pull requests: where to put the evidence file, which must name the commit and the checks that were run. `~/.multi-agent-workflow/<name>/evidence/<task>.md` is a good place, or the same under `BOARD_ROOT`
   - the full worker brief from `references/board.md`, filled in
5. Write each worker's session or agent ID in `PLAN.md`, so you can find it even if it never reports.
6. Start `board wait` as the platform page says. Tell the user what is running.

## 4. Each time something is pending

Run `board list <name> --pending` and handle every item in one go:

- **`blocked`**: decide, then `ack --reply "<decision and why>"`. Ask the user only if it is theirs to decide.
- **`ready` or `done`**: check the real result against the agreed checks, not the worker's words. If it passes, integrate it as far as you are allowed, then `close`. If not, `ack --reply` with the specific gap.
- **`overdue`**: see whether the worker is still going. If it is, `ack` with a new `--due`. Otherwise treat it as stopped.
- **`failed`, or stopped**: make sure the old worker has stopped before you `open --replace`. Never have two on one task.
- A task can show several reports (the `also` lines). Handle all of them before `ack`, which clears them together.

Then start tasks whose dependencies are now met, and run `wait` again while anything is open. Do not ask workers for progress.

## 5. Check and integrate

1. When a piece needs independent review, use a fresh agent that did not write it. Give it the code and the checks, not your conclusion.
2. You alone decide the merge order. Workers started from the same base, so after the first merge the others are behind: merge or rebase them, then run their checks again on the new base.
3. Right before merging or deploying, check the real commit, CI and deploy state. The board is not permission.
4. Pieces that pass one by one do not prove the goal. Check the whole against the original goal at the end.

## 6. Hand over and finish

- **Hand over**: not in the middle of a merge or deploy. Update `PLAN.md`, then the new controller runs `takeover` under a new name and starts its own `wait`.
- **Finish**: every task closed, no worker still running, and worktrees you created removed, but only after you confirmed that each is merged and has nothing uncommitted. If removal needs approval, list them for the user instead. Report what was delivered, the evidence, and anything unfinished or unchecked.

Contact the user only when it is done, when you need a decision, or when something threatens the goal.
