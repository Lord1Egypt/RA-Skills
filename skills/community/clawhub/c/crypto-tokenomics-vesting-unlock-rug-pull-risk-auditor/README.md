# Crypto Tokenomics, Vesting-Unlock & Rug-Pull Risk Auditor

A zero-dependency, 100% offline Web3 tokenomics and dilution risk auditor powered by exact `decimal.Decimal` math. Evaluate contract admin flags, liquidity locks, insider/whale concentration, FDV-to-MCap overhang, imminent 30-day cliff unlocks, and audit/multisig posture (`TOK-001` to `TOK-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a healthy demo tokenomics profile
python3 app.py init-demo --out ./token_audit/token.json

# 3. Audit tokenomics & export Markdown/JSON report
python3 app.py audit --input ./token_audit/token.json --md ./token_audit/report.md
```
