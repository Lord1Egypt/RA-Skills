# Transaction categories and how to decide review items

`underwrite.py` assigns every transaction a category by rule. Anything ambiguous or material goes to the review
queue; you decide it in `decisions.json` with a reason. **Revenue** is the sum of the revenue categories minus
returned deposits. Everything else is excluded from revenue.

## Credits (money in)

| Category | Revenue? | Typical descriptions | Decide this when |
|---|---|---|---|
| `card_settlement` | Yes | STRIPE, SQUARE, SHOPIFY, PAYPAL, WORLDPAY, CLOVER, TOAST, MERCHANT DEP, BANKCARD | Card processor payouts. A processor *loan* (e.g. "capital", "loan" in the name) is `loan_proceeds` |
| `customer_payment` | Yes | ACH CREDIT <customer>, PAYMENT FROM, FASTER PAYMENT, BACS, WIRE IN, INVOICE | A named customer paying for goods or services |
| `cash_deposit` | Yes | CASH DEPOSIT, BRANCH DEP, ATM DEP, COUNTER CREDIT | Cash takings. High cash shares need checking against the business type |
| `other_revenue` | Yes | Anything else that is sales income | You've confirmed it is trading income |
| `own_transfer_in` | No | ONLINE TRANSFER FROM SAVINGS, TFR FROM | Money moved from another account of the **same business**. Pairs across uploaded accounts are found automatically; unpaired ones are queued |
| `loan_proceeds` | No | names with FUNDING, CAPITAL, LENDING, LOAN, ADVANCE, FINANCE | Loan, line-of-credit or merchant cash advance proceeds. Check whether new repayment debits start soon after |
| `owner_injection` | No | TRANSFER FROM PERSONAL, OWNER, CAPITAL CONTRIBUTION, DIRECTOR'S LOAN | The owner putting in their own money |
| `refund_reversal` | No | REFUND, REVERSAL, CHARGEBACK REVERSAL | Money coming back, not sales |
| `interest` | No | INTEREST PAID | Bank interest |
| `non_revenue_in` | No | e.g. a family loan, insurance payout, grant, asset sale, tax refund | A one-off that isn't trading income |

## Debits (money out)

| Category | Typical descriptions | Notes |
|---|---|---|
| `debt_repayment` | LOAN PMT, lender names; fixed daily or weekly debits | Counted in debt service. Recurring fixed debits are grouped (`g0`, `g1`…) |
| `payroll` | GUSTO, ADP, PAYCHEX, PAYROLL, SALARIES, WAGES, PAYE | |
| `rent` | RENT, LEASE, LANDLORD, PROPERTY MGMT | |
| `tax` | IRS, EFTPS, HMRC, VAT, SALES TAX | |
| `card_payment` | AMEX EPAYMENT, CREDIT CARD PAYMENT | Business card bills; not counted as debt service (spending is on the card) |
| `owner_draw` | OWNER DRAW, TO PERSONAL, DIVIDEND, DIRECTOR DRAW | Shown separately; not an operating cost |
| `own_transfer_out` | ONLINE TRANSFER TO SAVINGS | Same business, other account |
| `nsf_fee` | NSF, INSUFFICIENT FUNDS, UNPAID ITEM, RETURNED ITEM FEE | Counted as a returned or unpaid item |
| `overdraft_fee` | OVERDRAFT, OD FEE, UNARRANGED | |
| `returned_deposit` | RETURNED DEPOSIT, RETURNED CHECK, CHARGEBACK | A customer payment that bounced: reduces revenue and counts as a returned item |
| `gambling` | CASINO, BETTING, SPORTSBOOK, LOTTERY | Red flag |
| `operating` | Suppliers, utilities, software, everything else | Default for debits |

## Recurring groups

A group is four or more debits to the same payee at a steady interval (daily, weekly, biweekly or monthly) and
nearly the same amount. Daily or weekly groups whose payee looks like a lender are treated as debt
automatically. Other groups are queued: decide `{"debt": true|false, "lender": "...", "type": "mca|term loan|equipment|line of credit|lease|bill", "reason": "..."}`.
Daily and weekly fixed debits are typical of merchant cash advances; a reviewer should treat them as debt unless
the payee is clearly a supplier or a subscription.

## How to decide

- Use the description, the amount pattern, timing (proceeds followed by new debits), and the applicant's
  explanation if you have it. Say which in the reason.
- When unsure whether a credit is revenue, **exclude it** and list it under questions for the applicant.
- Don't reclassify to make the numbers look better. The memo should say what was excluded and why.
