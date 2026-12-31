---
name: crypto-tokenomics-vesting-unlock-rug-pull-risk-auditor
description: Zero-dependency offline crypto tokenomics, FDV dilution, vesting-unlock supply shock, and rug-pull structural risk auditor using exact Decimal math. Audits token parameters against 6 deterministic risk rules (TOK-001 to TOK-006) detecting unrenounced mint/blacklist authorities, high sell tax, unlocked liquidity, insider/whale concentration, extreme FDV-to-MCap overhang, and 30-day cliff unlocks with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Crypto Tokenomics, Vesting-Unlock & Rug-Pull Risk Auditor

A production-grade, 100% offline, zero-dependency quantitative tokenomics and structural risk auditor for crypto analysts, DeFi researchers, and Web3 founders. Evaluates token supply schedules, FDV-to-MCap dilution ratios, upcoming 30-day cliff unlocks, liquidity lock posture, and admin contract flags (`TOK-001` to `TOK-006`) using exact `decimal.Decimal` arithmetic—with zero RPC keys, wallet connections, or external API calls.

## When to Use This Skill

- Before researching or reviewing a new DeFi, L2, or memecoin token launch to quantify FDV overhang and upcoming vesting-unlock sell pressure.
- When designing fair, sustainable tokenomics schedules for a Web3 project to avoid red-flag insider concentration or liquidity traps.
- To produce deterministic, reproducible 0–100 Tokenomics Risk Reports in Markdown and JSON.

## Tokenomics & Structural Risk Matrix (TOK-001 to TOK-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `TOK-001` | Dangerous Contract Admin / Honeypot Flags | Critical | Active `mint_authority_enabled`, `freeze_or_blacklist_enabled`, or `sell_tax_pct > 10%`. |
| `TOK-002` | Unlocked or Short Liquidity Pool (`LP`) | Critical | `liquidity_locked_pct < 80%` or `liquidity_lock_months < 6` (rug-pull drain risk). |
| `TOK-003` | High Insider or Whale Concentration | High | `team_and_vc_pct > 35%` or `top_10_holders_pct > 45%` (non-exchange/non-burn wallets). |
| `TOK-004` | Extreme Low-Float / High-FDV Overhang | High | `FDV / Market Cap > 5.0x` (less than 20% circulating supply, heavy long-term dilution). |
| `TOK-005` | Imminent 30-Day Vesting Cliff Shock | High | Next 30-day token unlock represents `>= 10%` of current circulating supply. |
| `TOK-006` | Missing Audit or Treasury Multisig | Medium | `smart_contract_audited: false` or `treasury_multisig: false`. |

## CLI Usage

### 1. Scaffold a Healthy Demo Tokenomics Profile
```bash
python3 app.py init-demo --out ./token_audit/token.json
```

### 2. Audit Tokenomics & Vesting-Unlock Risk (0-100 Score)
```bash
python3 app.py audit \
  --input ./token_audit/token.json \
  --out ./token_audit/report.json \
  --md ./token_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Zero Wallet/RPC Access:** Never connects to Web3 wallets, never asks for seed phrases or private keys, and makes zero network requests. Analytical/educational tool only—not financial advice.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
