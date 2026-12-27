# Example: a small UK shop's PayPal month

`Download.CSV` is an invented PayPal Activity Download: two sales with fees, a refund (PayPal returns part of the
fee), a pending authorisation (left out: it doesn't move the balance), a withdrawal to the bank, and a conversion
of £100 into euros.

    python scripts/payouts.py examples/paypal_shop/Download.CSV --out examples/paypal_shop/output

`output/` has the Xero and QuickBooks files for the pound and euro balances, the ledger, and the report. The
pound file's lines add up to the change in the PayPal balance, and the running balance in the export is checked
line by line.
