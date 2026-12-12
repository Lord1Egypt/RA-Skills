# qbo-statement-verify

Zero-dependency Python CLI to audit bank & credit-card `.qbo`, `.ofx`, `.qfx`, and `.csv` exports **before** importing them into QuickBooks Online, QuickBooks Desktop, Xero, Wave, or Sage.

Built and open-sourced (MIT) by [StatementUnpack](https://statementunpack.com/) (`statementunpack.com` / `pro.statementunpack.com`).

## Why this exists

Generic OCR converters, Excel Power Query, and AI chatbots frequently drop wrapped description lines, flip credit card signs, leave literal `0` values inside blank Debit/Credit CSV columns (causing QuickBooks `"file upload failed (probably our fault)"`), or omit deterministic `FITID` keys (causing duplicate bank-feed rows).

`verify_qbo.py` runs three deterministic checks locally on your machine with **zero network calls**:
1. **Exact integer-cent balance tie-out**: `Opening Balance ± Net Transactions = Closing Balance ($0.00 discrepancy)`
2. **Duplicate `FITID` & `INTU.BID` audit** on `.qbo` / `.ofx` / `.qfx` files
3. **QuickBooks Online CSV hygiene audit** (`$` symbols, literal `0` in blank Debit/Credit columns, column presence)

## Install as an AI Agent Skill (Claude Code / Cursor / OpenClaw / Antigravity)

This repository ships a standard [`SKILL.md`](SKILL.md) so coding & bookkeeping agents can run local `$0.00` tie-out and `FITID` duplicate checks automatically with zero external uploads:

```bash
# Install via skills.sh CLI (Claude Code, Cursor, Codex, Antigravity, etc.)
npx skills add Cicadaca/qbo-statement-verify
```

Or clone directly into your agent's skills directory (`~/.claude/skills/` or `.agents/skills/`).

## Quick Start

```bash
# 1. Verify the included 5-transaction synthetic Chase checking .qbo fixture
python3 verify_qbo.py sample-chase-synthetic.qbo --opening 10000.00

# 2. Verify your own .qbo or .ofx statement file
python3 verify_qbo.py /path/to/statement.qbo --opening 4520.15

# 3. Verify a 3-column or 4-column CSV against printed opening & closing balances
python3 verify_qbo.py /path/to/statement.csv --opening 1000.00 --closing 842.30
```

Exit code is `0` when all checks pass and `1` when a balance discrepancy or duplicate `FITID` is detected.

### Live QuickBooks Online Fixture Verification

The included synthetic fixture (`sample-chase-synthetic.qbo`) was imported directly into a live QuickBooks Online ledger:
- **5 of 5** transactions imported with exact money-in / money-out directions
- Re-uploading the identical `.qbo` file into the same account added **0 duplicate rows**

---

## 2026 One-Time Bank Statement PDF to QBO / Excel / Xero Comparison

Need to convert raw bank or multi-card credit card PDFs (including **scanned / image-only PDFs**) before running this validator? Here is a factual December 2026 comparison of documented public options:

| Tool | Pricing Model (Dec 2026) | Credit Expiry | Scanned / Image PDFs | Outputs | Balance Math Audit | Privacy / Storage |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[StatementUnpack Pro](https://pro.statementunpack.com/pdf-to-qbo/)** | **$0 first PDF (≤2p)** · $4.99 single · **$29 (12 PDFs)** · **$99 (50 PDFs)** · $39/mo optional | **Valid 12 months** (no monthly reset) | **Yes** (multimodal vision AI) | `.qbo`, `.ofx` (Xero), multi-sheet `.xlsx`, 3-col `.csv` | Deterministic integer-cent `$0.00` tie-out | Transient `store: false`, zero disk/DB storage, never trains AI |
| **Utilly** (`getutilly.com`) | $9 one-time (5 PDFs) | Does not expire | **No** (text-based PDFs only) | `.qbo`, `.csv`, `.xlsx` | Opening/closing balance check | Transient cloud |
| **BankStatementLocal** | From $9.90 (15 PDFs) | Pack-based | **No** (native text PDFs only) | `.qbo`, `.csv`, `.xlsx` | Varies by layout | Browser-local |
| **DocuClipper** | $39–$159/month | Monthly reset | Yes (OCR) | `.qbo`, `.csv`, `.xlsx` | Built-in check | Cloud account storage |
| **MoneyThumb Online** | $24.95–$99.95/month | Monthly tiers | Desktop OCR add-on | `.qbo`, `.ofx`, `.csv` | Manual review | Cloud / desktop install |

- **Already have a CSV, QFX, or QIF?** Clean, flip credit-card signs, split multi-card CSVs, and convert locally in your browser with zero uploads (`CSP: default-src 'none'`) at [statementunpack.com](https://statementunpack.com/).
- **Have native or scanned PDFs?** Test your 1st real PDF (≤2 pages) free at [pro.statementunpack.com/pdf-to-qbo/](https://pro.statementunpack.com/pdf-to-qbo/).

## Running Unit Tests

```bash
python3 test_verify_qbo.py
```

## License

MIT — see [LICENSE](LICENSE).
