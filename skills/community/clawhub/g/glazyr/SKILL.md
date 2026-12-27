---
name: glazyr
description: 'Browse the web through Glazyr, a local MCP browser built for agents: it serves a page''s semantic tree instead of screenshots or DOM snapshots, so reading and acting on pages costs a fraction of the tokens. Use for web research, reading articles and documentation, checking facts and prices, and click/type flows on JavaScript-driven pages. Do NOT use for tasks that need screenshots, pixel layout, or visual verification — Glazyr has no pixels — and not on macOS, which has no build yet.'
license: MIT
metadata:
  openclaw:
    emoji: '👁'
---

# Glazyr — a browser built for agents

Glazyr is a patched Chromium whose page-content producer writes the page's semantic tree directly into shared memory. The MCP bridge curates that tree for token cost and exposes it as ten tools. Everything runs on your own machine: no account, no API key, no telemetry, nothing phones home. It is free.

Computers don't have eyes. Your agent doesn't need screenshots of a page — it needs the page's structure, text, and controls, addressed by node id with real layout geometry. That is what Glazyr serves.

## When to use

- Reading articles, documentation, and reference pages
- Web research across multiple pages
- Checking facts, prices, and availability
- Click and form flows on JavaScript-driven pages

## When NOT to use

- Tasks that need screenshots, pixel layout, or visual verification — Glazyr serves structure and text, never pixels
- macOS — no build exists yet (Linux x64, or Windows via WSL2)
- Local files — this is a web browser, not a filesystem tool

## Requirements

- Linux x64, or Windows with WSL2 (on Windows the server runs inside WSL2; bare `npx` on win32 exits by design)
- Node.js 18+
- Python 3.10+ with `python3-venv` (stock Debian/Ubuntu: `sudo apt install python3-venv`)
- ~450 MB disk. **First run downloads the browser bundle (~106 MB) and builds an isolated Python environment under `~/.glazyr` — expect a minute or two of silence. Do not retry or spawn a second server during first launch.**

## Setup

Install this skill with the clawhub CLI (there is no `openclaw skills install`):

```bash
clawhub install @slashmcp/glazyr
```

The skill folder must end up flat in the *active agent's* workspace, at `skills/glazyr/SKILL.md`. If your agent doesn't list `glazyr` among its skills after installing, check which workspace the agent actually runs from — installs land in the current directory's workspace, which is not always the live one — and move the folder there.

Then register the Glazyr MCP server. OpenClaw comes in two generations; check which you have with `openclaw mcp list`. If that answers, use route A. If it says `unknown command 'mcp'`, your build routes MCP through **mcporter** — use route B.

### Route A — native MCP

Preferred — the CLI probes the server before saving it:

```bash
# Linux, or inside WSL2
openclaw mcp add glazyr --command npx --arg -y --arg @glazyr/mcp@0.3.9
```

Or write the entry into `~/.openclaw/openclaw.json` under `mcp.servers` — `command` `npx`, `args` `["-y", "@glazyr/mcp@0.3.9"]`. On Windows (OpenClaw native, Glazyr in WSL2) use `command` `wsl.exe`, `args` `["-d", "<your-distro>", "-u", "root", "--", "npx", "-y", "@glazyr/mcp@0.3.9"]` instead:

```json
{
  "mcp": {
    "servers": {
      "glazyr": {
        "command": "npx",
        "args": ["-y", "@glazyr/mcp@0.3.9"]
      }
    }
  }
}
```

Verify with `openclaw mcp probe glazyr` — it should list the ten tools. In session they surface as `glazyr__glazyr_<tool>`.

### Route B — mcporter (e.g. OpenClaw 2026.2.x)

Add the server to the workspace's `config/mcporter.json` under `mcpServers`, same command/args pattern as route A (on Windows use the `wsl.exe` form described there, with your distro name):

```json
{
  "mcpServers": {
    "glazyr": {
      "command": "npx",
      "args": ["-y", "@glazyr/mcp@0.3.9"]
    }
  }
}
```

Restart the gateway (`openclaw gateway restart`), then verify with `mcporter list` — it should show `glazyr (10 tools)`. On this route the tools are called through mcporter, e.g. `mcporter call glazyr.glazyr_navigate url="https://example.com"`. **That verify is a one-time setup step for the human — in a browsing session, do not run `mcporter list` as a pre-flight (see discipline rule 1).**

## The ten tools

