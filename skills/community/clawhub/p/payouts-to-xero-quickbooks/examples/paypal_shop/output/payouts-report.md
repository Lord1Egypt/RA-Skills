# Payment processor report

Style: gross sales and fees on separate lines. Each file's lines add up to the change in the processor balance, so in Xero or QuickBooks set the processor up as its own bank account and record payouts as transfers to the real bank account.

## PayPal (EUR)

1 transactions, 2026-03-15 to 2026-03-15; 1 statement lines adding up to 116.50 (the change in the PayPal balance).

| Month | Sales | Refunds | Fees | Disputes | Other | Payouts | Balance change |
|---|---|---|---|---|---|---|---|
| 2026-03 | 0.00 | 0.00 | 0.00 | 0.00 | 116.50 | 0.00 | 116.50 |

1 currency conversion line(s): each currency has its own file, so record the pair as a transfer between the two currency accounts.

## PayPal (GBP)

5 transactions, 2026-03-02 to 2026-03-15; 8 statement lines adding up to 63.40 (the change in the PayPal balance).

| Month | Sales | Refunds | Fees | Disputes | Other | Payouts | Balance change |
|---|---|---|---|---|---|---|---|
| 2026-03 | 1,240.00 | -40.00 | -36.60 | 0.00 | -100.00 | -1,000.00 | 63.40 |

Running balance: 0 break(s); every line adds up.

1 currency conversion line(s): each currency has its own file, so record the pair as a transfer between the two currency accounts.

## Notes

- skipped Download.CSV line 5: Authorization (Pending) doesn't change the balance

Check one month against the processor's own statement before importing a whole year.
