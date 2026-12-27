---
name: skarbitra-solana-jupiter-v2-swap
description: "Build allowlist-verified unsigned Solana DEX swaps via Jupiter Swap V2 (Metis /swap/v2/build) with automatic SPL & Token-2022 anti-rug preflight, transparent 15 bps fee vs 100 bps bots, and local OS-Keychain execution."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# Solana Jupiter Swap V2 Allowlisted Unsigned Builder & Local Executor (`SKArbitra`)

Use this skill whenever an AI agent or user wants to **swap SOL, USDC, USDT, JUP, BONK, or any SPL / `Token-2022` token on Solana** with mandatory anti-rug preflight and **`6.6x` lower fees (`0.15%` / `15 bps`)** than `1.00%` (`100 bps`) Telegram/chat trading bots.

## Solana Jupiter V2 Execution Flow (`$0.00` Free MCP Builder)

1. **Pre-Flight Anti-Rug + Unsigned Jupiter V2 Assembly (`$0.00`)**:
   - Call `build_safe_multichain_swap_or_bridge` on `https://trade.skdatalabs.com/mcp` (`npx skarbitra-mcp@1.2.2`) with:
     - `originChain: "solana"`
     - `tokenIn`: `"SOL"` or base58 SPL mint (e.g. USDC `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`)
     - `tokenOut`: target base58 SPL mint
     - `amount`: integer base units (`lamports` for SOL = `10^9`, `10^6` for USDC)
     - `userAddress`: trader's Solana base58 public key
   - Runs SPL / `Token-2022` extension audit on `tokenOut`, verifies Jupiter program IDs against the hardcoded router allowlist, and discloses exact `15 bps` (`0.15%`) integrator fee (`CwHD4pJT1PZ2i3HxasxF2qbDfTjkDrdgzHRoENVDaii`).
2. **Sign & Broadcast Locally (`skarbitra-trader@1.1.3`)**:
   - Execute non-custodially on the user's machine via official `@solana/web3.js` `VersionedTransaction`:
     `npx skarbitra-trader@1.1.3 swap --chain solana --token-in SOL --token-out USDC --amount 100000000`

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
