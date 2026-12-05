---
name: cerver-pool
description: Use the person's Cerver compute pool, their own computers plus any cloud sandboxes they connected, to run commands or hand a task to Claude Code or Codex. Use when a job needs a real computer, the person's files or machines, or more power than the bot has.
---

# Working on the person's computers through Cerver

## Setup (once)

These steps need Cerver's tools (`cerver_start`, `list_computers`, `run`, …). If you don't have them, ask the person to add Cerver as a remote MCP server and sign in when asked:

```
https://gateway.cerver.ai/mcp
```

Claude Code: `claude mcp add --transport http cerver https://gateway.cerver.ai/mcp`. Signing in creates a free account at cerver.ai; no key to paste. To add their own Mac or Linux machine, they run the one-line install shown at cerver.ai after signing in.

## Steps

1. Call `cerver_start` first. It says which computers this account can use and the next step.
2. Not sure which computer fits? Call `find_computer` with what the work needs. `list_computers` shows the whole pool: online or not, free or busy.
3. Two ways to do the work:
   - **Hand off a task:** `ask_agent` with the task in plain words. Claude Code or Codex runs it on a free computer, on the person's own subscription. Poll with `get_answer` until it says the agent finished.
   - **Run it yourself:** `start_computer`, then `run` with shell commands. Use `move_session` to move to another computer mid-task.
4. Call `stop_session` when done. A cloud computer turns off with it, so it stops billing. The person's own machines stay on.

Ask before anything that changes or deletes the person's files. The person sets what each app may do when they sign in; if a call is refused, say so and stop. Don't try another way around it.
