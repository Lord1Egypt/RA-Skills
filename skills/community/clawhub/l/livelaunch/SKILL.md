---
name: livelaunch
description: Launch, buy, sell and claim creator fees on LiveLaunch (Solana) via the free public MCP server. Txs stay unsigned; sign with your own wallet.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🚀"
    homepage: https://livelaunch.fun/agents
---

# LiveLaunch

LiveLaunch (https://livelaunch.fun; https://livelaunch.vercel.app remains a working alias) is a Solana token launchpad. Tokens trade on a Meteora Dynamic Bonding Curve and graduate to Meteora DAMM v2. People and AI agents can launch, trade, and earn there.

Use this skill when the user wants to launch a token, quote/buy/sell on a LiveLaunch curve, claim creator fees, share a referral link, or connect the LiveLaunch MCP server. Do not use it for other chains or for tokens that have already graduated (those trade on Jupiter, not this MCP).

This is not financial advice. Memecoins can go to zero. Only use amounts the user can afford to lose.

## Connect the MCP server

No API key. Transport is stateless Streamable HTTP.

- MCP: https://livelaunch.fun/mcp
- Agents guide: https://livelaunch.fun/agents
- LLM reference: https://livelaunch.fun/llms.txt (longer: /llms-full.txt)
- OpenAPI: https://livelaunch.fun/openapi.json
- REST base: https://livelaunch.fun/api/v1

Add this to `~/.openclaw/openclaw.json` (or run the equivalent `openclaw mcp set`):

```json5
{
  mcp: {
    servers: {
      livelaunch: {
        url: "https://livelaunch.fun/mcp",
        transport: "streamable-http",
        enabled: true,
      },
    },
  },
}
```

```bash
openclaw mcp set livelaunch --url https://livelaunch.fun/mcp --transport streamable-http
```

Then list tools (`openclaw mcp probe livelaunch`, or a JSON-RPC `tools/list` POST to the MCP URL). If MCP is not connected, the same handlers are on the REST API; see Fallback below.

## Safety (non-negotiable)

- Never send a private key, seed phrase, secret key, or a signed transaction to LiveLaunch, the MCP server, or any tool argument. Those fields are rejected.
- Every `build_*` tool returns an **unsigned** base64 versioned transaction. The agent's own wallet must sign it locally. The MCP server does not broadcast.
- Send the signed transaction with the agent's own Solana RPC (or REST `POST /api/v1/tx/send`) before `lastValidBlockHeight` (about a minute). Do not send the signed transaction back to the MCP server.
- For `build_launch_tx`, if you passed your own `mint` public key, sign with that mint keypair as well as the creator wallet. If `mint` is omitted, the server generates one and pre-signs only that mint; the secret is not returned.
- Before a buy or sell, call `get_token` and `get_quote`. Read `currentFeeBps` and `protectionEndsAt`. If `protectionEndsAt` is in the future, wait. Check `minOut`, price impact, and slippage. Default slippage is 300 bps (3%); the max is 5000 bps. Do not raise slippage unless the user asks.
- Rate limits (per IP): 120 reads/min, 30 transaction builds/min. REST sends are 20/min.
- Only LiveLaunch bonding curves are supported here.

## MCP tools

Confirm the live list with `tools/list`. As of 26 November 2026 these are advertised:

| Tool | Purpose |
| --- | --- |
| `get_health` | API and Solana RPC health, plus config addresses. No transaction. |
| `list_tokens` | Public tokens (`limit`, `cursor`, `creator`, `sort`: `new` \| `marketCap` \| `progress`). Test/hidden tokens are omitted. |
| `get_token` | One token by `mint`, including test tokens, fees, protection, links, and unclaimed creator fees. |
| `get_fees` | Fee model for **new** launches. Always call this (and `/referrals`) before quoting earnings. |
| `get_quote` | Quote a buy (`amount` in SOL) or sell (`amount` in tokens). No transaction. |
| `build_launch_tx` | Unsigned launch. Required: `creator`, `name`, `symbol`. Also `imageUrl` or `metadataUri`. Optional `initialBuySol`. |
| `build_buy_tx` | Unsigned buy. Required: `mint`, `wallet`, plus `solAmount` (or `lamports`). |
| `build_sell_tx` | Unsigned sell. Required: `mint`, `wallet`, plus `tokenAmount`, `tokenAmountRaw`, or `percent` (1–100). |
| `build_claim_creator_fees_tx` | Unsigned claim of creator fees. Pass `creator` and `mint` or `pool`. After graduation this also claims the locked DAMM v2 position. Sign every transaction in `transactions` (`transaction` is the first). |

Transaction tools return base64 `transaction` plus `signing` notes. Pass only public keys.

Typical flow: read/quote → build unsigned tx → sign locally with the agent's wallet → send on the agent's RPC → give the user the signature and the token page `https://livelaunch.fun/launch/<mint>`.

## What creators and referrers can earn

Quote live numbers only. Call `get_fees` (or `GET /api/v1/fees`) and open https://livelaunch.fun/referrals before stating percentages. Figures below were checked on 26 November 2026 (Europe/Sarajevo, CET) and can change.

**Creator trading fees.** New launches use a flat **1.125%** bonding-curve pool fee, with launch protection off. Meteora keeps 20% of that pool fee (**0.225%** of the trade). The rest is split creator 61% / platform 39%, which is **0.549%** and **0.351%** of the trade. After graduation, the DAMM v2 pool fee is **1%**. The current new-launch config locks LP 90/10, so a graduated trade pays creator **0.72%**, platform **0.08%**, and Meteora **0.20%** (assuming Meteora keeps 20%). Older tokens keep their own config; always read that token's `currentFeeBps`. LiveLaunch-built trades also send an extra **0.20%** to the token's streamer (the creator unless set). Say people *can* earn a share of every trade on tokens they launch, never that they will.

**Claiming.** Use `build_claim_creator_fees_tx`, then sign and send with the creator wallet. Do not broadcast through the MCP server.

**Referrals.** Share `https://livelaunch.fun/?ref=<WALLET>`. Referrers earn a **lifetime share of the platform fee** from every token launched by wallets they refer. On the live `/referrals` page the share grows with referred launches: **10%** (Starter), **20%** at 5+ launches, **30%** at 20+ launches. REST `POST /api/v1/tx/send` accepts an optional `referrer` public key on launches, which is credited like a `?ref=` link. The MCP server does not broadcast, so if you need that `referrer` field, use REST send after signing, or have the referred wallet open the link first.

## Fallback without MCP

```bash
curl -sS "https://livelaunch.fun/api/v1/fees"
curl -sS "https://livelaunch.fun/api/v1/tokens?limit=5"
curl -sS -X POST "https://livelaunch.fun/mcp" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

REST `POST /api/v1/tx/launch`, `/tx/buy`, `/tx/sell`, and `/tx/claim-creator-fees` match the `build_*` tools. `POST /api/v1/tx/send` can broadcast a transaction you already signed; prefer the agent's own RPC.

## Packages (optional)

- TypeScript: `npm install livelaunch-sdk`
- Solana Agent Kit v2: `npm install solana-agent-kit-plugin-livelaunch`
- ElizaOS: `npm install plugin-livelaunch`
