---
name: claude-subagent
description: Delegate independent work, heavy exploration, implementation and test loops, reviews or worktrees to headless Claude Code. Resume numbered sessions in their original workspace. Skip trivial edits.
---

# Claude Code delegation

Use `claude-subagent doctor --json` to check the route and honor `policies.usagePolicy`. With proactive delegation, start independent tracks together, offload large investigations (15+ files or noisy logs), iterative fixes and dedicated specialists, and use a fresh reviewer for complex changes. Keep a single owner per file or shared runtime. Directly handle quick checks, single-file edits and strictly sequential steps.

## Run and resume
```bash
claude-subagent -C /path/to/repo --readonly "Trace session cleanup and report evidence."
claude-subagent -C /path/to/repo --agent test-runner "Run the focused suite and report failures."
claude-subagent -C /path/to/repo ps
claude-subagent -C /path/to/repo send 1 "Verify the fix against the original failure."
```

- Set `-C` (`--cwd`, `--workspace`) to the target directory. Its real path scopes numbered sessions, `send`, `fork`, `ps`, `stop` and `-c`. Default to the current directory. Use `ps --all` (`--status`, `--limit`, `--prune`) and `sessions prune [--all]` to monitor or clean up runs.
- Brief each worker on goal, scope, prohibited changes, essential facts, verification commands and return format. Pipe multiline briefs via stdin or `-p -`. Use `-w` to isolate writes and `--role review` or `--readonly` for independent review. See [team patterns](references/team-topologies.md).
- Defaults include strict MCP, no Chrome, bypassPermissions and persistent Claude Code transcripts (`--ephemeral` skips transcript persistence). Progress goes to stderr unless `-q`. Concurrent `send`/`-r`/`-c` on an active or unconfirmed round is atomically rejected (`fork <id>` or confirm `stop <id>` first), and `stop`/`rm`/`clear` verify full process-group exit and round ownership before modifying records. Inspect `show <id>` or `ps` before retrying interrupted work. See [recovery](references/exception-handling.md).
- Verify file changes, `git status --short`, `git diff --stat`, exit codes and integration yourself. Worktree changes stay on their branch until integrated. A successful CLI exit alone does not establish task completion.

## Setup and routing
Use saved settings in `~/.config/claude-subagent/config.json`. Inspect `claude-subagent models` for overrides. Native aliases passed to `-m` route to Claude, other models inherit the saved provider unless `--provider` is specified.

If missing, install via `uv tool install claude-subagent` (or `uvx claude-subagent` / `pip install claude-subagent`) when authorized. For exit 2 / SETUP_REQUIRED, use `claude-subagent setup --discover`. Confirm the persistent provider, model, delegation policy (proactive, ask-first or explicit-only) and reminders with the user before setup and delegation. Partial setup merges existing settings. See [recipes and flags](references/recipes-and-flags.md).
