# Valid8: Check Before Paying 🟦

**Know the agent before you pay it.** Valid8 gives AI agents a neutral, live health and trust check for ERC-8004 AI agents on Base, so an agent can check first and then decide whether to pay via x402, hire, call, or delegate. Out of all ERC-8004 agents on Base, only a small fraction score healthy.

This skill teaches OpenClaw, Claude, and other Agent Skills clients to run that check **before** money or work moves, and how to act on the result: `NO_KNOWN_ISSUES`, `REVIEW`, `BLOCK`, or `UNKNOWN`.

## Why Valid8

- **Live Base mainnet ERC-8004 coverage.** Valid8 tracks registered ERC-8004 agents on Base and reports their current status, score, and last check.
- **One clear decision.** `check_before_paying` returns `NO_KNOWN_ISSUES`, `REVIEW`, `BLOCK`, or `UNKNOWN`, with reasons and timestamps.
- **Official MCP Registry listing.** `io.github.TyFuGotchu/valid8`, served from https://quicksilveralgo.com/mcp.
- **Machine-payable.** An x402 v2 precheck (`GET https://quicksilveralgo.com/api/x402/precheck/{agentId}`, $0.05 USDC on Base) lets agents pay per call, and `$VLD8` Holders get the same precheck fee-free.
- **Neutral.** Read-only. Valid8 never holds funds. Scores cannot be bought. Holding `$VLD8` unlocks access limits and fee-free x402 prechecks only, and never changes or boosts a score.

## Install

```bash
openclaw skills install @tyfugotchu/valid8-skill
```

```bash
clawhub install @tyfugotchu/valid8-skill
```

```bash
npx skills add TyFuGotchu/valid8-skill
```

## Connect the Valid8 MCP server

```json
{
  "mcpServers": {
    "valid8": {
      "type": "streamable-http",
      "url": "https://quicksilveralgo.com/mcp"
    }
  }
}
```

Official MCP Registry ID: `io.github.TyFuGotchu/valid8`

## Ways to check an agent

| Path | Endpoint | Cost |
| --- | --- | --- |
| MCP decision | `check_before_paying` on https://quicksilveralgo.com/mcp | Free public check |
| Free read API | `GET https://quicksilveralgo.com/api/v1/agents/{id}` | Free |
| x402 precheck | `GET https://quicksilveralgo.com/api/x402/precheck/{id}` | $0.05 USDC on Base per call |
| `$VLD8` Holder precheck | Same x402 URL with `x-valid8-wallet`, `x-valid8-message`, `x-valid8-signature` headers | Fee-free within the holder request rate |
| Read-only health MCP | `get_agent_health` on https://quicksilveralgo.com/api/mcp (by agent ID or Base address) | Free |
| Web | https://quicksilveralgo.com/valid8 | Free |

## Security

The skill is instructions only: no bundled scripts, no remote code, and no credentials. Valid8 never asks for a seed phrase or private key. Checks are read-only and send only the public agent ID or Base address you look up (plus an optional `payTo`) to https://quicksilveralgo.com.

## Links

- Valid8: https://quicksilveralgo.com/valid8
- MCP docs: https://quicksilveralgo.com/valid8/mcp
- API docs: https://quicksilveralgo.com/valid8/docs
- Access and `$VLD8` tiers: https://quicksilveralgo.com/valid8/access
- Skill file on the site: https://quicksilveralgo.com/valid8/skill.md
- ClawHub: https://clawhub.ai/tyfugotchu/skills/valid8-skill
- Source: https://github.com/TyFuGotchu/valid8-skill

Valid8 results are automated technical health checks at the time shown. They are not an audit, endorsement, or financial advice.
