---
name: vapor-browser
description: Drive persistent, isolated macOS WKWebView browser profiles via the `vapor-browser` CLI (prefer over raw MCP in terminal agents).
---

# vapor-browser (CLI-first)

Prefer the `vapor-browser` CLI over raw MCP in terminal coding agents (Claude Code, Codex, OpenCode, and Antigravity): 4× to 10× fewer tokens and zero tool-schema overhead. The daemon auto-starts locally on `127.0.0.1:7846` (set `VAPOR_BROWSER_URL` for a remote daemon over `rex forward` or Tailscale).

## Core loop

1. **Open or navigate** (profiles isolate cookies and storage: `default`, `work`, `staging`, and `claude:<id>`; add `--ephemeral` for a non-persistent tab):
   ```bash
   vapor-browser open https://example.com --profile work
   vapor-browser open https://example.com --ephemeral
   vapor-browser navigate <tabId> https://example.com/dashboard
   vapor-browser back <tabId>      # or: vapor-browser reload <tabId>
   ```
2. **Wait for SPA or async UI** before snapshotting (`--timeout` is in seconds):
   ```bash
   vapor-browser wait <tabId> --selector "[data-ready]" --timeout 10
   vapor-browser wait <tabId> --text "Dashboard"
   ```
3. **Snapshot** compact interactive refs (`@e1`, `@e2`, ...) and monotonic `epoch` (use `--out` for large pages):
   ```bash
   vapor-browser snapshot <tabId> --selector "main" --max-elements 150
   ```
4. **Act** with `@eN` and `--epoch <N>` (stale epochs fail closed; re-snapshot after navigation or DOM shifts):
   ```bash
   vapor-browser click <tabId> @e3 --epoch <N>
   vapor-browser type <tabId> @e5 "query" --epoch <N> --submit
   vapor-browser press <tabId> Escape
   ```
5. **Diagnose** console errors, uncaught exceptions, or failed requests when a page fails:
   ```bash
   vapor-browser logs <tabId> [--clear]
   ```

## Learned workflows

Use `vapor-browser capabilities <tabId>` to discover workflows for an open tab. A workflow with `matchesPage: true` can run on that page using the listed string inputs. Run `vapor-browser run <tabId> <name> --json '{"input1":"lamp"}'`. The user approves text fills in the native window and performs demonstrated clicks directly on the visible page. A `needsReview` result requires verifying the previous action before starting another run.

To record a workflow, run `vapor-browser teach <tabId> --as <name>`. The user selects **Start teaching**, demonstrates the clicks and text fields, and chooses **Return to agent** to save. Typed values are omitted from the saved spec, and the command returns the path to the editable offline `transform.js` module.

## Vision fallback (`<canvas>` and custom widgets)

When DOM refs are absent on canvas or custom controls, capture an annotated screenshot and click by coordinates:

```bash
vapor-browser screenshot <tabId> --annotate --out /tmp/page.png
vapor-browser click <tabId> --xy 420 260
```

## User handoff (SSO, 2FA, and CAPTCHAs)

Never type credentials or bypass CAPTCHAs: open the native WebKit window for the user instead. Whenever handing off a sign-in, 2FA prompt, CAPTCHA, or visual review, always pass `--message "<specific 1-sentence instruction naming the action and account>"` (and `--wait` on `show` when waiting for completion):

```bash
vapor-browser login work https://dash.cloudflare.com --message "Sign in to your work account, then choose Return to agent"
vapor-browser show <tabId> --message "Complete two-factor verification, then choose Return to agent" --wait
vapor-browser show <tabId> --hide   # conceal without closing the tab
```

`login` and `show --wait` display a native action footer (`Return to agent` and `Cancel`) below the page and return JSON `{ "status": "done" | "cancelled", "tabId": "...", "url": "...", "title": "..." }`. Choosing **Return to agent** completes the wait and leaves the page open with inactive **Returned** and **Hide** controls. Choosing **Cancel** or closing an active handoff hides the window and returns `cancelled`. Calling `show` again can update an unclaimed handoff; once an agent waits or requests a polling ID, its instructions stay fixed until the task finishes.

## Session history and polling handoffs

Use `open <url> --profile <name> --agent-session <id> --reason "<purpose>"` to record session provenance. Search visits with `history search "<words>" --profile <name> [--limit N] [--offset N]`, or pass `--desktop` for the user's direct desktop browsing. Start a non-blocking persistent-profile handoff with `handoff request <tabId> --message "<instruction>"` and poll `handoff status <request-id>` (`needsYou`, `done`, `cancelled`, or `interrupted`). Continue consequential actions only after the user completes the requested step and you verify the resulting page state.

## Daemon and packaging

- Installed via `./scripts/install.sh` as `~/Applications/VaporBrowser.app` (`town.vapor.browser`) with `~/.local/bin/vapor-browser` symlinked to its executable so `WKWebsiteDataStore`, Passkeys, and AutoFill stay bound to one bundle identity.
- Manage the background macOS `LaunchAgent`: `vapor-browser service install | status | uninstall`.
- Tune tab lifecycle manually: `vapor-browser serve --max-tabs 16 --idle-ttl 30m` (idle reaper, LRU tab cap, and macOS memory-pressure eviction).

## Tips

- Reuse open tabs with `vapor-browser tabs [--profile <name>]`, and close finished tabs with `vapor-browser close <tabId>`.
- Use `vapor-browser eval <tabId> "<js>"` for targeted read-only DOM queries when a full snapshot is unnecessary.