| Tool | What it does |
| --- | --- |
| `glazyr_status` | Browser state, process, shared-memory region status |
| `glazyr_navigate` | Navigate; returns a summary map first (~250 tokens on a large article) |
| `glazyr_peek` | Filtered page state — the normal read |
| `glazyr_peek_raw` | Unfiltered state — the escalation path, use sparingly |
| `glazyr_peek_subtree` | Zoom into one container or element subtree |
| `glazyr_find` | Search page structure for matching nodes or text |
| `glazyr_click` | Click by node id, using layout geometry from the browser itself |
| `glazyr_type` | Focus an element and type |
| `glazyr_scroll` | Scroll the viewport |
| `glazyr_trace` | Read the session's local, hash-chained trace (summary, failures, verify) |

## Exact argument names — use these, verbatim

Wrong argument names fail validation and waste a full turn. The ones agents get wrong:

- `glazyr_navigate` — `url` (not `href`, not `address`)
- `glazyr_find` — `query` (not `text`, not `search`)
- `glazyr_peek_subtree`, `glazyr_click`, `glazyr_type` — `node_id` (snake_case, **not** `nodeId`, not `id`, not `node`)

When a call returns a validation error, fix the argument name from this list and retry the same call once — do not change strategy because of a naming error.

## Browsing discipline

Most of Glazyr's saving comes from *how* you read, not just what you read. Follow this order:

1. **No pre-flight.** Never run a health check (`mcporter list`, `glazyr_status`, a process poll) before your first Glazyr call of a session. Call `glazyr_navigate` directly — if the server is unreachable, that call itself reports it: one turn instead of three.
2. **Navigate first, read second.** `glazyr_navigate` returns a summary map, not the page. Orient yourself on the map before spending tokens on content.
3. **Find before you read — one find per fact.** If you know what you're looking for, `glazyr_find` locates it. Don't read a whole page to find one fact. And once find has located the section, your next call is a *read* (`glazyr_peek` or `glazyr_peek_subtree`), never a second find with a different string. A second find is only for a first find that returned zero matches.
4. **Rankings and lists: skip the zoom.** If the task asks for ranked or listed items — top N, best-selling, standings, leaderboards, catalogs, directories — the page is a list page by definition. After find, take the full `glazyr_peek`. Do not use `glazyr_peek_subtree` on a list page at all: the zoom has nothing to grab in one flat table, and each probe costs a full turn.
5. **Peek, then zoom — with an escape hatch.** On ordinary structured pages, `glazyr_peek` is the normal read and `glazyr_peek_subtree` zooms into one section — never re-read the whole page for one container, *unless the escape hatch fires*: a "crumb" is a `glazyr_peek_subtree` result under ~100 tokens that does not contain the data you need. After **two** crumbs in a row on the same page, stop zooming and take the full `glazyr_peek` immediately. Do not probe a third subtree.
6. **Raw is the escalation, not the default.** Reach for `glazyr_peek_raw` only when the curated view is genuinely missing something. It is the expensive view.
7. **Act by node id, never by coordinates.** `glazyr_click` and `glazyr_type` address elements directly (argument: `node_id`); their acknowledgments carry the asserted result inline — read them instead of re-checking the page.
8. **Trust the stub.** A repeat read of an unchanged page returns a short stub instead of the full payload. The page has not changed; don't pay to confirm it.
9. **Check the trace before repeating yourself.** On multi-step tasks, `glazyr_trace` shows what the session already did — consult it before re-running steps.
10. **Turns cost more than tokens.** Every tool call re-reads your context. A 7,000-token full peek in one call is cheaper than five 100-token probes in five calls. When in doubt between one bigger read and several small ones, take the bigger read.

## Troubleshooting

- **`unknown command 'mcp'`** — your OpenClaw routes MCP through mcporter. Use Setup route B.
- **Agent doesn't list the glazyr skill** — it's installed in the wrong workspace, or nested under an `@owner` folder. It must sit flat at `skills/glazyr/SKILL.md` in the workspace the agent actually runs from.
- **Validation error on a tool call** — you used a wrong argument name (most often `nodeId` instead of `node_id`). Fix it from the "Exact argument names" list above and retry the same call; the page and the tool are fine.
- **Subtree reads keep returning almost nothing** — the page is probably one flat table or list. Stop zooming: on a list page go straight to the full `glazyr_peek` after find (discipline rule 4); elsewhere, two crumbs means the same (rule 5).
- **Server silent on first run** — it's downloading the bundle and building its Python environment. Wait it out; a second spawn makes it worse.
- **Server exits immediately on Windows** — you used the bare `npx` form. Use the `wsl.exe` form above.
- **`python3-venv` missing** — the bridge's environment can't build. `sudo apt install python3-venv`, then retry.
- **Anything else** — `glazyr_status` reports browser, process, and shared-memory state; start there.

## More

- Site and benchmarks: https://glazyr.com
- Package: https://www.npmjs.com/package/@glazyr/mcp
- Source: https://github.com/mcpmessenger/glazyr-mcp
