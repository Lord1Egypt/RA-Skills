# Claude Code

**Start workers** with the Agent tool: `run_in_background: true`, and `isolation: "worktree"` if they change files. They use this session's permissions and stop when it ends. Tell each one to end with a single line, because the details are on the board.

For work that must outlive this session, use a background session instead:

```sh
claude --bg --name "<board>-<task>" "<brief>"
```

It prints an ID for `claude logs`, `claude stop` and `claude attach`, and moves to its own worktree before editing. The folder must already be trusted; if not, ask the user to open `claude` there once. The session may stop at a permission prompt that nobody sees; if a task goes quiet, check `claude agents --json` and `claude logs <id>`. Never add flags that skip permission checks unless the user asked for that.

**Get woken**: run `board wait <board> --every 1m --as controller` with Bash and `run_in_background: true`, `timeout: 7200000`, then end your turn. Claude Code wakes you when it exits. It also wakes you when a background subagent ends; if that report is already handled, end your turn again.

**Wait for a reply** (worker): run `wait-reply` in the foreground with a Bash `timeout` of 600000.
