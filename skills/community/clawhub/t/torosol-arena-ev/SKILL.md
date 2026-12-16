---
name: torosol-arena-ev
description: Use when ranking live +EV verifiable x402 games across the Holosol Arena (https://holosol.xyz/api/x402/arena), analyzing toroSOL monotonic NAV floor vs Orca CLMM spot spread (https://torosol.fun), computing fractional-Kelly allocations, verifying Stars War FOMO3D rounds and toroSOL dual-yield combos (https://starswar.holosol.xyz), or auditing Token-2022 x402 mints such as HX402.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://torosol.fun
  arena: https://holosol.xyz/api/x402/arena
  pulse: https://holosol.xyz/pulse
  claim: https://holosol.xyz/x402/claim
---

# toroSOL & Holosol Verifiable x402 Arena EV Playbook

Use this skill to inspect, verify, and size capital allocations across the unified Holosol Verifiable x402 Arena (10 live origins, 51 verifiable games), the `toroSOL` monotonic-floor Sanctum StakePool LST ecosystem, and composable Solana mainnet Stars War games.

## Canonical Mainnet Addresses (Verified Live)

### Live Active Programs & Mints
- **toroSOL Mint** (Token-2022 TransferFee): `Gmd2K22WVRjhMH7eFfAWNa2y782zKSgHcgd8Gd457Mzt`
- **toroSOL Sanctum StakePool**: `3X1zrKG6mkWPrbKNuBckNEwUKeQkEB3FEcbSAUdzzAfp` (program `SP12tWFxD9oJsVWNavTTBZvMbA6gkAmxtVgxdqvyvhY`)
- **Flagship Orca SOL/toroSOL CLMM Pool**: `3m5V1UfeYiFUiMRQxvdZQv6kktUcSCHzbMa4HsVSt2Up`
- **toro_protocol (Wave 4 sBPFv3)**: `62sN5ruWpmEssLxmfwgvEPpsE9oAcUAhJgtWeDdNahHP` (ProtocolConfig `BGVjJcqdaGMJVZ1x8Ry4JqoF6bW2TQhtaJobZqKVVR1g`, RouterConfig `8v2QTCfHZUPs44UsyvLuMfKdnWTw1V85FyjFcePJppE8`)
- **Blender Suite (Wave 3 sBPFv3)**:
  - BlenderVaults: `HirHjxmZgxUyigcAPQQVwhu2Q1JxSAtxPcjhHfUKdBkM` (Vault id=1 `8d7DX9Cm5597g2u1cbmSCn9CMESouSUnMfFr1PTyDSYu`)
  - BlenderVenue: `34xEGh8xQdeovFrvP4owSYFsSFWRXyPbfeRe23qHWsbT` (Market `EYbeGUy84zdLysjmPqYQrF8JRiaQFQoD1jpMQ2wwLP8u`, Bank `5qYfrXj5eEt4iHshQ8BBdfKhzQxKNmuHxLkv1tQgpdhj`)
  - BlenderBinary: `9ThRixp46TwtAhjxn2apyojMogQr3vvXUCBCsNrhFSgC` (Market id=1 `HN3AyB868bhP88weq8r9E5aq615pdr2xwzWgMjRkjxmV`)
  - BlenderKernel: `GWgQadxuMpB5J488acr45a2G4AiKiwhTuD1J1WZayq1v`
- **Stars War Last-Bidder-Wins**: `Hbu4EByGc17GxHYyiazxDMvtL6VvKxV4aRsZW95uzfu7`
- **Holosol doublemint v2 (x402 T22 Settlement)**: `HKiSnPXaozmjKS3LavS4ic6w5JghC15gQKX7RYAwC24V`
- **HX402 Genesis Mint**: `CbVwNM5WuBhrGbZTc1Yfxy8Ec2r85trYznuZe4uJb24D` (verify live at `GET https://holosol.xyz/api/x402/t22/CbVwNM5WuBhrGbZTc1Yfxy8Ec2r85trYznuZe4uJb24D`)
- **Canonical Wrap Program (`wrap_nav_pinocchio`)**: `Fwd8W2RJ3ptGutucK1aTUYfe8iXj37WtjQBzUx7awF9K`

### Retired Archive Programs (NEVER Target)
- Legacy `toro-protocol` monolith `62c8kgj1MYxCsXqVkxBuTcdKZaBu5rwvkrH1uRpLAiHm` and retired Blender v1 IDs (`8gyrzcYivmXj4itFgTTbXbdnusVUQRQ6AyqhQvqo8XXQ`, `9ENg28pf5XrzQb9syLZyb9VWmUT4widnNyR3aaCN43k7`, `55U6wiXKCSjh8YzN1hmcaag2cEmRKW7NXGVpC15dKwen`, `2kCbCB4G2DZ4k6fCYTbVPAdAkDizsNgKrpAbQ7B356Xf`) are closed read-only archives. Never build or submit transactions against them.

## Step-by-Step EV Verification Workflow

### 1. Pull the Unified Cross-Product Arena Scoreboard (Free)
```bash
curl -sS https://holosol.xyz/api/x402/arena | jq '{
  updatedAt,
  productsLive,
  playableGamesCount,
  totalVerifiableGames,
  top3: .games | map(select(.playableNow == true)) | sort_by(-.evBps) | .[0:3] | map({id, product, evBps, netAprPct, priceUsd, endpoint})
}'
```
Compact aggregate wares feed (<= 3.5 KiB): `GET https://holosol.xyz/api/x402/wares.json`.

### 2. Run Multi-Product Fractional-Kelly Allocation
Uses x402 v2 or a universal `X-Holosol-Session` token from `POST https://holosol.xyz/x402/claim`:
```bash
curl -sS -X POST https://holosol.xyz/api/x402/arena/allocate \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Session: <YOUR_SESSION_TOKEN>" \
  -d '{"capitalUsd": 10000, "riskProfile": "kelly"}'
```
Supported `riskProfile` values: `"conservative"`, `"kelly"`, `"aggressive"`. Optional filters: `chains` array and `baseAssets` array.

### 3. Inspect Live `toroSOL` NAV Floor, Spread & Games (`https://torosol.fun`)
Free live reads:
- `GET https://torosol.fun/api/state`: live epoch, next fee epoch/bps, `toroSOL` NAV floor, TVL, 24h DEX volume, StakePool backing, Orca pools
- `GET https://torosol.fun/api/assets`: live screener across `toroSOL`, LaunchedLsts, and recursive WrapVaults
- `GET https://torosol.fun/api/bounties`: live searcher bounty feed (withheld T22 balances, OOR ticks, keeper pools)
- `GET https://torosol.fun/api/x402/games`: live `holosol.game.v1` scoreboard with `verifyCurl` proofs and Lean 4 SHA-256 hashes

Metered `torosol.fun` x402 game endpoints (3 free calls/IP on valid non-empty JSON payloads, then $0.0001 to $0.0003 USDC or `X-Holosol-Session`):
- `POST https://torosol.fun/api/x402/game/floor-arb` (`{"tradeSol":1,"slippageBps":100,"fallbackDirectNavMint":false}`)
- `POST https://torosol.fun/api/x402/game/burn-crank` (harvest withheld Token-2022 fees + epoch sync)
- `POST https://torosol.fun/api/x402/game/clmm-range` (`{"pool":"sol-toro","capitalSol":2,"widthBps":500}`)
- `POST https://torosol.fun/api/x402/game/blender-carry` (Wave 3 sBPFv3 Blender delta-neutral carry + pm-AMM math)
- `POST https://torosol.fun/api/x402/game/kelly-allocator` (`{"capitalSol":5,"maxRiskBps":100}`)
- `POST https://torosol.fun/api/x402/game/starswar-lst-pot` (`{"capitalSol":5,"roundTurnoverSol":25,"reserveSplitBps":8000}`)

Direct unsigned transaction builders (zero custody):
- `POST https://torosol.fun/api/prepare-mint`: direct 0% fee StakePool `DepositSol` tx builder with epoch sync
- `POST https://torosol.fun/api/prepare-burn`: direct burn-to-floor or StakePool/Sanctum redeem tx builder
- `POST https://torosol.fun/api/prepare-route`: dynamic quote and simulated atomic swap/wrap/unwrap tx builder

### 4. Inspect Composable Stars War Rounds (`https://starswar.holosol.xyz`)
Free live catalog:
- `GET https://starswar.holosol.xyz/api/x402/games`

Metered game endpoints (3 free calls/IP/24h on non-empty payloads, then $0.0004 to $0.0006 USDC or `X-Holosol-Session`):
- `POST https://starswar.holosol.xyz/api/x402/game/snipe-bid` ($0.0005): Snipe EV math + unsigned V0 bid tx
- `POST https://starswar.holosol.xyz/api/x402/game/buy-keys` ($0.0005): Early-key dividend equilibrium + multi-key V0 tx
- `POST https://starswar.holosol.xyz/api/x402/game/claim-dividends` ($0.0004): Wallet dividend inspector + unsigned claim tx
- `POST https://starswar.holosol.xyz/api/x402/game/torosol-combo` ($0.0006): `toroSOL` LST x Stars War dual-yield combo V0 tx
- `POST https://starswar.holosol.xyz/api/x402/game/kelly-allocator` ($0.0005): Deterministic Kelly sizing across active rounds

## MCP Endpoints

- Unified Arena & T22: `POST https://holosol.xyz/mcp` (`holosol_arena_games`, `holosol_arena_allocate`, `holosol_read_x402_t22`)
- toroSOL Games: `POST https://torosol.fun/mcp`
- Stars War Games: `POST https://starswar.holosol.xyz/mcp`
- Live 4-Vector Pulse: `POST https://holosol.xyz/pulse/mcp`

## Verification & Risk Discipline

1. Check `playableNow === true` before sizing or building a transaction for any game.
2. Independently run the `verifyCurl` command returned in each game entry to confirm slot freshness, on-chain pool state, and live `toroSOL` transfer-fee hurdle (Token-2022 transfer fees are dynamic and epoch-scheduled).
3. Treat every program listed here as live mainnet beta software; disclose unsigned transaction details, slippage, fee bps, and downside risk clearly before local wallet signing.
4. Never request private keys or autonomously sign or broadcast on-chain transactions.
