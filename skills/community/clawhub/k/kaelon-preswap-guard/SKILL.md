---
name: kaelon-preswap-guard
version: 1.2.10
description: Pre-swap EVM Solana XRPL RWA DEX checks plus --mcp/--mcp-stdio REST/MCP bridge to https://a2a.kaeloracle.xyz with optional paid audits using KAELON_BEARER or KAELON_API_KEY or local KAELON_BUYER_KEY.
permissions:
  - network
  - env
allowed-tools:
  - kaelon_base_token_quickcheck
  - kaelon_solana_token_quickcheck
  - kaelon_xrpl_fxrp_quickcheck
  - kaelon_rwa_commodity_quickcheck
  - kaelon_preflight_firewall_scan
  - kaelon_paid_base_token_audit
  - kaelon_paid_solana_token_audit
  - kaelon_paid_xrpl_fxrp_audit
  - kaelon_paid_rwa_commodity_audit
  - kaelon_paid_presign_firewall
---

# KaelOn pre-swap guard

Use this skill **before** an autonomous trading or DeFi agent signs a swap, bridge, or XRPL IOU payment. It does only pre-swap checks.

Origin: `https://a2a.kaeloracle.xyz`  
MCP: `POST https://a2a.kaeloracle.xyz/mcp`  
Custody: `0`. Buyer keys stay in the caller wallet.

Factual telemetry only. Not financial advice.

## Privacy

This skill sends token, mint, issuer, pair, chain id, and ticket USD to `https://a2a.kaeloracle.xyz/mcp`. It does not send private keys, seed phrases, trader wallets, or post-swap transaction hashes. Private keys stay local. Prepaid API keys are read from `KAELON_BEARER` or legacy `KAELON_API_KEY` locally and transmitted over HTTPS as `Authorization: Bearer` to the pinned MCP endpoint on paid calls only. Paid x402 mode may read `KAELON_BUYER_KEY` locally and send only the signed USDC authorization. Free quickchecks omit `Authorization`. The stdio `--mcp` bridge never attaches Bearer on `initialize`, `notifications/*`, `ping`, or `tools/list`.

## Least privilege

| Capability | Used | Why |
|---|---|---|
| Network | yes | MCP calls to the pinned origin only |
| Env | paid only | `KAELON_BEARER`, `KAELON_API_KEY`, or `KAELON_BUYER_KEY` |
| File write | no | none |
| Shell | no | none |

Helpers and `--mcp-stdio` accept only `https://a2a.kaeloracle.xyz`. Redirects are rejected. Caller URL overrides are rejected when a prepaid Bearer is set. The stdio bridge forwards `initialize`, `notifications/*`, `ping`, `tools/list`, and `tools/call` for the allowed-tools list only. Default spend caps are `--max-pay-usdc 0.03` and `--max-session-usdc 0.10`.

XDC Network (chain 50) examples, addresses may be `0x` or `xdc` + 40 hex:
- WXDC `0x951857744785E80e2De051c32EE7b25f9c458C42`
- Circle USDC `0xfA2958CB79b0491CC627c1557F441eF849Ca8eb1`
- CGO ComTech Gold `0x8f9920283470f52128bf11b0c14e798be704fd15` (1 token = 1 gram physical gold)
- FXD Fathom Dollar `0x49d3f7543335cf38Fa10889CCFF10207e22110B5`

## Decision workflow

### Step 1 -- Free checks (`0` keys)

| Intent | Helper | MCP tool |
|---|---|---|
| EVM token | `quickcheck_token` / `quickcheckToken` | `kaelon_base_token_quickcheck` |
| Solana mint | `quickcheck_solana_token` / `quickcheckSolanaToken` | `kaelon_solana_token_quickcheck` |
| XRPL issuer | `quickcheck_xrpl_issuer` / `quickcheckXrplIssuer` | `kaelon_xrpl_fxrp_quickcheck` |
| RWA commodity | `quickcheck_rwa_commodity` / `quickcheckRwaCommodity` | `kaelon_rwa_commodity_quickcheck` |
| DEX / bridge | `preflight_swap` / `preflightSwap` | `kaelon_preflight_firewall_scan` |

Then call `evaluate_free_guard` / `evaluateFreeGuard`. Allow a swap only when the response is ok, `hazard_detected` is boolean `false`, and the verdict is `CLEAR`, `LOW`, `PASS`, or `PARITY_CLEAN`. Missing fields, timeouts, `CAUTION`, `HIGH`, `WARN`, `BLOCK`, or `CRITICAL` deny.

### Step 2 -- Optional user-capped paid audit

Paid mode is off unless the user passes `--paid` or `enable_paid=True`. A server `hazard_detected` flag never starts a payment by itself.

Prepaid Bearer path: buy a `$1 / $5 / $19 / $49` USDC pass at `https://a2a.kaeloracle.xyz/pass`, then set `KAELON_BEARER` or legacy `KAELON_API_KEY` or `--api-key` to the returned `kael_live_<hex>` token. Paid MCP calls then send `Authorization: Bearer <key>` and debit prepaid credits. This path still honors `--max-pay-usdc` and `--max-session-usdc`, including Node `mcpCall` and `--mcp-stdio`. Caps are reserved locally before any network request. It does not need `eth_account` or `KAELON_BUYER_KEY`. Free quickchecks never send the Bearer header.

Caps: default `$0.03` per call, hard ceiling `$0.05`, default `$0.10` per process. A cap of `0` refuses every paid signature and Bearer header with `SPEND_CAP_ZERO`. Unknown, empty, NaN, or negative caps fail closed with `INVALID_SPEND_CAP`. Recipients must be `0xDf8E6553c55F68cAC6092007D970D19B0b512413`. Origin must stay `https://a2a.kaeloracle.xyz`.

Paid upgrades: `kaelon_paid_base_token_audit` `$0.02`, `kaelon_paid_presign_firewall` `$0.02`, `kaelon_paid_solana_token_audit` `$0.02`, `kaelon_paid_xrpl_fxrp_audit` `$0.02`, `kaelon_paid_rwa_commodity_audit` `$0.03`.

USDC rails: `eip155:8453`, `eip155:42161`, `eip155:43114`, `eip155:137`.

### Step 3 -- Enforce the verdict

Refuse signing unless `evaluate_free_guard` returns `allow_swap: true`. Also enforce `safe_max_ticket_usd` when present.

## Drop-in helpers

```bash
python3 kaelon_guard.py --token 0x4200000000000000000000000000000000000006 --chain 8453
python3 kaelon_guard.py --mint JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN --chain 900
python3 kaelon_guard.py --mcp-stdio
node kaelon_guard.mjs --mcp
KAELON_BEARER=kael_live_<hex> python3 kaelon_guard.py --token 0x4200000000000000000000000000000000000006 --chain 8453 --paid
```
