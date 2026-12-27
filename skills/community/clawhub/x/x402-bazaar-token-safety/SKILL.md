---
name: x402-bazaar-token-safety
description: |
  Check a token before you buy it, and get a guarded swap your own wallet signs, via x402 Bazaar (402.com.tr),
  on Base, Arbitrum and Solana. token-verdict returns SAFE / CAUTION / AVOID (honeypot and sell-tax simulation,
  owner powers, exit liquidity, deployer history) with the reasons and a max safe size. safe-swap runs the
  verdict, applies your rules (minVerdict, maxTradeUsd, allowlist, slippage) and returns an unsigned swap
  transaction that pays out only to your wallet, or STOP with the reason.
  Triggers: "is this token safe", "check 0x... before I buy", "rug check", "honeypot check", "swap safely",
  "buy X but only if it's safe", any buy of a fresh token on Base, Arbitrum or Solana.
  Payments via x402: USDC on Base or Solana, pay per call, no API key or account.
---

# x402 Bazaar

Pre-trade safety for agents: check the token, then swap with guards. Non-custodial: you sign, nothing is held.

**Base URL:** `https://402.com.tr` · **Docs:** `https://402.com.tr/llms.txt` · **Catalog:** `https://402.com.tr/api/catalog`
**Payment:** x402, USDC on Base mainnet or Solana mainnet, pay per call, no account.

## Endpoints

| Chain | Endpoint | Price | Returns |
|---|---|---|---|
| Base | `GET /api/x402/token-verdict?address=0x…&amountUsd=…` | $0.03 | `verdict` SAFE / CAUTION / AVOID, `confidence`, `headline`, reasons, `recommendedMaxSizeUsd` |
| Base | `GET /api/x402/safe-swap?sell=USDC&buy=0x…&amount=10&taker=0x…` | $0.04 | `decision` GO / STOP, every check, and on GO an unsigned `transaction` |
| Arbitrum | `GET /api/x402/arb-token-verdict?address=0x…` | $0.03 | The same verdict for an Arbitrum token |
| Arbitrum | `GET /api/x402/arb-safe-swap?sell=USDC&buy=ARB&amount=10&taker=0x…` | $0.04 | The same guarded swap on Arbitrum |
| Solana | `GET /api/x402/sol-token-verdict?mint=<SPL mint>` | $0.03 | The same verdict for a Solana SPL token (mint/freeze authority, Token-2022 extensions, Jupiter sellability) |
| Solana | `GET /api/x402/sol-safe-swap?sell=USDC&buy=SOL&amount=10&taker=<solana wallet>` | $0.04 | The same guarded swap on Solana, routed through Jupiter |

safe-swap options (all three chains): `minVerdict` (SAFE, CAUTION or UNKNOWN; default CAUTION), `maxTradeUsd`, `maxSlippageBps`, `allowTokens` (comma-separated allowlist); on Base and Arbitrum also `maxMarketLossPct` (refuse a quote this much worse than independent DexScreener prices).

## How to call (x402)

An x402 client handles the 402: it signs the USDC payment and retries.

```typescript
import { wrapFetchWithPaymentFromConfig } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm";

// account: a viem account for the agent wallet (USDC on Base)
const fetchWithPay = wrapFetchWithPaymentFromConfig(fetch, {
  schemes: [{ network: "eip155:8453", client: new ExactEvmScheme(account) }],
});
const r = await fetchWithPay("https://402.com.tr/api/x402/token-verdict?address=0x4ed4E862860beD51a9570b96d89aF5E1B0Efefed&amountUsd=100");
const { data } = await r.json(); // data.verdict → "SAFE" | "CAUTION" | "AVOID"
```

Pay from a plain wallet (EOA); a smart-account / EIP-7702 wallet may fail USDC payment verification.

## Practical flow

1. Before any buy of a token you have not checked: call the token-verdict for its chain. AVOID → do not buy. CAUTION → size at or below `recommendedMaxSizeUsd`.
2. To buy, call the safe-swap for that chain with `taker` = the wallet that will sign. On `GO`, check the returned `transaction` and send it from that wallet; on `STOP`, show the user the failed checks and stop.
3. The transaction goes only to a known router, sells exactly the amount asked and pays out to `taker`. If `needsApproval` is set, approve exactly that amount for that spender first, then call safe-swap again.

## Safety rules for the agent

- Send only the `transaction` returned for your own `taker`; never sign a transaction from another source as if it came from safe-swap.
- A verdict is a snapshot: re-run it before a large buy or a late exit.
- Tokenized stocks are not swapped (stock checks only). Not financial advice.

## Also available

MCP: hosted at `https://402.com.tr/mcp`, or `npx x402-bazaar-mcp`. Framework plugins: `x402-bazaar-agentkit` (npm), `langchain-x402bazaar` and `crewai-x402bazaar` (PyPI).
