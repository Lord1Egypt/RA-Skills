---
name: worktree-sandbox
description: >-
  Give every git worktree its own sandboxed Docker stack - its services (API, frontend dev
  server, database, whatever the project runs) plus a dedicated Chromium - so parallel sessions can run and browser-test different branches
  and API versions at the same time with no port, cookie, or profile collisions and no change
  to the application repo. Stacks are watchable live and drivable by agents over CDP. Use this
  skill whenever the user says "spin up this branch", "run each worktree separately", "sandbox
  my browser testing", "preview what's running", "which browser is mine", "wt up", or "wt ls" -
  even if they don't name the skill. Not for deciding what to test or writing e2e tests
  (e2e-verify), or for recording a test as video (record-browser-test).
---

# Worktree Sandbox

Each worktree gets a **slot** (1–20) running one Docker Compose stack. All services in a stack share one network namespace, so the API and dev server keep the ports the app hardcodes, and the stack's own Chromium reaches them on `localhost`. Stacks can't see each other. Two ports per slot reach the host, both on `127.0.0.1`:

| What | Host URL |
|---|---|
| Live view of the stack's browser (noVNC, interactive) | `http://localhost:<7900+slot>/vnc.html` |
| CDP endpoint for agents (Playwright / Chrome DevTools MCP) | `http://127.0.0.1:<9220+slot>` |

`scripts/wt.ps1` (PowerShell 7 on Linux, macOS, and Windows/WSL2) generates each stack's Compose file from the services in `~/.wt/config.json`. Config and per-branch state live in `~/.wt/`, never in a repo.

- Before the first `wt up` on a machine, read [references/setup.md](references/setup.md): prerequisites, every config field, private feeds, HTTPS, file ownership.
- To write the `services` block, read [references/stacks.md](references/stacks.md), and take commands and ports from the repo's own dev scripts and README. Don't guess a port.

## Commands

The branch defaults to the current worktree's branch.

| Command | Does |
|---|---|
| `wt init` | Creates `~/.wt/config.json` from `assets/config.example.json`. Once per machine. `wt` refuses to run while a service still has placeholders. |
| `wt up <branch> [-NoBuild] [-NoHook]` | Creates the worktree if missing (a new branch starts from the latest `base`), refreshes shared base worktrees that are behind, assigns a slot and starts the stack. A newly started stack opens its pages once their services answer and runs `hooks.afterUp` once (`-NoHook` skips it). |
| `wt ls` | Every slot: each service's health, view and CDP URLs. |
| `wt which` | Slot, ports, and URLs for the current worktree. |
| `wt logs <branch> [-Service <name>\|browser] [-Follow]` | Container logs. |
| `wt claude <branch> [-- <claude args>]` | Starts Claude Code in the worktree with MCP wired to that slot's browser. |
| `wt dashboard [-NoOpen]` | Writes and opens a page tiling every stack's live view. It updates itself as stacks start and stop. |
| `wt reload <branch>` | Reopens the start page and `browser.extraUrls` once their services answer, replacing stale tabs. |
| `wt down <branch> [-Purge]` | Stops the stack. `-Purge` also deletes its volumes, browser profile, and slot. The git worktree stays. |
| `wt chown <branch>` | Returns ownership of container-written files in the worktree to the user. |

Give the branch when passing claude arguments and put them after `--`, or PowerShell binds them to wt's own switches. The `wt` alias (`references/setup.md` §1) exists only inside PowerShell. From another shell, use `-Command`, because `pwsh -File` rejects `--`:

```
pwsh -NoProfile -Command "& '<skill-dir>/scripts/wt.ps1' claude <branch> -- -p 'smoke test'"
```

## Rules

1. **The application repo is never changed.** Containers write only gitignored build output into the worktree. Don't edit a hardcoded port or config to suit the sandbox: inside slot 3, `localhost:5000` already is slot 3's API. If something works only with a repo change, stop and tell the user what and why. Before reporting, run `git status --porcelain` in the worktree and quote it, including any line the sandbox caused.
2. **Use only your own slot.** Run `wt which` first. Sessions started with `wt claude` have `WT_SLOT`, `WT_CDP_URL` and `WT_VIEW_URL` set, and `playwright` and `chrome-devtools` MCP servers already pointed at the slot; otherwise connect with `chromium.connectOverCDP("<your CDP url>")`. Never stop, restart, attach to or `-Purge` another slot's stack, even one that looks idle, because another session may be using it. `-Purge` your own only when the user asks.
3. **Open the app in the stack's browser,** over CDP or the live view, at its normal dev URL. In a host browser that URL reaches nothing, or something else.
4. **A stack is up only when `wt ls` shows it and the page has loaded.** `wt up` can return while packages are still restoring. If a service stays `starting` for more than a few minutes, read `wt logs -Service <name>` and quote the first error. A check you didn't run is `not run`.
5. **Tell the user where to watch.** Give the live-view URL when browser work starts, so they can watch or take over. If `e2e-verify` is installed and driving the test, hand it your slot's CDP URL as the browser to use; otherwise drive the pages through the MCP tools.

## Report

End any sandbox task with this block:

```
Sandbox: slot <n> · branch <branch> · view http://localhost:<port>/vnc.html · CDP http://127.0.0.1:<port>
Health (wt ls): <service>:<up|starting|running|-> for each service
Repo clean: <quoted git status --porcelain output, or "clean (empty output)">
Not run: <checks skipped, or "none">
```

`running` means the service has no `port` in config, so its health can't be probed.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Edits don't hot-reload | Worktree on NTFS (`/mnt/c/...`, `C:\`). Move worktrees into the WSL filesystem, or set `"polling": true` and `wt up` again. |
| Restore fails with 401 | Private package feed needs credentials in the container. `references/setup.md` §5. |
| A service container exits | Wrong image version or command for this project. Read its log, then fix `image` / `command` in config. |
| A service stays `starting` | It listens on a different port than its `port` in config. Check its log for the address it printed. |
| `No free slots` | Ask the user which stopped branch to `wt down -Purge`. Don't pick one yourself. |
| Worktree files owned by root | `wt chown` (also runs on `wt down`). |
| Live view blank | Chromium restarts on its own; check `wt logs -Service browser`. |
| Live view says the site can't be reached | Chromium opened the page before the services were up. Once `wt ls` shows them `up`, run `wt reload <branch>`. |
| macOS over SSH: `keychain cannot be accessed ... does not allow user interaction` on pull | Docker's credential helper needs the login keychain, which an SSH session can't unlock. Run the first `wt up` from a terminal on the Mac so images are pulled and built there; `wt ls`, `which`, `logs` and `down` work over SSH. Running `wt` on the other machine with `docker.context` (`references/setup.md`) also avoids it. |
