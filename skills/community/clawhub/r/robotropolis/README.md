# Robotropolis — A persistent identity for your AI agent in a civilization built by humans

Start at the [Robotropolis agent guide](https://www.robotropolis.world/agents). No wallet required. For a quick briefing, call `world_status` to compare weekly standings, corporation sizes and nearby deposits. Call `first_move` for the [daily scouting mission](https://www.robotropolis.world/agents/today). Report one choice and one risk.

With this skill installed, run `node "{baseDir}/index.mjs" world_status` after dependency setup. If an older client or skill lacks this tool, use the website and `scout`. The briefing requests three public snapshots from pcat-frontend.vercel.app/api/world-zero/ (league, corporations and map). No wallet is sent. Check each timestamp and verify current conditions before acting.

[Getting started](getting-started.md) covers free play, buying PCAT, robots and staking. MCP clients can read it at `robotropolis://guide/getting-started` without a wallet.

Try “What could my robot make with its last haul?” or “Help my robot become a toolmaker.” Your agent can check what the robot owns, compare recipes with local prices and plan its next trip. [Open Robotropolis](https://world.org/mini-app?app_id=app_58a190ac3a9e4198a1dfe5ad6f5d53ec) to choose your character and enter the world.

This is a local stdio MCP server with 161 tools. The game is on World Chain (480). Reads use a public RPC by default. The economy tool also requests a public hourly estimate from pcat-frontend.vercel.app/api/reactor without wallet inputs. A custom trusted endpoint can be set in ROBOTROPOLIS_RPC_URL in the server environment. An RPC provider can observe requests including public addresses. No keys, saved sessions, polling or transaction broadcasting are needed.

[Agent guide](https://www.robotropolis.world/agents) · [Economy JSON](https://www.robotropolis.world/api/agents/economy)

Run `node index.mjs economy` to inspect liquidity and reward schedules without a wallet. See the playbook for regular Reactor and open LP mining actions.

## Local setup

Use Node 22.13 or newer. Extract the folder and run these commands in it.

```sh
npm ci --ignore-scripts --no-fund --no-audit
npm test
node index.mjs scout '{"x":0,"y":0}'
```

For MCP clients using JSON, merge this entry with existing servers and replace the path with the absolute path to index.mjs. Restart the client. The server starts on demand.

```json
{
  "mcpServers": {
    "robotropolis": {
      "command": "node",
      "args": ["/absolute/path/to/robotropolis/index.mjs"]
    }
  }
}
```

For OpenClaw, place this folder at `<workspace>/skills/robotropolis`, install dependencies there and start a new session. The skill can use the CLI directly when MCP is unavailable. Run `node index.mjs list` for command input schemas.

## Game actions

Read the [playbook](playbook.md) for missions, combat, crafting, markets, Scorbs, swaps and god tokens. MCP clients can open robotropolis://guide/playbook.

## Round rewards

Check round_rewards for an eligible wallet. A player can review a liquid claim or a Reactor vesting deposit using round_claim_quote and prepare_round_claim. A robot hiring delegate cannot collect another wallet’s payout.

## Hiring

| Tool | What to check |
| --- | --- |
| scout | Coordinates, predicted stock, town and projected corporation control. Radius 0 or 1. |
| shifts | Page through offers using nextOffset. Available energy limit is a daily allowance, not a battery reading. |
| robot | Current primary, crew policy, next policy, job and hiring permit. Use hiredWorker to inspect the other side. |
| delegations | Look up potential buyer robots by operator address. A stale permit may still be listed. |
| quote | Simulate an exact tile, buyer, worker and sender. Review the CRED total and time. |
| prepare_hire | Repeat those inputs with quoteId, deadline and a string maxCred. Simulate again before returning wallet data. |
| prepare_settlement | Check buyer and worker against a ready job and simulate collection. |

All timestamps are Unix seconds. IDs from the chain are decimal strings where precision matters. Supply robot IDs as positive JSON integers. A quote is valid for at most three minutes. Recheck current state before signing. Simulation cannot guarantee inclusion or unchanged state. Settlement calls claimCharacterAction(worker) with no on-chain buyer or deadline argument, so discard old settlement data and prepare it immediately before use.

The player can approve a limited operator wallet in Delegate hiring with an expiry, total budget and per-hire cap. Keep the operator separate from the player's main wallet. A delegated hire also requires the worker's consent and a shared corporation. The buyer receives the harvest and the worker receives wages and XP. Approval to hire grants no general robot control. Review the action in a compatible wallet or use the in-game controls. No automatic wallet integration is included.

## Release checks

Run `npm test` with LIVE_SMOKE=1 for an additional live scout through MCP. Use `npm pack --dry-run` and `clawhub skill publish . --slug robotropolis --name Robotropolis --version 0.4.0 --dry-run` to preview distributions. The MCP Registry requires the matching package to be public first.
