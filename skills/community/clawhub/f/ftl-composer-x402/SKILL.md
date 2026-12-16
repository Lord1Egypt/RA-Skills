---
name: ftl-composer-x402
description: Use when querying FTL's live 37-DEX Solana LP firehose (https://ftl.holosol.xyz), building atomic 1-transaction Solana LP zap-in, zap-out, rebalance, migration, or multi-step CPI batches via lp-zap v4 (ETZVHjJsKTN6xdByfuEmaNmxmYDzpp8LmiTzpNqX4AnQ), scanning hot pools and whale LPs, auditing token safety, or invoking FTL's 650+ x402 v2 endpoints and MCP tools.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://ftl.holosol.xyz
  pulse: https://holosol.xyz/pulse
  claim: https://holosol.xyz/x402/claim
---

# FTL 37-DEX Solana LP Firehose & Atomic Composer (`lp-zap` v4)

Use FTL (`https://ftl.holosol.xyz`) to discover active Solana LP flows across 37 indexed DEX venues and compile non-custodial, live-simulated atomic V0 transactions via the mainnet `lp-zap` v4 Composer (`ETZVHjJsKTN6xdByfuEmaNmxmYDzpp8LmiTzpNqX4AnQ`, 1 bp fee on fee-enabled composed hops, 0 custody).

## Access & Payment Model

- **Free Discovery & Telemetry (`HTTP 200`)**:
  - `GET https://ftl.holosol.xyz/api/status`: live lanes, slot tip, rolling hourly message/event rates
  - `GET https://ftl.holosol.xyz/api/venues/solana`: all 37 indexed Solana LP DEX program IDs
  - `GET https://ftl.holosol.xyz/api/feed?chain=solana&limit=50`: live LP events (optional `&venue=<slug>`)
  - `GET https://ftl.holosol.xyz/api/leaderboard/wallets?chain=solana`: active Solana LP wallets
  - `GET https://ftl.holosol.xyz/api/composer/health`: composer health, `lp-zap` v4 program ID, fee bps, recognized programs
  - `GET https://ftl.holosol.xyz/api/composer/idl/:program`: shipped or on-chain Anchor IDL
  - `GET https://ftl.holosol.xyz/api/x402/games`: free verifiable LP capital-game catalog
  - `GET https://ftl.holosol.xyz/.well-known/x402.json` and `GET https://ftl.holosol.xyz/openapi.json`
- **Metered x402 v2 Micro-APIs** ($0.0002 to $0.001 USDC per call):
  - Gasless Solana USDC settlement (0 SOL gas) via PayAI (`https://facilitator.payai.network`), Kobaru (`https://facilitator.kobaru.io`), or Ultravioleta (`https://facilitator.ultravioletadao.xyz`).
  - Zero-SDK universal session reuse: claim a session once via `POST https://holosol.xyz/x402/claim` and pass `X-Holosol-Session: <token>` on every FTL request.

## 17 Core x402 v2 Endpoints

### Atomic LP Zaps (`lp-zap` v4)
- `POST /api/x402/lp-zap/in` ($0.0005): Build atomic 1-tx Solana LP zap-in.
  Required fields: `owner`, `mint`, `amount`. Optional: `slippageBps`, `preference`, `pool`, `venue`, `transactionVersion`, `computeUnitLimit`, `simulate`, `allowSequentialFallback`, `checks`.
- `POST /api/x402/lp-zap/out` ($0.0005): Build 1-tx atomic Solana LP zap-out to SOL or USDC.
  Required fields: `owner`. Optional: `venue`, `pool`, `position`, `mint`, `outputMint`, `removeBps`, `slippageBps`, `transactionVersion`, `computeUnitLimit`, `simulate`.
- `POST /api/x402/lp-zap/rebalance` ($0.0008): Rebalance Solana CLMM or DLMM LP range atomically.
- `POST /api/x402/lp-zap/migrate` ($0.001): Migrate Solana LP atomically across 37 DEX venues.

### Atomic Composer & Diagnostics
- `POST /api/x402/composer/intent` ($0.0005): Compile a natural-language Solana intent into a live-simulated atomic V0 transaction.
  Required fields: `payer`, `intent`. Optional: `maxPlans`, `maxSteps`, `slippageBps`, `simulate`, `requireAtomic`, `targetMint`, `recipient`, `allowedPrograms`.
- `POST /api/x402/composer/batch` ($0.0004): Compose up to 8 Solana CPI steps with live output-delta patching and post-condition `checks`.
  Required fields: `payer`, `instructions`. Optional: `before`, `after`, `checks`, `options`.
