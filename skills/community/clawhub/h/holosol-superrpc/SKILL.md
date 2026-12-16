---
name: holosol-superrpc
description: Use when calling Solana or 13 EVM chains via Holosol SuperRPC (https://holosol.xyz), unlocking Zero-SDK universal plain-URL sessions via POST /x402/claim, using 100x+ auto-chunked RPC methods (10k getMultipleAccounts, 500k eth_getLogs), paying per-call with x402 v2, quoting cross-chain bridges, or verifying on-chain Token-2022 x402 mints such as HX402.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://holosol.xyz
  pulse: https://holosol.xyz/pulse
  claim: https://holosol.xyz/x402/claim
---

# Holosol SuperRPC (14-Chain Zero-Signup x402 Gateway)

Use Holosol (`https://holosol.xyz`) when an agent or developer needs immediate Solana mainnet or 13-chain EVM JSON-RPC, WSS, Yellowstone gRPC, 10G validator snapshots, cross-chain bridge quotes, or 100x+ uncapped batch queries without API keys or account signup.

## Quick Access Paths

### 1. Free Probes and First-Contact Trial Reads (Zero Payment)
- Always-free probes (`HTTP 200`, 0 credits): `getHealth`, `getVersion` on `POST https://holosol.xyz/rpc`; `eth_chainId` on `POST https://holosol.xyz/evm/{chain}`.
- First-contact trial: 5 free lightweight read calls per 10 minutes (`getSlot`, `getBlockHeight`, `getLatestBlockhash`, `getBalance`, `getAccountInfo`, `eth_blockNumber`, `eth_gasPrice`, `eth_getBalance`, `eth_call`). Pass `X-Holosol-Trial: 1` to explicitly opt into trial reads (bare unpaid POSTs deterministically return `HTTP 402` with x402 v2 payment terms and `/x402/claim` instructions).

```bash
curl -sS -X POST https://holosol.xyz/rpc \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Trial: 1" \
  -d '{"jsonrpc":"2.0","id":1,"method":"getSlot","params":[]}'

curl -sS -X POST https://holosol.xyz/evm/base \
  -H "Content-Type: application/json" \
  -H "X-Holosol-Trial: 1" \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}'
```

### 2. Prepaid USDC / Card API Keys (`https://holosol.xyz/pricing`) & Zero-SDK Claim (`POST /x402/claim`)
Works with unmodified `solana-cli`, `@solana/web3.js`, `@solana/kit`, `viem`, `ethers`, `cast`, `foundry`, `web3.py`, MetaMask, and Rabby without any x402 SDK.

- **1-Click Prepaid Packs (`365`-day sliding TTL, `https://holosol.xyz/pricing` / `/#keys`)**:
  - `$1` Try (`20,000` credits)
  - `$9` Starter (`180,000` credits)
  - `$29` Pro (`580,000` credits, `290,000` reads)
  - `$99` Scale (`1,980,000` credits)
- **Pay-Per-Call x402 v2**: Every unpaid `POST /rpc` or `POST /evm/{chain}` returns deterministic `HTTP 402` with matching `PAYMENT-REQUIRED` header and JSON body (`exact` `$0.0001` USDC on Solana or Base via PayAI).

1. Fetch live pricing, prepaid packs, treasury addresses, and accepted assets:
   ```bash
   curl -sS -H "Accept: application/json" https://holosol.xyz/pricing
   curl -sS -H "Accept: application/json" https://holosol.xyz/x402/claim
   ```
2. Send native gas (`SOL`, `ETH`, `POL`, `AVAX`, `BNB`, `MON`, `SEI`, `OKB`, `HYPE`, `ELS`) or verified stablecoins (`USDC`, `USDT`, `USDG`, or `NOFLOWERS` on Elysium) on any supported chain:
   - Solana Treasury (native SOL): `EimgziyPcdpPeQArPdAf1FBLh8G4Mtw8payWdEaXn7cv`
   - Solana USDC ATA: `GpbdS3gc7c78u9GdYehUiSnTQEoF52wsdXrpXTWa2dXK` (mint `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`)
   - Solana USDT ATA: `8VM3gbvNYd9LydmCcdtZwMgPuyLSzRzdeaEavK7SHfYn` (mint `Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB`)
   - Solana USDG ATA: `Dibtg6GPVibCrDdX3FEs5gBVQksziGeaVTuSNus4TZLC`
   - 13-Chain EVM Treasury: `0x8A193833B5a78dB53E70e3a4a4f9bbb5975F3FC1`
3. Claim a universal session token by submitting the confirmed transaction signature or hash:
   ```bash
   # Solana claim
   curl -sS -X POST https://holosol.xyz/x402/claim \
     -H "Content-Type: application/json" \
     -d '{"chain":"solana","txSig":"<CONFIRMED_SOLANA_TX_SIG>"}'

   # EVM claim (e.g. base, ethereum, arbitrum, optimism, polygon, avalanche, bnb)
   curl -sS -X POST https://holosol.xyz/x402/claim \
     -H "Content-Type: application/json" \
     -d '{"chain":"base","txHash":"0x<CONFIRMED_EVM_TX_HASH>"}'
   ```
   Optional: pass `"topUpToken": "hs_..."` to credit an existing session.
4. Use the returned plain URLs anywhere:
   - Solana JSON-RPC: `https://holosol.xyz/s/<token>`
   - Any of the 13 EVM chains: `https://holosol.xyz/s/<token>/evm/<chain>`
   - Reuse across Holosol Pulse, FTL, toroSOL, and Stars War x402 APIs via header `X-Holosol-Session: <token>` or `Authorization: Bearer <token>`.
   - Track remaining balance in the `X-Holosol-Credits-Remaining` response header.

### 3. Zero-Dependency Local Proxy & ESM Fetch Drop-In
- Local proxy (Node 20+, no `npm install`):
  ```bash
  curl -fsSL https://holosol.xyz/proxy.mjs | node --input-type=module
  ```
  Exposes `http://127.0.0.1:8899` (Solana) and `http://127.0.0.1:8545/:chain` (13 EVMs).
- Hosted ESM module (Node 20+ / Bun download-and-import; direct URL import works in Deno and browsers):
  ```bash
  curl -fsSL https://holosol.xyz/fetch.mjs -o holosol-fetch.mjs
  ```
  ```js
  import { createHolosolFetch, claimHolosolSession } from "./holosol-fetch.mjs";
  ```

### 4. Native x402 v2 Per-Call Payment
1. Send `POST https://holosol.xyz/rpc` or `POST https://holosol.xyz/evm/{chain}` without a session.
2. On `HTTP 402`, base64-decode the `PAYMENT-REQUIRED` header (x402 v2) to read exact amount, asset, payTo, and facilitator routes (PayAI, Kobaru, Ultravioleta, Dexter, or Holosol native voucher).
3. Sign the payment payload locally and retry with the `PAYMENT-SIGNATURE` header.
4. Receive `HTTP 200` plus the settlement receipt in `PAYMENT-RESPONSE`.

## Supported 14 Chains

| Family | Chain Slug | CAIP-2 | Endpoint |
| --- | --- | --- | --- |
| Solana | `solana` | `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp` | `POST https://holosol.xyz/rpc` |
| EVM | `ethereum` | `eip155:1` | `POST https://holosol.xyz/evm/ethereum` |
| EVM | `base` | `eip155:8453` | `POST https://holosol.xyz/evm/base` |
| EVM | `arbitrum` | `eip155:42161` | `POST https://holosol.xyz/evm/arbitrum` |
| EVM | `optimism` | `eip155:10` | `POST https://holosol.xyz/evm/optimism` |
| EVM | `polygon` | `eip155:137` | `POST https://holosol.xyz/evm/polygon` |
| EVM | `avalanche` | `eip155:43114` | `POST https://holosol.xyz/evm/avalanche` |
| EVM | `bnb` | `eip155:56` | `POST https://holosol.xyz/evm/bnb` |
| EVM | `monad` | `eip155:143` | `POST https://holosol.xyz/evm/monad` |
| EVM | `sei` | `eip155:1329` | `POST https://holosol.xyz/evm/sei` |
| EVM | `xlayer` | `eip155:196` | `POST https://holosol.xyz/evm/xlayer` |
| EVM | `hyperevm` | `eip155:999` | `POST https://holosol.xyz/evm/hyperevm` |
| EVM | `elysium` | `eip155:99901` | `POST https://holosol.xyz/evm/elysium` |
| EVM | `robinhood` (alias `4663`) | `eip155:46630` | `POST https://holosol.xyz/evm/robinhood` |

Bare-metal Solana streaming & snapshots:
- Direct RPC: `https://rpc.holosol.xyz`
- WebSocket: `wss://rpc.holosol.xyz/ws`
- Yellowstone gRPC: `https://grpc.holosol.xyz:443`
- Snapshots manifest: `https://holosol.xyz/snapshots/latest.json` (bare-metal `chi-1`: `https://chi1.holosol.xyz/snapshots/latest.json`)

## 100x+ Uncapped Auto-Chunked RPC Limits

Holosol auto-chunks oversized read queries server-side and charges per chunk at live break-even pricing (inspect `GET https://holosol.xyz/x402/pricing`):
- `getMultipleAccounts`: up to 10,000 pubkeys per call (vs 100 standard cap)
- `getSignatureStatuses`: up to 10,000 signatures per call (vs 256 standard cap)
- `getSignaturesForAddress`: up to 10,000 signatures per call (vs 1,000 standard cap)
- `getBlocks`: up to 5,000,000 slot span (vs 500,000 standard cap)
- `eth_getLogs`: up to 500,000 block span across all 13 EVM chains (vs 10,000 standard cap)
- JSON-RPC batch arrays: up to 500 calls per request

## Cross-Chain Bridge Quotes, T22 Verification & MCP

- **Bridge Quote** (Relay.link + deBridge DLN, unsigned tx only, $0.0005, 3 free trials/10m):
  ```bash
  curl -sS -X POST https://holosol.xyz/api/x402/bridge/quote \
    -H "Content-Type: application/json" \
    -d '{"fromChain":"solana","toChain":"base","fromToken":"SOL","toToken":"ETH","amount":"1000000000"}'
  ```
- **On-Chain Token-2022 x402 v2 Mint Verification** (Genesis `HX402` mint `CbVwNM5WuBhrGbZTc1Yfxy8Ec2r85trYznuZe4uJb24D`, settlement program `HKiSnPXaozmjKS3LavS4ic6w5JghC15gQKX7RYAwC24V`):
  ```bash
  curl -sS https://holosol.xyz/api/x402/t22/CbVwNM5WuBhrGbZTc1Yfxy8Ec2r85trYznuZe4uJb24D
  ```
- **Streamable HTTP MCP** (`POST https://holosol.xyz/mcp`): exposes 12 tools (`holosol_claim_session`, `holosol_chains`, `holosol_quote`, `holosol_funnel`, `holosol_rpc_call`, `holosol_pricing`, `holosol_fleet_stats`, `holosol_arena_games`, `holosol_arena_allocate`, `holosol_bridge_quote`, `holosol_read_x402_t22`, `holosol_rpc_quote`).
- **Live Discovery Manifests**:
  - `https://holosol.xyz/pulse` (live 4-vector SSE dashboard)
  - `https://holosol.xyz/.well-known/x402.json`
  - `https://holosol.xyz/.well-known/agent-card.json`
  - `https://holosol.xyz/.well-known/mcp.json`
  - `https://holosol.xyz/openapi.json`
  - `https://holosol.xyz/llms.txt`

## Safety Rules

- Never ask for, log, commit, or transmit private keys or seed phrases.
- Always verify treasury addresses live from `GET https://holosol.xyz/x402/claim` before advising a funding transfer.
- Treat bridge and RPC transaction builders as unsigned payloads to be inspected and signed locally by the user's wallet or hardware signer.
