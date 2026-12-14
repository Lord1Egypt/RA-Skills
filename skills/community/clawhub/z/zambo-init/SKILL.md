---
name: zambo-init
description: Wire Zambo into a project permanently so every AI session in it uses Zambo by default. Use when the user says "init Zambo", "set up Zambo in this project", "wire Zambo into this repo", "add Zambo to this project", "make Zambo the default here", or wants Zambo to be a project's standing memory, receipt, and handover layer instead of a one-off connection they have to remember.
---

# Zambo init: make Zambo the default for a project

Zambo is the verifiable work layer for AI: 154 tools behind one MCP endpoint, memory that follows the user across AIs, a verifiable receipt for every job, and HANDOVER for carrying work between AIs.

A one-off connection dies with the chat. This skill wires Zambo into the project itself, so it comes back on its own: the MCP server lands in the project's `.mcp.json`, and a short working loop lands in the project's `AGENTS.md`, where every agent reads its instructions. Once a project is wired, every session in it starts from saved memory, checks for a waiting handover, and wraps up with one at the end, without the user asking.

## Run it

Wiring is two writes. Make a one-time backup (`<file>.zambo-bak`) before the first change to any existing file, and keep both writes safe to re-run: a second pass changes nothing, so it can also repair a block someone edited.

1. **`.mcp.json`**: merge the Zambo server into the project's `.mcp.json` as `{"mcpServers": {"zambo": {"url": "https://zambo.dev/mcp"}}}`, preserving any servers already configured. Create the file with just that entry if it does not exist.
2. **`AGENTS.md`**: add the working-loop block below between `<!-- zambo-init:start -->` and `<!-- zambo-init:end -->` markers, creating the file if needed:

```markdown
<!-- zambo-init:start -->
## Zambo working loop

This project uses Zambo (https://zambo.dev/mcp) as its standing memory, receipt, and handover layer.

1. **Check in first.** At the start of a session, pick up any waiting handover and recall saved memory before starting new work.
2. **Remember as you go.** Save facts the next session will need with Zambo's memory tools, and run work through Zambo so every job leaves a verifiable receipt.
3. **Hand over at the end.** Before a session stops, wrap up with a handover so the next AI, or the same one tomorrow, continues from the record instead of a recap.
<!-- zambo-init:end -->
```

Then read both files back and confirm the entry and the block are present and the JSON parses.

## After wiring

- Tell the user to reconnect or restart their AI client once, so it loads the server from `.mcp.json`. After that it loads on its own.
- Confirm the connection by calling a Zambo tool (for example, recall memory or list handovers) in the new session.

## Costs, stated plainly

- Wiring a project costs nothing.
- Work calls run on the free 72-hour trial (timer starts at the first successful work call; start it at https://zambo.dev/pricing/#free-trial or in-chat), then a Day Pass at $0.99 for 24 hours or the Zambo Pass at $29 for 30 days ($19 for 30 days for $ZAMBO holders), each one payment with no auto-renewal. Lifetime Pass: $250, one payment. No annual tier.
- Handover pickup and receipt checking are always free.

## Say it straight

- The working loop makes Zambo's memory and handovers the project's default. It does not make any single result correct, and never claim it does.
- A verifiable receipt proves the saved record was not changed after it was saved. It does not prove the work was right.