- `POST /api/x402/composer/learn` ($0.0008): Greedy parallel on-chain researcher (IDL inflate, ProgramData, recent tx sampling, constant accounts, CPI callees, recipes).
- `POST /api/x402/composer/diagnose` ($0.0003): Diagnose failed Solana transactions with concrete repair hints.

### Routing, Scanning & Risk Audit
- `POST /api/x402/swap/atomic` ($0.0002): Quote and build atomic 37-DEX Solana V0 swap via `lp-zap`.
  Required fields: `inputMint`, `outputMint`, `amount`. Optional: `userPublicKey`, `slippageBps`, `minOutAmount`, `transactionVersion`, `maxHops`, `mode`, `intermediateMints`.
- `POST /api/x402/pools/hot` ($0.0002): Scan hot 37-DEX Solana LP pools by velocity, inflow, venue, and risk flags (`excludeFlags: ["honeypot_fee", "ladder"]`).
- `POST /api/x402/wallets/top-lps` ($0.0003): Rank top Solana LP whales and live copy-LP zap signals.
- `POST /api/x402/holdings/xray` ($0.0003): Inspect Solana wallet holdings, LP positions, and unwind paths.
- `POST /api/x402/token/safety` ($0.0003): Audit Solana mint risk, Token-2022 extensions, holder concentration, and LP depth.
- `POST /api/x402/idl/decode` ($0.0002): Decode Solana program IDLs and raw instructions.

### Verifiable Capital Games
- `POST /api/x402/game/copy-lp` ($0.0005): Rank verifiable Solana copy-LP whales and unsigned copy-zap builders.
- `POST /api/x402/game/fee-sniper` ($0.0005): Scan live Solana LP pools by fee yield and net EV bps.
- `POST /api/x402/game/kelly-lp` ($0.0006): Compute fractional-Kelly Solana LP sizing (`capitalSol`, `maxRiskBps`, optional `wallet` + `buildTx: true`).

### 633+ Dynamically Discovered Program Endpoints
FTL automatically indexes live mainnet instructions into `/api/x402/d/{program}/{instruction}` endpoints (e.g., Jupiter v6 routes, Meteora DLMM/DAMM, Raydium CLMM/CPMM, Orca, PumpSwap). List current dynamic routes via `GET https://ftl.holosol.xyz/openapi.json` or `GET https://holosol.xyz/pulse/api/discovered`.

## Copy-Paste Workflow Examples

### 1. Scan Hot Pools Excluding Risk Flags
```bash
curl -sS -X POST https://ftl.holosol.xyz/api/x402/pools/hot \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Session: <YOUR_SESSION_TOKEN>" \
  -d '{
    "windowHours": 6,
    "sort": "alpha",
    "venues": ["meteora-dlmm", "raydium-clmm", "pumpswap"],
    "minInflow": 5,
    "youngOnly": true,
    "excludeFlags": ["honeypot_fee", "ladder"],
    "limit": 10
  }'
```

### 2. Build a Simulated Atomic LP Zap-In
```bash
curl -sS -X POST https://ftl.holosol.xyz/api/x402/lp-zap/in \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Session: <YOUR_SESSION_TOKEN>" \
  -d '{
    "owner": "<USER_SOLANA_PUBKEY>",
    "mint": "<TARGET_TOKEN_MINT>",
    "amount": "100000000",
    "slippageBps": 100,
    "preference": "auto",
    "transactionVersion": "0",
    "simulate": true
  }'
```

### 3. Compile a Natural-Language Intent into an Unsigned V0 Tx
```bash
curl -sS -X POST https://ftl.holosol.xyz/api/x402/composer/intent \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Session: <YOUR_SESSION_TOKEN>" \
  -d '{
    "payer": "<USER_SOLANA_PUBKEY>",
    "intent": "wrap 0.01 SOL into wSOL",
    "maxPlans": 3,
    "simulate": true,
    "requireAtomic": true
  }'
```

## MCP Streamable HTTP (`POST https://ftl.holosol.xyz/mcp`)

Point MCP-capable clients to `https://ftl.holosol.xyz/mcp` to access FTL's core composer, zap, safety audit, and dynamically discovered instruction tools directly.

## Non-Custodial Execution Checklist

1. Run `/api/x402/token/safety` before zapping into an unfamiliar mint (check freeze authority, mint authority, Token-2022 transfer fee bps, and LP depth).
2. Always pass `"simulate": true` on zap, swap, intent, and batch builders and inspect simulation logs plus balance deltas before presenting a transaction.
3. Add explicit `checks` bounds (`kind: "min"`) on `/api/x402/composer/batch` calls to guard slippage on-chain.
4. Never request private keys or broadcast transactions automatically without explicit user approval and local wallet signing.
