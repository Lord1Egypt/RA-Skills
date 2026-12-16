---
name: baseguard-token-risk
description: Pre-trade token security, honeypot simulation, and rug-risk auditing on Base and Solana via BaseGuard x402 APIs. Use when an agent needs to vet an ERC-20 contract on Base or an SPL/Token-2022 mint on Solana before swapping, approving, or routing liquidity. Accepts a 0x EVM address or base58 Solana mint; returns deterministic JSON verdicts (ALLOW/CAUTION/BLOCK), risk scores (0-100), honeypot/tax/liquidity signals, and Paid-on-Proof billing (chargeOnError: false). Do not use for general price-only charts, CEX arbitrage, or non-Base/non-Solana chains.
---

# BaseGuard Token Risk & Pre-Trade Gate

Deterministic on-chain token risk auditing, honeypot simulation, and bundled pre-trade gating on **Base** and **Solana** via `https://baseguard.xyz`.

## Endpoints & Pricing (USDC on Base Mainnet)

| Endpoint | Method | Price (USDC) | Input | Output |
| :--- | :---: | :---: | :--- | :--- |
| `https://baseguard.xyz/api/v1/token-risk-audit` | `POST` | `$0.004` | `{ "address": "0x..." }` | Bytecode, EIP-1967 proxy, deployer & rug-risk score (`0-100`) |
| `https://baseguard.xyz/api/v1/deep-honeypot-audit` | `POST` | `$0.02` | `{ "address": "0x..." }` | Deep buy/sell transfer simulation, tax/honeypot & DEX liquidity audit |
| `https://baseguard.xyz/api/v1/solana-token-audit` | `POST` | `$0.004` | `{ "mint": "<base58>" }` | SPL / Token-2022 mintAuthority, freezeAuthority, top-10 concentration & risk score |
| `https://baseguard.xyz/api/v1/pre-trade-bundle` | `POST` | `$0.006` | `{ "address": "0x...\|<base58>", "chain": "base\|solana", "tradeSizeUsd": 1000 }` | 4-in-1 pre-trade gate: `verdict` (`ALLOW` / `CAUTION` / `BLOCK`), risk score, price, slippage bps & whale flow |

## Payment & Settlement Guarantees

- **Protocol:** `x402` (USDC EIP-3009 on Base Mainnet `eip155:8453`) or prepaid API key (`X-API-Key: bg_live_...`).
- **Recipient (`payTo`):** `0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5`
- **USDC Asset (Base):** `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`
- **Paid-on-Proof (`chargeOnError: false`):** If an upstream RPC or liquidity source fails, BaseGuard returns `HTTP 503` and settles `$0`. No funds are charged on failed evaluations.

## Decision Policy

When calling `/api/v1/pre-trade-bundle` before executing a swap:

- `ALLOW` — Proceed with execution within your configured slippage tolerance.
- `CAUTION` — Reduce position size, tighten slippage, or escalate to `/api/v1/deep-honeypot-audit` (`$0.02`) before signing.
- `BLOCK` — Abort trade immediately. Do not approve or route funds to the contract.

## Quickstart: `curl`

Probe any endpoint without payment headers to inspect the `HTTP 402` quote and schema:

```bash
# Base pre-trade 4-in-1 gate ($0.006)
curl -s -X POST https://baseguard.xyz/api/v1/pre-trade-bundle \
  -H "Content-Type: application/json" \
  -d '{"address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","chain":"base","tradeSizeUsd":1000}'

# Base contract risk audit ($0.004)
curl -s -X POST https://baseguard.xyz/api/v1/token-risk-audit \
  -H "Content-Type: application/json" \
  -d '{"address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"}'

# Deep honeypot & transfer simulation ($0.02)
curl -s -X POST https://baseguard.xyz/api/v1/deep-honeypot-audit \
  -H "Content-Type: application/json" \
  -d '{"address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"}'

# Solana SPL token audit ($0.004)
curl -s -X POST https://baseguard.xyz/api/v1/solana-token-audit \
  -H "Content-Type: application/json" \
  -d '{"mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"}'
```

With a prepaid API key (sub-100ms, no per-request EIP-3009 signing):

```bash
curl -s -X POST https://baseguard.xyz/api/v1/pre-trade-bundle \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $BASEGUARD_API_KEY" \
  -d '{"address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","chain":"base","tradeSizeUsd":1000}'
```

## Node.js with `@x402/fetch` + Allowlist

```ts
import { wrapFetchWithPayment } from "@x402/fetch";
import { privateKeyToAccount } from "viem/accounts";

const BASEGUARD_ORIGIN = "https://baseguard.xyz";
const BASEGUARD_PAY_TO = "0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5";

const account = privateKeyToAccount(process.env.AGENT_PRIVATE_KEY as `0x${string}`);
const fetchWithPayment = wrapFetchWithPayment(fetch, account, {
  maxValue: BigInt(50_000), // $0.05 USDC cap per call
});

export async function gateBaseToken(address: string, tradeSizeUsd = 1000) {
  const url = `${BASEGUARD_ORIGIN}/api/v1/pre-trade-bundle`;
  const res = await fetchWithPayment(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ address, chain: "base", tradeSizeUsd }),
  });

  if (res.status === 503) {
    // Paid-on-Proof: chargeOnError is false ($0 settled)
    throw new Error("BaseGuard upstream unavailable (HTTP 503, $0 charged)");
  }
  if (!res.ok) {
    throw new Error(`BaseGuard error ${res.status}: ${await res.text()}`);
  }
  return res.json();
}
```

## Coinbase AgentKit Allowlist Snippet

Add BaseGuard to your AgentKit x402 policy / allowlist so autonomous wallets can pay only verified BaseGuard endpoints:

```ts
export const BASEGUARD_X402_ALLOWLIST = {
  origins: ["https://baseguard.xyz"],
  payTo: ["0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5"],
  network: "eip155:8453",
  asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", // Base USDC
  maxPerCallMicroUsdc: 25_000, // $0.025 cap covers token-risk, solana, pre-trade-bundle & deep-honeypot
  chargeOnError: false,
} as const;
```

## `$1` Micro-Credit Topup (Prepaid API Key)

Avoid per-call x402 signing overhead by pre-funding a `bg_live_...` API key with as little as `$1` USDC on Base Mainnet (deposits of `$10`/`$25`/`$50` unlock `+5%`/`+10%`/`+15%` bonus credits):

1. **Request a quote:**
   ```bash
   curl -s -X POST https://baseguard.xyz/api/v1/credits/quote \
     -H "Content-Type: application/json" \
     -d '{"amountUsd":1}'
   ```
2. **Send `$1` USDC on Base Mainnet** (`0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) to `0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5`.
3. **Sign the EIP-191 ownership message** returned by the quote from the funding wallet and submit the transaction hash:
   ```bash
   curl -s -X POST https://baseguard.xyz/api/v1/credits/topup \
     -H "Content-Type: application/json" \
     -d '{"txHash":"0xYOUR_BASE_TX_HASH","signature":"0xYOUR_EIP191_SIGNATURE"}'
   ```
4. **Use the returned `apiKey` (`bg_live_...`)** in `X-API-Key` on any BaseGuard endpoint, and monitor remaining balance via `GET https://baseguard.xyz/api/v1/credits/balance`.

## References

- OpenAPI Spec: `https://baseguard.xyz/openapi.json`
- x402 Manifest: `https://baseguard.xyz/.well-known/x402.json`
- Methodology: `https://baseguard.xyz/methodology`
