---
name: hyperliquid-vault-scout
description: Due-diligence scout for Hyperliquid vaults, wallets, and HIP-3 builder dexes using only public data — profile any leaderboard address for positions, leverage, 30-day trade activity, account role, and vault metadata before you copy-trade or deposit. Zero keys, zero third-party deps, single public endpoint. Use when user asks "is this hyperliquid vault good", "scout this HL wallet/trader", "who runs this hyperliquid builder dex", "check this HL address before copying", or "hyperliquid vault due diligence".
version: 1.0.0
license: MIT
homepage: https://github.com/eplt/trading-skills-suite
metadata:
  openclaw:
    emoji: "🔭"
    requires:
      bins:
        - python3
    files:
      - "scripts/*"
---

# Hyperliquid Vault Scout

Copy-trading and vault deposits are the fastest way to lose money on Hyperliquid to someone's back-room leverage — and until now every "vault skill" on the hub is either a trading bot or a paid platform client. This one is pure **due diligence**: paste any address from the HL leaderboard or explorer and get the institution-style check: what they're holding, how levered, how active, and whether they're even who the page claims they are.

## When to Use

- Before depositing into a Hyperliquid vault or enabling copy trading → `vault <addr>`
- Scouting a trader wallet you saw on social media or the leaderboard → `wallet <addr>`
- Mapping the HIP-3 builder-deployed perp ecosystem (who deployed which dex, asset counts, OI caps) → `dexs`
- Pair with `hyperliquid-market-intel`: intel finds extreme funding; scout checks who's on the wrong side

## Usage

```bash
# Profile any wallet (positions, leverage, 30d activity, role, spot)
python3 {baseDir}/scripts/vault_scout.py wallet 0x88806a71d74ad0a510b350545c9ae490912f0888

# Vault due diligence: adds raw vault metadata + depositor context
python3 {baseDir}/scripts/vault_scout.py vault 0x2192…  -o json

# The full HIP-3 builder dex directory
python3 {baseDir}/scripts/vault_scout.py dexs
```

Exit codes: `0` ok · `1` degraded/unavailable · `2` bad address or usage.

## Example (table)

```
Wallet 0x88806a71…  [master]
  value=$4.218M  positions=6  gross notional=$11.9M  agents=2
    xyz:NVDA      long   $3.10M  lev=5x   uPnL=+184K
    BTC           short  $2.05M  lev=10x  uPnL=-31.2K
    ETH           long   $1.50M  lev=3x   uPnL=+12.4K
  30d activity: 142 trades across 9 coins; last fill 2026-12-29T09:14:02+00:00
  spot: 4 balances (USDC:1.204M, USDT:…)
```

## What Each Section Means

| Field | Source & meaning |
|---|---|
| `perps` | `clearinghouseState`: mark-priced positions, liq distances, effective gross/balance leverage signal |
| `activity` | `userFills` (aggregated): trade count and coins in the last 30 days — overtrading and staleness both visible |
| `identity` | `userRole`: `vault` / `master` / `subAccount` + **count of extra agents** (an active agent list on a "vault" means someone else can trade it — red flag worth knowing) |
| `vault` | `vaultDetails` passthrough when present; explicit note when the address isn't a vault |
| `dexs` | `perpDexs`: HIP-3 deployer addresses, fee recipients, per-asset OI caps — who actually runs each builder market |

## Red Flags This Surfaces

- `n_extra_agents` high on a marketed vault → trading authority is widely delegated
- gross notional ≫ account value → leverage concentrated in one book
- `activity.n_trades` near zero on a promoted leaderboard vault → stale or marketing-only
- short position with `liq_px` close to mark → squeeze risk carried with depositor money

## External Endpoints

| Endpoint | Data Sent | Purpose |
|----------|-----------|---------|
| `api.hyperliquid.xyz/info` (POST) | The public address being scouted (plus the fixed request type) | Per-address public state: positions, fills, role, vault meta, builder dexes |

Addresses you pass are the *target* of public lookups — no keys, no signature, no personal data is ever sent (the API itself is public per-address state, exactly what the HL explorer exposes).

## Security & Privacy

- No API keys, no env vars, no wallet required — read-only public chain-of-account state
- Zero third-party dependencies (Python ≥3.11 stdlib)
- Addresses are strictly validated (`^0x` + 40 hex) before any request — no injection surface
- Nothing stored; output goes to stdout only

## Limitations & Honest Gaps

- **There is no public vault-discovery endpoint** (probed 2026-12-29: `vaultSummaries` returns `[]`). You bring the address from `app.hyperliquid.xyz/leaderboard` or `hyperliquid.xyz/vaults`; this tool does the analysis. A future HL public ranking endpoint would slot in as a `top` command.
- Trade PnL is not computed from fills (fee/margin accounting is nontrivial) — `uPnl` on open positions is reported; realized history is left to the explorer view.
- Sub-account trees are counted but not recursively profiled (v1).
