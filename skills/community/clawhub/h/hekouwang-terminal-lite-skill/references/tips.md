# 10 daily tips (free build)

Ordered by how often you will use them. Each entry: when to reach for it, the command, one pitfall.

1. **Preview the install**: `./bin/hkw install --dry-run` lists every file and system setting it would touch. Drop `--dry-run` only after reading it.
2. **Slow network in China**: `CN=1 ./bin/hkw install` uses mirrors. Use it first when the install stalls at `portable-ruby` or `SSL_ERROR_SYSCALL`.
3. **Do not run install on an existing `.zshrc`**: run `./bin/hkw migrate` for the report, then `--apply`. It migrates by paragraph, so `for…done` and continued commands stay intact.
4. **Look without switching**: `./bin/hkw theme preview ember` renders a whole fake terminal — prompt, eza listing, git diff, syntax colors — without touching your real config.
5. **See everything at once**: `./bin/hkw theme list` prints the gallery with a 16-swatch strip per theme.
6. **Read the plan before writing**: `./bin/hkw theme plan ember` lists the managed files first; nothing is written.
7. **Undo a switch**: `./bin/hkw theme rollback` restores a pre-switch snapshot; snapshots are not pruned automatically.
8. **One-line health check**: `./bin/hkw doctor --status` shows theme / follow / Node / semantic / Ghostty-reload state. Add `--json` for machine-readable output.
9. **Check shell syntax safely**: `./bin/hkw doctor --profile` runs `zsh -n` without executing your configuration.
10. **Read the uninstall list first**: `./bin/hkw uninstall --dry-run` shows what will be restored; then run `./bin/hkw uninstall`.

## One for AI CLIs

`Shift + Enter` inserts a newline instead of submitting. If you write multi-line prompts for Claude Code or CodeBuddy, this is the one you will use every day.
