---
name: local-cpa
description: Local, zero-dependency bookkeeping, bank CSV/PDF reconciliation ($0.00 tie-out), CPA write-up, tax lead sheets (Schedule C, 1120-S, 1065, Schedule E), 1099-NEC, Excel (.xlsx) workbook audit, and GAAP/GASB/Single Audit MCP server & CLI (IRC § 7216-safe).
---

# LocalCPA Agent Skill (Claude Code / Codex / MCP)

Use this skill whenever the user asks to reconcile bank/card statements, review client transactions, generate Schedule C / 1120-S / 1065 / Schedule E lead sheets, compute 1099-NEC or 1040-ES worksheets, build a year-end CPA workpaper binder, or run deterministic GAAP/GASB/Single Audit calculations.

## Non-Negotiable Guardrails

1. **`IRC § 7216` Cloud-Disclosure Warning:**
   - Under `Treas. Reg. § 301.7216-1(b)(5)`, sending identifiable client Tax Return Information (bank statements, EINs, SSNs, W-9s, trial balances) to a **third-party cloud LLM** requires standalone written taxpayer consent (`Rev. Proc. 2013-14`).
   - If you are running on a cloud model, **warn the user before ingesting real client PII**, or direct them to run `localcpa web` locally with loopback Ollama (`127.0.0.1`).
2. **Never Do Tax or Ledger Math in Your Head:**
   - Always delegate tie-outs, totals, tax brackets, M-1 bridges, and GAAP/GASB/Single Audit calculations to `localcpa` CLI or MCP tools (exact `Decimal` / integer cents).
3. **Read-Only + Staged Drafts by Default (Human Sign-Off Required for GL Writes):**
   - You may freely inspect workspaces, import statements to verify `$0.00` tie-outs, inspect `review-queue`, run reports, and stage draft categorizations.
   - **NEVER** run `post-ready`, `reconcile --finalize`, or `lock-period --type hard_lock` without showing the exact summary to the human CPA and receiving explicit approval first.
4. **Respect Missing-Input Refusals (`NEEDS_FACTS`):**
   - If a tool reports missing statutory facts (e.g., `is_sstb` above the § 199A threshold, W-9 status, mortgage debt cap), stop and ask the CPA instead of guessing.

---

## Standard 4-Step CPA Write-Up Workflow

### 1. Inspect or Create Isolated Client Workspace
Each client lives in its own `0600`-permissioned SQLite vault (`~/.local-cpa/books/<slug>/books.sqlite`).

```bash
localcpa smb list-workspaces
localcpa smb seed-demo                  # Optional: loads Apex Plumbing & Drain LLC sample client
localcpa smb workspace --slug <slug>    # KPIs, bank accounts, and SHA-256 chain status
```

### 2. Import Bank / Card Statements & Verify Exact `$0.00` Tie-Out
```bash
# CSV (auto-detects Top-8 US banks + generic)
localcpa smb import-csv --slug <slug> --account-id <id> statement.csv --opening 104164.50 --closing 108459.00

# Digital PDF (includes account last-4 & entity-name mismatch guardrail)
localcpa smb import-pdf --slug <slug> --account-id <id> statement.pdf
```
Always check `reconciled_tie_out == true` (`variance_cents == 0`) and `continuity_status == "continuous"` (or `"first_statement"`). Never plug a variance.

### 3. Surface CPA Decision Cards (Never Auto-Post)
```bash
localcpa smb review-queue --slug <slug> --status needs_review --compact
```
Present flagged items in **plain English** grouped by payee:
- **Over `$2,500` de minimis (`Treas. Reg. § 1.263(a)-1(f)`):** Ask CPA whether to capitalize or expense.
- **Card processor payouts (`1099-K` gross-up):** Ask CPA whether to split merchant fees.
- **Transfers & commingled personal draws:** Confirm non-deductible treatment (`0%` tax impact).
- Only after explicit CPA confirmation, post ready transactions:
  ```bash
  localcpa smb post-ready --slug <slug>
  ```

### 4. Generate Financial Reports, 1099-NEC & Immutable `.zip` Binder
```bash
localcpa smb report --slug <slug> --type lead-sheet --tax-year 2026
localcpa smb report --slug <slug> --type pnl --start-date 2026-01-01 --end-date 2026-12-31
localcpa smb report --slug <slug> --type balance-sheet --as-of 2026-12-31
localcpa smb report --slug <slug> --type trial-balance --as-of 2026-12-31
localcpa smb 1099-nec --slug <slug> --tax-year 2026
localcpa smb packet --slug <slug> --tax-year 2026
```

## Install This Skill & MCP Server (Claude Code / Cursor / Codex / OpenClaw)
```bash
# Install both LocalCPA agent skills via skills.sh:
npx skills add mfzeidan/localcpa

# Or install the Claude Code plugin (70-tool stdio MCP server + both skills in one step):
/plugin install localcpa --marketplace mfzeidan/localcpa

# Or run the 70-tool stdio MCP server directly (zero clone, zero pip dependencies):
uvx localcpa mcp --profile full
```
