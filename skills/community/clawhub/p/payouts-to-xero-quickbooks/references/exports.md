# Getting the exports, and setting up the books

Menu names change; these are the usual routes.

## Exports

| Processor | Where | Pick |
|---|---|---|
| PayPal | Activity (or Reports), Download / Activity download | Transaction type: Balance affecting; format CSV; the date range |
| Stripe | Balances (or Reports, Balance), Export or Download | Itemised CSV; for payout matching, the Payout reconciliation report, itemised |
| Shopify Payments | Finance (or Settings, Payments), Payouts, View transactions, Export | All transactions or a date range, CSV |
| Square | Transactions, Export, Transactions CSV | The date range |

Exports cover a date range; a payout early in the range can include sales from before it, so its check in the
report may not add up. Export a few days wider than the period you need.

## Setting up Xero

1. Accounting, Bank accounts, Add bank account, "Other" or the processor (PayPal has a direct feed; the import works
   too). Make one per currency.
2. Import the `-xero.csv` into it (Manage account, Import a statement).
3. Reconcile: sales lines to the customer invoices or to a sales account; fee lines to Bank fees (or Merchant fees);
   payout lines as a transfer to the main bank account, where the same amount arrives a day or two later.

## Setting up QuickBooks Online

1. Chart of accounts, New, Bank (name it "PayPal GBP", "Stripe USD"...).
2. Banking, Upload transactions, choose the `-quickbooks.csv`, map Date, Description and Amount.
3. Categorise: sales to income (or match invoices), fees to Bank charges / Merchant fees, payouts as Transfer to the
   real bank account.

## Gross or net?

The default (`--style split`) books the full sale and the fee separately, which shows true sales and fees in the
profit and loss. `--style net` writes one line per transaction at the net amount; simpler, but sales are understated
by the fees.

## Year end

The report's monthly table gives the year's processor fees in one place: total the Fees column for the accounts, and keep the ledger CSV with the year's records.
