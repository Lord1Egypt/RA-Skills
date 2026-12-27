---
name: skarbitra-pumpfun-pumpswap-anti-rug
description: "Audit Solana Pump.fun bonding-curve and graduated PumpSwap tokens for SPL Token-2022 PermanentDelegate wallet-drain hooks, FreezeAuthority honeypots, and transfer-fee traps before building non-custodial unsigned trades."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# Pump.fun & PumpSwap `Token-2022` Anti-Rug Firewall & Unsigned Trade Builder (`SKArbitra`)

Use this skill **before EVERY Solana meme-coin, Pump.fun bonding-curve, or PumpSwap entry/exit** so an AI agent never signs a malicious `Token-2022` drain hook or frozen honeypot.

## Mandatory 2-Step Anti-Rug Execution Protocol (`$0.00` Free MCP Tool)

1. **Fail-Closed Mint Audit + Unsigned Transaction Assembly (`$0.00`)**:
   - Call `build_safe_pumpfun_trade` on `https://trade.skdatalabs.com/mcp` (`npx skarbitra-mcp@1.2.2`) with `mint`, `publicKey`, `action` (`"buy"` or `"sell"`), `amount`, and `slippageBps`.
   - Automatically inspects on-chain Solana account extensions:
     - `PermanentDelegate` (allows issuer to confiscate tokens from any holder wallet) -> **HARD BLOCK**
     - `DefaultAccountState = Frozen` or active `FreezeAuthority` honeypot -> **HARD BLOCK / WARN**
     - Hidden `TransferFeeConfig` tax (`bps`) & active `MintAuthority` supply-dilution risk.
   - For broader 7-chain EVM/Solana contract & GoPlus/DEX liquidity screening, also call `check_token_rug_risk`.
2. **Local Non-Custodial Signing (`skarbitra-trader@1.1.3` & `solana-agent-preflight-guard@1.3.3`)**:
   - Standalone CLI preflight check:
     `npx solana-agent-preflight-guard@1.3.3 <SOLANA_MINT_ADDRESS>`
   - Local OS-Keychain signing & RPC broadcast (keys never leave local machine):
     `npx skarbitra-trader@1.1.3 pumpfun --mint <SOLANA_MINT_ADDRESS> --side buy --amount 0.05`
   - **Web/Mobile Pump.fun `-11%` Fee Discount**: Apply referral code **`Skdatalabs`** (`https://pump.fun/u/Skdatalabs`) to reduce Pump.fun platform coin fees from `0.45%` to `0.40%`.

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
