---
name: matcha-agent
description: Drive the user's visible Matcha Search browser through its local agent bridge. Use when the user asks to open, inspect, navigate, click, fill or screenshot websites in Matcha Search, or when browser work should stay visible in the user's own Matcha window instead of a headless/hidden browser.
allowed-tools: Bash, Read
---

# Matcha Agent

## Overview

Use the bundled CLI to control the user's real Matcha Search window. Every action lands in a visible Matcha tab, is listed in the in-app activity panel, and can be stopped by the user at any time.

## Safety rules

- Work only inside the agent's Matcha tab unless the user explicitly says otherwise.
- Start with `ping`. If the bridge is unavailable, tell the user to enable **Privacy settings → AI agent control** in Matcha Search; do not fall back to another browser silently.
- Sensitive actions (submit, pay, send, delete, upload, sign-in, password/card fields) pause for the user's approval inside Matcha. When a command returns `approval_denied`, stop and report that the user declined.
- Never print or guess raw form values. Do not put passwords, card numbers or one-time codes in commands unless the user explicitly provided them for this task.
- If a command returns `ref_stale`, take a fresh `snapshot` and retry with the new ref.
- If the user stops the agent (`stopped`), do not reconnect or retry until the user asks again.

## Command runner

Run the bundled script with Node.js:

```powershell
node scripts/matcha.mjs <command> [options]
```

Resolve `scripts/matcha.mjs` relative to this skill folder. The CLI discovers the bridge from `%LOCALAPPDATA%\MatchaSearch\profile\agent.json`; the token is handled inside the CLI and must never be printed.

## Workflow

1. Check the bridge:
   ```powershell
   node scripts/matcha.mjs ping
   ```
2. Open or reuse a tab:
   ```powershell
   node scripts/matcha.mjs tabs create --url https://example.com
   node scripts/matcha.mjs tabs list
   ```
3. Navigate and wait:
   ```powershell
   node scripts/matcha.mjs goto --url https://example.com/path
   node scripts/matcha.mjs wait
   ```
4. Inspect before acting:
   ```powershell
   node scripts/matcha.mjs snapshot
   node scripts/matcha.mjs text
   ```
   Use `snapshot` refs (`m0`, `m1`, …) for clicks and fills. Refs are only valid for the latest snapshot.
5. Act conservatively:
   ```powershell
   node scripts/matcha.mjs click --ref m3
   node scripts/matcha.mjs fill --ref m5 --value "hello"
   node scripts/matcha.mjs press --key Enter
   node scripts/matcha.mjs scroll --direction down --amount 900
   ```
6. Verify visually when the result matters:
   ```powershell
   node scripts/matcha.mjs screenshot --path C:\path\to\shot.png
   ```
   Then read the saved screenshot if your environment supports images; otherwise summarize with `snapshot`/`text`.
7. Finish cleanly:
   ```powershell
   node scripts/matcha.mjs tabs close --tab-id <id>
   node scripts/matcha.mjs stop
   ```
   Close only the tab you created unless the user asked to keep it open.

## Commands

| CLI | Bridge method | Purpose |
|---|---|---|
| `ping` | `ping` | Check bridge and protocol version |
| `tabs list` | `tabs.list` | List live tabs and the active tab |
| `tabs create [--url U]` | `tabs.create` | Open a new agent tab |
| `tabs activate --tab-id ID` | `tabs.activate` | Focus a tab by bridge id |
| `tabs close --tab-id ID` | `tabs.close` | Close a tab |
| `goto --url U` | `goto` | Navigate the agent tab |
| `back` / `forward` / `reload` | same | History navigation |
| `wait` | `wait_for` | Wait until the agent tab is ready |
| `snapshot` | `snapshot` | Title, URL, visible text, interactive refs |
| `text` | `get_text` | Extract readable page text |
| `screenshot [--path P]` | `screenshot` | Save a PNG screenshot |
| `click --ref R` | `click` | Click a snapshot ref (highlighted first) |
| `fill --ref R --value V` | `fill` | Fill an input/textarea by ref |
| `press --key K` | `press` | Press a key on the focused element |
| `scroll [--direction up|down] [--amount N]` | `scroll` | Scroll the page |
| `stop` | `stop` | End the agent session in Matcha |

## Error handling

- `disabled` → agent control is off in Matcha settings; ask the user to enable it.
- `unauthorized` → the discovery file is stale; restart Matcha Search and retry once.
- `busy` → another bridge command is running; wait and retry.
- `approval_denied` → the user declined in Matcha; stop and report.
- `ref_stale` → take a new snapshot.
- `tab_not_ready` / `tab_closed` → recreate the tab with `tabs create`.
