# How the analysis works, and the policy behind it

Fannie Mae requires a written cash flow analysis of a self-employed borrower's income in the loan file: its Cash
Flow Analysis (Form 1084), or any method that applies the same principles (Selling Guide B3-3.5-01). This skill
follows the structure of Form 1084 (June 2019 edition). It is not affiliated with Fannie Mae, and the underwriter
makes the decisions.

## Who is self-employed, and which returns

- A borrower with **25% or more** ownership of a business is self-employed: personal returns, and business returns
  unless they qualify for the waiver (personal funds for down payment, closing costs and reserves; 5 years in the same
  business; increasing self-employment income).
- **Two years** of returns is the default. **One year** is possible only when the business has existed for 5 years
  and the borrower has owned 25% or more of it for 5 years. Each business is judged separately.
- IRS-issued **transcripts** can stand in for the returns when they carry the same figures.
- The "most recent year" is the last return due to have been filed with the IRS; after mid-October, last year's
  return is required, and an extension doesn't replace it.

## The 1084 lines, by form

**Schedule C** (line 3 of the 1084): net profit or loss (Schedule C line 31). Then:
- subtract nonrecurring other income (line 6), or add back a nonrecurring other loss;
- add depletion (line 12) and depreciation (line 13);
- when the standard mileage rate was used, add the depreciation part of it: business miles (line 44a) times that
  year's rate (2024: 30 cents, 2025: 33 cents, 2026: 35 cents a mile);
- subtract the non-deductible part of meals and entertainment (line 24b shows the deductible part; with the 50%
  limit the excluded part is the same amount);
- add business use of home (line 30) and amortization or casualty losses (other expenses).

**Schedule D, E royalties, F**: recurring capital gains from the business only; royalties less their expenses, plus
depletion; farm profit with the same kind of add-backs, plus the non-taxable part of recurring co-op and CCC payments.

**Partnerships (Form 1065) and S corporations (Form 1120-S)**: the K-1 figures (ordinary income, net rental income,
and for partners guaranteed payments with a two-year history) plus the borrower's **ownership share** of the
business-return adjustments:
- subtract nonrecurring other income, and ordinary income from other partnerships unless separately documented;
- add depreciation (including Form 8825), depletion, amortization and casualty losses;
- subtract mortgages and notes payable in less than a year (Schedule L), unless they roll over regularly or are
  covered by liquid assets (document which);
- subtract non-deductible travel and entertainment (Schedule M-1).

**C corporations (Form 1120)**: only when the borrower owns 100%. Taxable income, less total tax, nonrecurring items
and the M-1 travel and entertainment; plus depreciation, depletion, amortization, net operating loss and special
deductions; less notes payable in under a year; less dividends paid to the borrower (they're already on Schedule B).

**W-2 wages from the borrower's own business** (line 1): counted once, on line 1. Officer pay is already deducted in the
business figures, so nothing is counted twice.

## K-1 income: distributions and liquidity (B3-3.6-07)

K-1 ordinary and rental income can be used when the K-1s show a documented, stable history of **cash distributions**
consistent with the income. Otherwise the lender must confirm the business has enough **liquidity** to support the
withdrawal: the quick ratio ((current assets less inventory) / current liabilities) for businesses that rely on
inventory, the current ratio otherwise. A result of 1.0 or more is generally enough. The script compares
distributions with K-1 income each year and works out the ratio from Schedule L when you give it.

## The trend (B3-3.1-01)

- **Stable or increasing**: average the two years (24 months).
- **Declining, but stabilized**: use the current, lower amount (the most recent year over 12 months).
- **Declining**: the income may not be stable; more analysis is needed, and it may never be averaged.

The script never picks for a declining source. It shows the most recent year (to use if the decline has stabilized),
marks the 24-month average as not allowed, and leaves the call to the underwriter. A business with a loss is counted
as a loss (the lower of the 24-month average and the most recent year), offsetting other income, and flagged.

## What the underwriter still decides

Whether income is likely to continue; whether a decline has stabilized (a year-to-date profit and loss statement,
business bank statements); whether nonrecurring items really are one-time; whether guaranteed payments have a two-year
history; the business's overall financial position. The flags and the conditions list point to each one.
