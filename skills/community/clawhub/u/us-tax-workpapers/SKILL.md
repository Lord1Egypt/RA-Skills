---
name: us-tax-workpapers
description: US federal small-business tax workpapers and deterministic 2025/2026 OBBBA tax planning via LocalCPA MCP/CLI — Schedule C, 1120-S, 1065, and Schedule E lead sheets with M-1 book-to-tax bridges, 1099-NEC & W-9 prep ($600 TY25 / $2,000 TY26), 1040-ES safe harbor, QBI § 199A, S-Corp comp/basis, MACRS, marginal cliffs, and Form 2210 penalty planning.
---

# US Tax Workpapers & Federal Planning Skill (TY 2025 / 2026)

> **Note:** `LocalCPA` (`localcpa`) is open-source Python software (Apache-2.0, zero third-party core dependencies) — **not** a CPA firm or tax preparer.

Use this skill to produce federal small-business tax workpapers from reconciled books (Schedule C, Form 1120-S, Form 1065, Schedule E lead sheets + M-1 bridges, `1099-NEC` & W-9 chase lists, `1040-ES` estimates) and run deterministic 2025/2026 federal tax calculators.

## Non-Negotiable Guardrails & Scope Boundaries

1. **`IRC § 7216` Privacy Boundary:**
   - **Self-employed / owner preparing own workpapers:** LocalCPA runs locally on `127.0.0.1` with `0600` SQLite vaults. Use a local LLM (Ollama / `llama.cpp`) to avoid sending tax figures or PII to cloud models.
   - **Paid tax preparer / CPA firm handling client TRI:** Under `Treas. Reg. § 301.7216-1(b)(5)`, sending identifiable client Tax Return Information (EINs, W-9s, K-1s, trial balances, tax profiles) to any cloud LLM requires standalone written taxpayer consent (`Rev. Proc. 2013-14`). Use local `127.0.0.1` models for zero-consent compliance.
2. **Zero Mental Math:** Never calculate brackets, SE tax, QBI phaseouts, MACRS tables, or M-1 bridges in prose. Always call LocalCPA deterministic `Decimal` / integer-cent tools.
3. **Strict `NEEDS_FACTS` Refusals:** When any tool returns `status == "NEEDS_FACTS"` (e.g., `is_sstb` omitted above the `§ 199A` threshold, `mortgage_interest > 0` without `mortgage_acquisition_debt`, `seniors_65_plus > 0` without `agi`, or missing `reasonable_comp_floor`), **stop and ask the human CPA/owner** — never assume a default.
4. **Draft-Only Default:** `smb_set_policy` (updating `tax_profile` or recording `est_tax_payment`) and ledger writes are blocked unless MCP is launched with `--allow-direct-post`, and always require explicit human approval.
5. **Explicit Scope Boundaries:** Complementary to tax-filing software (Drake, Lacerte, ProConnect, UltraTax, `@invaro/opentax`, `filedcom/opentax`). Does **not** prepare state tax returns or perform IRS MeF e-filing. Always note IRS Tax Table `$50` midpoint differences `<$100k` TI, whole-dollar Schedule SE rounding (`irs_form_rounding=true`), and opt-in TY2026 `IRC § 68` (`apply_irc_68=true`).

---

## Part 1 — Workpaper Generation from Reconciled Books (`--profile smb-agent` or `full`)

- **Entity Tax-Line Lead Sheets & M-1 Book-to-Tax Bridge** (`schedule-c-cash`, `s-corp-1120s`, `partnership-1065`, `schedule-e-rental`):
  - MCP: `smb_reports(slug=..., report_type="lead_sheet", tax_year=2026)`
  - CLI: `localcpa smb lead-sheet --slug <slug> --tax-year 2026` (and `localcpa smb k1-tieout --slug <slug>` for prior-year K-1/Schedule L opening equity tie-out)
