# MCP paywall

`x402-sell mcp --config x402.sell.json` (or `npm run mcp` in the generated
project) speaks MCP over **stdio** and exposes exactly one tool:
`fetch_target`.

## The payment flow

1. The client calls `fetch_target` without payment.
2. The server returns an x402 `402` challenge in the tool result
   (`structuredContent` and a text copy), with the same price, `payTo` and
   network as the HTTP server.
3. The client sends the payment payload in the request's
   `_meta["x402/payment"]` and calls again.
4. The server verifies, runs the handler once, settles, and attaches the
   settlement receipt to `_meta["x402/payment-response"]`.

The handler calls the configured target **once, directly**. It does not call
the local paid HTTP endpoint, so the caller is not charged twice. A failed
forward returns `isError`, which cancels settlement.

## Tool input

```json
{
  "path": "/v1/quote?symbol=ETH",
  "method": "GET",
  "headers": { "accept": "application/json" },
  "bodyBase64": ""
}
```

`path` defaults to `/`; `method` defaults to `GET`. The tool result is the
target body as text plus `{ status, headers }` in `structuredContent`. The
same SSRF-safe join, header filtering and minimal child environment as the
HTTP server apply.

## Operational rules

- **stdout is the protocol.** Do not print logs, banners or debug output to
  stdout; use stderr. A stray line breaks the JSON-RPC stream.
- The same `x402.sell.json`, `allowPublic` consent and startup validation
  apply. A bad config exits `5`; a startup failure exits `1`. A mainnet wrap
  needs a typed price or `--accept-real-money`; a mainnet start needs the CDP
  or PayAI credentials in `~/.x402/facilitator.json` (mode `0600`).
- A settled call appends one line to `sales.jsonl` in the working directory.
- The client must support x402 MCP payment metadata. A client that cannot pay
  receives the challenge and no target call.
- Networks: Base and Solana mainnet, Base Sepolia and Solana Devnet, USDC,
  `exact`. Testnet uses x402.org; mainnet defaults to Coinbase CDP and can use
  PayAI via `X402_FACILITATOR_URL`.
  `X402_RPC_URL` is transport only — the network and asset come from the
  config's network.