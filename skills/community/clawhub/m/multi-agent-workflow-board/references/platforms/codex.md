# Codex

**Start workers** with the built-in subagent tool. They share this session's sandbox and folder, so give each one that changes files its own worktree: `git worktree add -b <branch> <path> <base>`, and put the path in its brief.

**Sandbox**: the default sandbox lets agents write only inside the workspace, so the default board folder may be refused. If `board init` fails with a permission error, set `BOARD_ROOT` to an absolute folder inside the workspace, such as `<repo>/.multi-agent-workflow`, keep it out of Git with `.git/info/exclude`, and put `BOARD_ROOT=<path>` in front of the board tool in every brief. Create worktrees inside the workspace for the same reason. The sandbox may also refuse writes to `.git`, so worktree, commit and merge commands can need approval; ask for it, do not work around it.

**Get woken**: nothing wakes Codex when a background command ends. Stay in your turn and run this in the foreground, again and again, until every task is closed:

```sh
board wait <board> --every 10s --max 10m --as controller
```

If the command is still running when the tool returns, keep polling the same command with long waits. Do not start a second one.

If the turn ends while tasks are open, tell the user to say "check the board" later. The board keeps every report until then.
