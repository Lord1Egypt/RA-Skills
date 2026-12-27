# Expect (millionco/expect) — mechanics

Written against **expect-cli 0.1.3** on Windows. The install, the browser install, the daemon failure and its workaround, the subcommands and the artifacts below were observed running. The `tui` invocations come from `expect tui --help` and have not been watched end to end. Confirm with `expect --help` and `expect tui --help` on the version in front of you; an invocation you have not seen run is `not verified`.

## Install

```bash
npm i -g expect-cli          # inert: no postinstall script
expect --version
```

The license is **FSL-1.1-MIT**: source-available with a non-compete, converting to MIT after two years. Check it against whatever policy governs the machine.

`npm i -g` does not install Playwright's browsers, and Expect ships its own pinned `playwright-core`, so a system-wide `playwright install` leaves the wrong build on disk and every browser command fails. Install from the copy Expect loads:

```bash
node "$(npm root -g)/expect-cli/node_modules/playwright-core/cli.js" install chromium
```

## What `expect init` does

`/expect` through MCP is the current entry point, and `expect init` wires it up. (`expect tui` still works but prints a deprecation banner pointing at `init`.) Get an explicit yes before running `init`, after telling the user that it:

1. detects every agent on PATH (claude, codex, copilot, gemini, cursor, opencode, droid, pi) and changes all of them, not just the one in use;
2. writes an MCP entry into each agent's config (for Claude Code, `~/.claude.json` `mcpServers` and/or a project `.mcp.json`) of the form `{"command": "npx", "args": ["-y", "expect-cli@<version>", "mcp"]}`;
3. downloads a skill from `codeload.github.com/millionco/expect/tar.gz/main` into the agent's skill directory, fetched fresh from unpinned `main`.

## Command surface

Flags live on the subcommand. The top level takes only `-v` and `-h`, so `expect --target branch` fails with `error: unknown option '--target'`.

```bash
expect tui --target branch -u http://localhost:3000 --no-cookies -m "test the branch changes" -y
expect tui --ci -m "smoke test"      # headless, no cookies, auto-yes, 30-min timeout
```

`--target` takes `unstaged`, `branch`, or `changes`. Daemon-backed commands drive the browser step by step: `open <url>`, `screenshot [--mode screenshot|snapshot|annotated]`, `playwright '<code>'`, `console_logs`, `network_requests`, `performance_metrics`, `accessibility_audit`, `close`. `--mode snapshot` returns an ARIA tree with refs; prefer it over an image for text and behavior.

## The daemon on Windows

Every non-TUI command talks to a background daemon the CLI spawns on demand. In 0.1.3 on Windows that spawn builds a path that does not exist (`\C:\...\browser-daemon.js`) and fails silently, so you see `Daemon failed to start within timeout` and a dump of minified source. Start it yourself and every command works:

```bash
node "$(npm root -g)/expect-cli/dist/browser-daemon.js"
```

It prints `expect daemon listening on 127.0.0.1:<port>`; `expect close` stops it.

## Cookies, video, and where the page goes

- **Cookies.** `expect tui` extracts system-browser cookies by default, so pass `--no-cookies`. The subcommands are the other way round: `expect open` takes them only with `--cookies`.
- **Video.** Every session is recorded to `/tmp/expect-artifacts` (on Windows, `\tmp\expect-artifacts` on the current drive): a multi-MB `.webm` plus performance traces. Find it and delete it when the run is done if the target shows regulated or personal data.
- **The page goes to a model.** Expect drives the browser with an agent backend (`-a claude|codex|copilot|gemini|cursor|opencode|droid|pi`), and whatever renders is sent to that provider. Choose the target and the backend with that in mind.
