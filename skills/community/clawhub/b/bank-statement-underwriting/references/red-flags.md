# Red flags and metrics

`report.py` raises these flags. Thresholds are common rules of thumb in small-business lending; a lender's own
credit policy takes precedence, so say which thresholds you used if they differ.

| Flag | Severity | Rule | Why it matters |
|---|---|---|---|
| Running balance doesn't add up | High | A row's balance ≠ previous balance + amount | Missing rows or pages, edited statements, or a misread export. Get original statements before relying on anything |
| 3+ returned or unpaid items in a month | High | NSF / unpaid item fees and returned deposits | Cash shortfalls; a lender's debits may bounce too |
| Returned or unpaid items | Medium | Any in the period | |
| Days with a negative combined balance | Medium (5+ days), High (15+) | End-of-day balances summed across accounts with a balance column | |
| Stacking | High | Two or more daily or weekly advances overlapping in time | Each new advance adds a fixed daily pull on revenue |
| New funding while an advance is being repaid | High | Loan proceeds dated inside an active daily or weekly position | Often a sign of borrowing to cover earlier advances |
| Latest month 30%+ below the earlier average | High | Last full month vs the mean of earlier full months | |
| Revenue down 20%+ | Medium | Mean of last 3 full months vs first 3 (needs 6) | |
| Current debt service a large share of revenue | Medium (>15%), High (>25%) | Run-rate of live positions / average monthly revenue | Live = last payment within 5 days (daily), 10 (weekly), 17 (biweekly), 35 (monthly) of the statement end |
| Revenue concentrated in one payer | Medium (>40%), High (>60%) | Largest named customer's share of revenue | |
| High share of cash deposits | Medium | >30% of revenue | Hard to verify; check against the business type |
| Gambling transactions | Medium | Any | |
| Owner draws above 30% of revenue | Medium | | |
| Possible duplicate rows | Low | Same account, date, amount and description, ≥ 100 | Export errors or double counting |
| Fewer than three full months | Medium | | Too little history to judge |

## Metrics

- **Revenue**: revenue categories minus returned deposits, by calendar month; only full months are averaged.
- **Revenue days**: days with at least one revenue credit.
- **Debt service**: debits categorised as `debt_repayment`. The **run-rate** converts live positions to a month
  (daily × 21.67 business days, weekly × 4.33, biweekly × 2.17) plus one-off debt payments in the last full month.
- **Holdback**: run-rate debt service / average monthly revenue. **With proposed**: adds `--proposed-payment`.
- **Cash flow before debt**: average monthly revenue − average operating outflows (payroll, rent, tax, operating,
  card payments, gambling). Owner draws, transfers and debt are excluded.
- **Coverage**: cash flow before debt / run-rate debt service (with or without the proposed payment). Below 1.0x
  means the business doesn't generate enough from operations to cover its repayments.
- **Average daily balance**: end-of-day balances, carried forward over calendar days, summed across accounts.
