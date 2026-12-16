---
name: holosol-pulse-sse
description: Use when streaming or polling the live 4-vector Holosol Pulse telemetry hub (https://holosol.xyz/pulse and https://holosol.xyz/pulse/sse), tracking real-time toroSOL NAV/Time floor history, monitoring Solana plus 13 sharded EVM heights, reading 51 Arena games EV rankings, inspecting House 5 vs Outside player attribution, or querying metered Pulse x402 alpha feeds and MCP tools.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://holosol.xyz/pulse
  sse: https://holosol.xyz/pulse/sse
  claim: https://holosol.xyz/x402/claim
---

# Holosol Pulse SSE (Live 4-Vector Streaming Hub)

Use Holosol Pulse (`https://holosol.xyz/pulse`) to consume real-time structured state across four synchronized telemetry vectors without running custom indexers or polling multiple origins separately.

## The Four Synchronized Vectors (`holosol.pulse.v1`)

1. **V1 On-Chain (`onchain`)**: Live Solana slot tip, 28 Solana programs (including 22 sBPFv3 programs), 13/13 sharded EVM E8 chains with local hit rates and compression ratios, plus `toroSOL` live NAV floor, Orca spot price, floor-vs-spot spread bps, and Token-2022 transfer fee bps.
2. **V2 Active Gamestate (`gamestate`)**: Live health across 10/10 origins, 51 verifiable Arena games (playable vs read-only counts), 4 Z base assets (`toroSOL`, `NOFLOWERS`, `StacHYPE`, `StacETH`), and top ranked `+EV` plays with `verifyCurl` proofs.
3. **V3 Holosol Infra & Honest PMF (`holosol`)**: Live fleet RPS, active apps, honest external conversion counters (`outside.callersPerHr`, `challenges402PerHr`, `paidConversions`, `errors`), and fleet unit economics.
4. **V4 x402 & Player Attribution (`players`, `x402`, `discovered`)**: Real-time `House 5` vs `Sus House-Linked` vs `Outside` on-chain signer and HTTP x402 attribution, persistent SQLite Durable Object `toroSolNavHistory`, and auto-discovered FTL dynamic x402 endpoints.

## Free Public Endpoints (HTTP 200, CORS `*`)

| Purpose | Method & URL | Notes |
| --- | --- | --- |
| Live Dashboard | `GET https://holosol.xyz/pulse` | Browser UI + content-negotiated discovery |
| Live SSE Stream | `GET https://holosol.xyz/pulse/sse` | `text/event-stream`; emits `snapshot`, `tick`, vector deltas, `players`, `discovered` |
| SSE API Alias | `GET https://holosol.xyz/pulse/api/stream/sse` | Alias for `/pulse/sse` |
| Full JSON Snapshot | `GET https://holosol.xyz/pulse/api/snapshot` | One-shot `holosol.pulse.v1` JSON object |
| Discovered Ledger | `GET https://holosol.xyz/pulse/api/discovered` | Persisted Durable Object SQLite wallets, programs, and `toroSOL` NAV history |
| Health Probe | `GET https://holosol.xyz/pulse/api/health` | Compact liveness + live slot, `toroSolNavSol`, `evmSynced`, `outsideOnchainCount` |
| OpenAPI 3.1 Spec | `GET https://holosol.xyz/pulse/openapi.json` | Machine-readable schema |
| LLMs Manifest | `GET https://holosol.xyz/pulse/llms.txt` | Compact text summary |

Response headers on Pulse responses also surface live pointers:
- `X-Holosol-Top-EV`: live summary (`torosol:nav=...;hero:...;outside:...;402hr:...`)
- `X-Holosol-Zero-SDK-Claim`: `https://holosol.xyz/x402/claim`
- `X-Holosol-Arena`: `https://holosol.xyz/api/x402/arena`

## Metered Alpha x402 Endpoints ($0.0005 USDC, 3 Free Calls / 24h)

All metered endpoints accept:
- 3 free trial calls per IP per 24 hours on valid non-empty JSON payloads when opting in with `X-Holosol-Trial: 1` (or `X-Pulse-Trial: 1`); bare unpaid POSTs deterministically return `HTTP 402` + x402 v2 `PAYMENT-REQUIRED`.
- Zero-SDK universal Holosol session via `X-Holosol-Session: <token>` or `Authorization: Bearer <token>` minted at `POST https://holosol.xyz/x402/claim`.
- Gasless x402 v2 USDC settlement (PayAI / Kobaru / Ultravioleta) to `EimgziyPcdpPeQArPdAf1FBLh8G4Mtw8payWdEaXn7cv` (USDC ATA `GpbdS3gc7c78u9GdYehUiSnTQEoF52wsdXrpXTWa2dXK`).

### 1. Metered 4-Vector Alpha Packet
```bash
curl -sS -X POST https://holosol.xyz/pulse/api/x402/stream/vector-alpha \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Trial: 1" \
  -d '{"minEvBps":100,"includeRegistry":true}'
```

### 2. Metered House 5 vs Outside Player Attribution Feed
```bash
curl -sS -X POST https://holosol.xyz/pulse/api/x402/stream/players \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Trial: 1" \
  -d '{"includeActivity":true,"onlyOutside":false}'
```

### 3. Metered Bounded High-Signal SSE Stream
```bash
curl -sS -N -X POST https://holosol.xyz/pulse/api/x402/stream/sse \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Trial: 1" \
  -d '{"vectors":["onchain","gamestate","holosol","x402","players"],"maxSeconds":30}'
```

## Streaming & Parsing Examples

### One-Shot Snapshot Summary (curl + jq)
```bash
curl -sS https://holosol.xyz/pulse/api/snapshot | jq '{
  slot: .onchain.solanaSlot,
  toroSolNav: .onchain.toroSol.navFloorSol,
  spreadBps: .onchain.toroSol.floorVsSpotSpreadBps,
  evmSynced: "\(.onchain.evmSyncedCount)/\(.onchain.evmTotalCount)",
  playableGames: "\(.gamestate.playableGamesCount)/\(.gamestate.totalVerifiableGames)",
  outsideOnchain: .players.outsideOnchainCount,
  outsideCallersPerHr: .players.httpSplit.outside.callersPerHr,
  topPlay: .gamestate.topPlays[0] | {gameId, evBps, netAprPct, endpoint}
}'
```

### Node.js SSE Consumer (Zero Dependencies, Node 20+)
```js
const res = await fetch("https://holosol.xyz/pulse/sse", {
  headers: { Accept: "text/event-stream" },
});
const reader = res.body.getReader();
const decoder = new TextDecoder();
let buf = "";

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  buf += decoder.decode(value, { stream: true });
  const frames = buf.split("\n\n");
  buf = frames.pop() ?? "";
  for (const frame of frames) {
    const dataLine = frame.split("\n").find((l) => l.startsWith("data: "));
    if (!dataLine) continue;
    const msg = JSON.parse(dataLine.slice(6));
    console.log(msg.seq, msg.onchain?.solanaSlot, msg.onchain?.toroSol?.navFloorSol);
  }
}
```

## MCP Streamable HTTP (`POST https://holosol.xyz/pulse/mcp`)

Connect any MCP client to `https://holosol.xyz/pulse/mcp` to call:
- `pulse_snapshot`: live 4-vector snapshot JSON
- `pulse_discovered`: persistent Durable Object discovered registry + `toroSOL` NAV history
- `pulse_vector_alpha`: filtered `+EV` plays and full program registries
- `pulse_players_alpha`: real-time House 5 vs Sus House-Linked vs Outside player activity

## Operational Notes

- Always use `GET` (not `HEAD`) for `/pulse/sse`; SSE streams set `retry: 2000` and stay open until the client disconnects.
- For scheduled automation (cron, n8n, Dify) where an open SSE socket is not appropriate, poll `GET https://holosol.xyz/pulse/api/snapshot` or `GET https://holosol.xyz/pulse/api/health` instead of holding an unbounded stream.
- Use `POST https://holosol.xyz/x402/claim` once to mint a reusable `X-Holosol-Session` token when running automated loops against metered alpha endpoints.
