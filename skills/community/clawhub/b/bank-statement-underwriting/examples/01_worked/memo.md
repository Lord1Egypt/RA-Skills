# Worked example: Harbor Street Bakery (synthetic statements)

```
Applicant: Harbor Street Bakery LLC | Statements: Operating and Savings, 1 Jan to 30 Jun 2026 (6 full months) | Request: advance repaid at $350 per business day
Summary: Steady revenue of about $46,200 a month with no downward trend, but two overlapping daily advances and a term
loan already take an estimated $16,969 a month (37% of revenue). Operations cover current repayments only 0.72x;
with the proposed payment, holdback would be 53% and coverage 0.5x.
```

## 1. Statement integrity
Two accounts received, both reconcile (every running balance adds up). No rows skipped; US date order confirmed by
values over 12. Seven transfers between the two accounts were paired and excluded.

## 2. Revenue
| Month | Revenue |
|---|---|
| Jan | 46,404.96 |
| Feb | 45,063.03 |
| Mar | 44,355.58 |
| Apr | 48,520.03 |
| May | 46,047.72 |
| Jun | 46,714.47 |

Average $46,184.30; revenue on 25 to 27 days a month. Sources: card settlements 63%, Cityview Cafe Group 22%,
Riverside Schools 9%, cash 6%. No single customer above 40%.

**Excluded from revenue:** $30,000 Rapid Funding (10 Feb) and $20,000 Summit Capital (5 May), both advance
proceeds; $5,000 owner money (3 Mar); $7,500 "DEPOSIT 88213" (14 Apr), a round sum with no payer, excluded pending
an explanation; interest; transfers between own accounts.

## 3. Balances
Average daily balance rose from $17,041 (Jan) to $84,259 (Jun), largely from advance proceeds. Two returned items
in January; none since. No negative end-of-day balances.

## 4. Existing debt
| Position | Type | Payment | Since | Monthly |
|---|---|---|---|---|
| First Community Bank | Term loan | $1,150 monthly | Jan (or earlier) | 1,150.00 |
| Rapid Funding | Daily advance | $420 per business day | 12 Feb | 9,101.40 |
| SMRT Capital (Summit Capital) | Daily advance | $310 per business day | 7 May | 6,717.70 |

Run-rate debt service $16,969.10 a month, 37% of revenue. Cash flow before debt $12,269.42 a month, so coverage is
0.72x: the business is already paying more in debt than operations generate. The Summit advance was taken while
the Rapid advance was still being repaid (stacking).

## 5. Proposed facility
$350 a business day = $7,584.50 a month. Holdback with it 53%; coverage 0.5x.

## 6. Red flags
| Severity | Flag | Meaning here |
|---|---|---|
| High | Stacking | Two daily advances overlap from 7 May; a third would mean three fixed daily pulls on revenue |
| High | New funding while an advance was being repaid | Summit funded on 5 May during the Rapid repayment period, which often signals borrowing to cover earlier advances |
| High | Debt service 37% of revenue | Coverage below 1.0x before any new facility |
| Medium | Returned items | Two in January, none since |

## 7. Questions and conditions
- Questions for the applicant:
  - What was the $7,500 "DEPOSIT 88213" on 14 April?
  - What are the remaining balances on Rapid Funding and Summit Capital?
  - Are there other business accounts?
- Documents to request:
  - payoff letters for both advances;
  - original bank statements, or bank-verified access, to confirm the exports;
  - the Cityview Cafe Group contract.
- Possible conditions: payoff of one or both advances from the proceeds; a lower daily payment.

Not checked: accounts not provided, identity and ownership, credit bureau data, tax returns, and authenticity beyond the
running-balance check. Decision support only; no approve or decline.
