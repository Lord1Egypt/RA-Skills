# Underwriting memo template

```
Applicant: <business name> | Statements: <accounts, period> | Prepared: <date> | Request: <amount, product, proposed payment>
Summary: <2-3 sentences: revenue level and trend, existing debt and holdback, the main risks>
```

## 1. Statement integrity
Accounts received, period covered, full months, balance check result, rows skipped, date-order assumption,
anything missing (e.g. a second operating account mentioned in transfers but not provided).

## 2. Revenue
Monthly table (from `metrics.md`), average, trend, consistency (revenue days, variation), top payers and
concentration, cash share. **Excluded from revenue** with amounts and reasons (transfers, loan proceeds, owner
money, refunds, one-offs you decided).

## 3. Balances
Average daily balance, minimum, negative days, returned items and overdraft fees by month.

## 4. Existing debt
Each position: payee, type, frequency, amount, start, still live? Run-rate debt service, holdback, coverage.
New funding events and stacking.

## 5. Proposed facility (if given)
Monthly equivalent, holdback and coverage with it. State plainly if coverage falls below 1.0x.

## 6. Red flags
Table from `metrics.md`, with a sentence each on what it means for this applicant.

## 7. Questions and conditions
Questions for the applicant (unexplained credits, missing accounts, purpose of large transfers), documents to
request (original statements, payoff letters, contracts with the largest customer), and possible conditions
(payoff of a position, minimum balance). **Decision support only: no approve or decline.**

Never invent figures: every number comes from `underwriting.json` or `metrics.md`.
