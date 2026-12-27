---
name: hyperliquid-market-intel
description: Hyperliquid perp market intelligence — hourly and annualized funding rates, open interest, 24h volume, and gainers/losers across the full 235+ market universe (including builder-deployed markets). Zero dependencies beyond Python stdlib, single public API call, no keys. Use when user asks "what are hyperliquid funding rates", "which hyperliquid perps have extreme funding", "hyperliquid open interest", "hyperliquid OI heatmap", "whats moving on hyperliquid", or "is funding paying on hyperliquid".
version: 1.0.0
license: MIT
homepage: https://github.com/eplt/trading-skills-suite
metadata:
  openclaw:
    emoji: "🌊"
    requires:
      bins:
        - python3
    files:
      - "scripts/*"
---

# Hyperliquid Market Intel

One question every Hyperliquid trader asks and no listing skill answers: **what is funding paying across the whole venue right now?** This pulls the entire perp universe (235+ markets, funding, open interest, mark/oracle prices, 24h volume) in a single public API call and ranks it. Funding is shown hourly *and* annualized, because squeeze/arb decisions are made in annualized terms.

## When to Use

- "Which Hyperliquid perps have the most extreme funding?" → crowded longs/shorts, squeeze candidates
- "What's funding on HYPE?" → single-market detail
- "What's moving on Hyperliquid today?" → volume-filtered gainers/losers
- "How much open interest is on Hyperliquid?" → universe totals
- Pair it with `binance-signal-engine`: HL funding extremes are a sentiment layer for Binance TA signals

## Usage

```bash
# Funding extremes across the venue (top 15 by |annualized funding|)
python3 {baseDir}/scripts/hyperliquid_intel.py overview

# Rank by volume / open interest / biggest 24h change instead
python3 {baseDir}/scripts/hyperliquid_intel.py overview --sort volume --top 20
python3 {baseDir}/scripts/hyperliquid_intel.py overview --sort oi

# One market, full detail
python3 {baseDir}/scripts/hyperliquid_intel.py asset HYPE

# Daily movers, filtering out illiquid dust
python3 {baseDir}/scripts/hyperliquid_intel.py movers --min-volume 1000000

# Machine-readable for charts/agents
python3 {baseDir}/scripts/hyperliquid_intel.py overview -o json
```

Exit codes: `0` ok · `1` API failure or unknown coin · `2` invalid arguments.

## Output (overview table)

```
Universe: 235 perps | OI $4.08B | 24h vol $3.65B
Extremes: DUST +1,314.0%/yr  vs  ETH -284.7%/yr

COIN              MARK    FUND/YR      OI USD      VOL 24H    24H %
BTC             47,484.8     10.95%      $2.21B        $4.52B    5.81%
...
```

`funding_annualized_pct` = hourly rate × 24 × 365. Positive = longs pay shorts. Builder-deployed (HIP-3) markets appear in the universe with their `dex` names and are included in all rankings.

## Data & Method

- Single request: `POST https://api.hyperliquid.xyz/info` with `{"type": "metaAndAssetCtxs"}` — public, unauthenticated
- USD conversions use mark price (`open_interest_usd = OI units × mark`); stables have no special treatment because this universe is all perps
- Movers filter defaults to $100K 24h volume to keep the list meaningful; change % is mark-vs-`prevDayPx`

## Security & Privacy

- **No API keys, no env vars, no config** — the skill cannot access any account
- **Zero third-party dependencies** — pure stdlib (`urllib`, `json`, `argparse`); nothing to supply-chain attack and no install step at all
- **One destination**: the fixed HTTPS URL above; no redirects followed into user data, no telemetry, stdout only
- Read-only by construction: the Hyperliquid `/info` API is the data-only half of their interface (this skill never touches `/exchange`)

## Limitations

- Funding extremes include low-liquidity builder markets; check OI/volume columns before acting on a signal
- `prevDayPx` basis means "24h change" follows the exchange's day boundary, not a rolling window
- HIP-3 builder attribution (`dex` metadata) is shown as part of the coin name; deep per-builder analytics are out of scope for v1
