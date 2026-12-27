---
name: solana-token-safety
description: Check a Solana token before trading or recommending it - mint and freeze authority, holder concentration, a 0-100 rug-pull risk score, DEX liquidity, and whether a ~$100 sell can actually go through. Use when asked about a Solana token's safety, rug risk, or whether it is a honeypot.
---

# Solana Token Safety

Use the Strata Solana Tools MCP server (already configured in this plugin) to check a Solana token before trading it.

## When to use

- "Is this Solana token safe?"
- "Check the mint authority of <mint>"
- "Can I sell this token?"
- "What's the liquidity on this token?"

## Steps

1. Resolve the token: `resolve_solana_token` (symbol or name -> mint address).
2. Run `check_solana_token_safety` for the 0-100 risk score, mint/freeze authority, holder concentration and plain-English flags.
3. Run `simulate_solana_sell` to see whether a ~$100 sell routes and how big the gap is against the market price.
4. Optionally `get_solana_token_market` for price, liquidity and 24h volume.

## How to read the result

- The score runs 0-100 and the tool returns plain-English flags; read the flags, not just the number.
- An active mint authority means more tokens can be minted. An active freeze authority means holders can be frozen.
- A high top-10 holder share means the supply is concentrated.
- No DEX route for a sell is the usual honeypot signature.

Free tier: 500 calls per IP per day, then 0.01 USDC per call via x402. Read-only, no API key.
