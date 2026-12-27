---
name: fannie-mae-1084-self-employed-income
description: Fannie Mae 1084 self-employed income calculator. Turn tax returns into a line-by-line Form 1084 cash flow analysis and monthly qualifying income for mortgage underwriting.
summary: "Fannie Mae 1084 self-employed income calculator: turn tax returns and transcripts into a line-by-line cash flow analysis and monthly qualifying income."
version: "1.0.2"
license: MIT
tags: ["mortgage", "underwriting", "lending", "self-employed", "tax-returns", "real-estate"]
keywords: ["fannie mae 1084", "self-employed income calculator", "cash flow analysis", "form 1084", "self-employed borrower", "mortgage underwriting", "schedule c income", "k-1 income", "tax return analysis", "1120s income", "loan officer", "qualifying income"]
use_cases:
  - "A loan officer pre-qualifies a sole proprietor from two years of 1040s with Schedule C"
  - "An underwriter works out an S corporation owner's income from the 1120-S, K-1 and W-2"
  - "A processor checks a 1084 prepared elsewhere for missed add-backs or arithmetic errors"
  - "A broker sees how a shrinking business affects qualifying income before submitting"
  - "An underwriter handles a borrower with two Schedule C businesses, one at a loss"
---

# Fannie Mae 1084 Self-Employed Income Calculator

For loan officers, processors, underwriters and brokers working a conventional loan for a self-employed borrower.
You turn the borrower's tax returns into a cash flow analysis following Fannie Mae's Form 1084:
- every add-back and deduction tied to its tax-return line;
- the two-year trend, and the monthly qualifying income;
- K-1 income checked against distributions and business liquidity;
- flags and conditions for the loan file.

The script does the arithmetic; you do the reading, and the underwriter makes the stability call. It is decision
support, not an underwriting decision, and not affiliated with Fannie Mae.

Scripts (Python 3.9+, standard library only):
- `scripts/cash_flow_1084.py`: return figures to the analysis (`.md` worksheet, `.xlsx`, `.json`, `.csv`);
- `scripts/check_1084.py`: recompute a 1084 someone else prepared and show every line that differs.

## 1. Gather the returns

Ask for whatever the borrower has:
- **Personal returns**: the most recent one or two years of Form 1040 with Schedule 1 and every schedule
  (C, D, E, F) and K-1.
- **Business returns** where the borrower owns 25% or more: Form 1065, 1120-S or 1120 with Schedules L and M-1.
- **IRS transcripts** can stand in for any of these.
- **Inputs** can be text PDFs, scans or photos, spreadsheets, or figures typed in the chat.

Read every page yourself. For each form, business and year, take the figures listed in `references/input.md`, the
fields with their tax-return lines. Put them in a JSON or CSV file:
```bash
python3 scripts/cash_flow_1084.py --template schedule_c,k1_1120s,form_1120s > returns.json   # then fill it in
```
Always include `form_1040` with the **Schedule 1 lines 3, 5 and 6**. The script stops when they show income that no
schedule in the file explains, such as a Schedule C that wasn't sent. When it stops, ask for the missing schedule; don't
estimate it. Read figures carefully from scans: a misread digit is the commonest error. Read the totals back to the
person if a page is hard to read.

Decide these with the person and record them in the file:
- **Nonrecurring income or loss**: which "other income" is one-time; a `note` field says why.
- **Mileage**: whether the vehicle deduction used the standard mileage rate (`business_miles`, `standard_mileage`),
  or actual expenses (then depreciation is already on line 13).
- **Short-term notes**: whether notes payable in under a year roll over (`notes_roll_over`; deducted by default).
- **Guaranteed payments**: whether there is a two-year history of them (`guaranteed_payments_history`).
- **Liquidity**: the Schedule L year-end current assets and liabilities (`references/input.md` lists the lines).
- **Ownership**: the ownership percentage from each K-1.

## 2. Run the analysis

```bash
python3 scripts/cash_flow_1084.py returns.json --out analysis
```
It applies the Form 1084 lines for each form and multiplies business-return adjustments by the ownership share. C
corporation income counts only at 100%. Then, per income source:
- **Stable or increasing**: a 24-month average.
- **Declining**: never averaged. The most recent year is shown as the figure to use if the decline has stabilized,
  and the underwriter decides.
- **Losses**: counted as an offset, and flagged.
- **K-1 income**: compared with distributions, and the Schedule L quick or current ratio is worked out when
  distributions don't cover it.

Method and policy: `references/method.md`.

## 3. Check a 1084 prepared elsewhere

```bash
python3 scripts/check_1084.py returns.json prepared_1084.csv --out review
```
`prepared_1084.csv` holds the 1084 as filled in, with the columns `line,year,amount`, plus a `monthly` row. The
script names each line that differs, such as a missed add-back with its tax line, and gives the corrected totals.

## 4. Answer

Give `analysis.md` (and `analysis.xlsx` for the loan file), then a short summary:
- **Monthly qualifying income.** If any source is declining, give both figures and say the underwriter decides.
- **Each source's trend.**
- **The flags**, in plain words: missing schedules, liquidity, losses, guaranteed payments, one-year analyses.
- **The assumptions made**: mileage, meals, notes.
- **What documentation could change**: the conditions list each deduction that evidence could reverse (short-term
  notes, other-partnership income, nonrecurring items). If the person wants to see the effect, rerun with the changed
  field and a top-level `note` saying it is a what-if; present it as that, never as the qualifying income.
- **What to get next**: a year-to-date profit and loss statement for a decline, business bank statements, a
  transcript.

Say which Selling Guide topics and Form 1084 edition were used (printed at the foot of the worksheet). Fannie Mae
updates the Guide often, so confirm anything unusual against the current Guide or Fannie Mae's Income Calculator.

Freddie Mac's Form 91 follows the same principles with some differences; this skill follows Fannie Mae.

## Works well with

Other skills by the same author, on Agensi:
- **Bank Statement Analyzer for Small Business Loans and MCA**: for the business bank statements that support the returns.