- **Form `1099-NEC` (and `1099-MISC` Rents/Medical) Prep & W-9 Chase List:**
  - Enforces statutory thresholds (`$600` TY2025 / `$2,000` TY2026 OBBBA), excludes credit-card & TPSO `IRC § 6050W` 1099-K rails, and applies corporate exemptions with legal/medical overrides.
  - MCP: `smb_reports(slug=..., report_type="1099_nec", tax_year=2026)` and `smb_upsert_vendor(slug=..., name=..., tax_classification=..., w9_status=..., tin_last4=..., is_legal_or_medical=...)` (never store full SSN/EIN).
  - CLI: `localcpa smb 1099-nec --slug <slug> --tax-year 2026`
- **Form `1040-ES` Safe-Harbor Planning (standalone worksheet — not bundled inside the `.zip` binder):**
  - MCP: `smb_reports(slug=..., report_type="1040_es", tax_year=2026, annualization_factor="1")`
  - CLI: `localcpa smb 1040-es --slug <slug> --tax-year 2026` and `localcpa smb tax-profile --slug <slug> --tax-year 2026`.
- **Year-End CPA Workpaper Packet Export:**
  - MCP: `smb_export_packet(slug=..., tax_year=2026, format="zip", require_ready=true)`.

---

## Part 2 — Deterministic 2025/2026 Federal Tax Calculators (`--profile core` or `full`)

| MCP Tool / `localcpa calc run <op>` | Scope & Guardrails |
|---|---|
| `calc_tax1040` | 2025/2026 ordinary brackets, std vs. itemized, SALT, `$750k` mortgage cap (`NEEDS_FACTS`), OBBBA senior `65+` bonus, 2026 charity rules, optional `apply_irc_68` & `irs_form_rounding` |
| `calc_schedule_se` | Schedule SE (12.4% OASDI + 2.9% Medicare + 50% deduction, `$400` floor) & Form 8959 0.9% Additional Medicare Tax |
| `calc_cap_gains` | Qualified Dividends & LTCG `0%/15%/20%` stacking + Form 8960 `3.8%` NIIT |
| `calc_qbi_199a` | `IRC § 199A` QBI deduction (2025 & 2026 OBBBA thresholds, W-2/UBIA, SSTB phaseout; `NEEDS_FACTS` if `is_sstb` omitted above threshold) |
| `calc_macrs` | IRS Pub. 946 (`IRC § 168`) MACRS Table A-1..A-5 Half-Year (`HY`) & Mid-Quarter (`MQ`) depreciation |
| `calc_scorp_comp` | 4-way S-Corp salary vs. Sole Prop optimizer (FICA, `§ 199A` 2/7 rule, `>2%` health Box 5 trap, Solo 401(k); `NEEDS_FACTS` on floor & SSTB) |
| `calc_scorp_basis` | Form 7203 S-Corp stock & debt basis (`IRC §§ 1366–1368`), debt restoration, pro-rata loss suspension, `§ 1.1367-1(g)` election |
| `calc_marginal_cliffs` | Year-end EMTR & cliff scanner (OBBBA SALT torpedo, QBI, senior phaseout, `§ 68`, NIIT, 2026 charity floor, Backdoor Roth, ACA 400% FPL) |
| `calc_estimated_penalty` | `IRC § 6654` / Form 2210 underpayment penalty & Dec 31 W-2/IRA withholding-cure planner (`§ 6654(g)(1)`) |

Example CLI calculator invocation (always returns exact `Decimal` JSON or `NEEDS_FACTS`):
```bash
localcpa calc run calc_qbi_199a --json '{"qbi": 150000, "taxable_income_before_qbi": 220000, "is_sstb": false, "year": 2026, "status": "single"}'
```

---

## Install & Run LocalCPA

```bash
# Install LocalCPA agent skills via skills.sh:
npx skills add mfzeidan/localcpa

# Or install the Claude Code plugin (70-tool stdio MCP server + skills):
/plugin install localcpa --marketplace mfzeidan/localcpa

# Run stdio MCP server directly:
uvx localcpa mcp --profile full   # Workpapers + 2025/2026 tax calculators (70 tools)
uvx localcpa mcp --profile core   # Deterministic calculators only (45 tools)
```
