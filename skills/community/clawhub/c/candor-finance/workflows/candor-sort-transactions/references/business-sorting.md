# Business transaction sorting

Load this when `workspace_setup.kind` is `business`.

## Fixed 36-category taxonomy

Business transactions use Candor's fixed 36-category taxonomy (3 income, 25
Schedule C-aligned expense, and 8 movement categories). Do not invent custom
category names. Read the active categories and totals first:

```sh
candor data query categories --since START --until END --reason "Read business categories and totals"
```

- **Owner movements:** mark money paid to the owner, such as a transfer out to
  their personal accounts, as `owner_draw`: it counts as owner pay. Mark a
  personal purchase on a business account as `personal_spending`, however it was
  paid: it counts apart from owner pay and business costs. Either one corrects a
  record read as the other. Money the owner puts in is `owner_contribution`.
  Reimbursing business costs the owner paid personally is `owner_reimbursement`.
- **Internal transfers:** `transfer` is for moves between the business's own
  accounts (including paying a business card). An unmarked transfer out to an
  unseen account stays unsorted until marked as `owner_draw` or another
  category.
- **Payroll:** where a payroll provider debits net pay and taxes separately,
  net pay is `wages` and the tax debit is `payroll_taxes`. Employee benefits
  and retirement contributions are `employee_benefits` and `retirement_plans`;
  owner pay on a sole proprietorship is `owner_draw`.
- **Taxes:** quarterly estimated income tax paid for the owner is
  `tax_payment` (movement, not an expense); business licenses and sales tax
  remitted are `taxes_and_licenses`.

## Monthly close unsorted queue

Use `unsorted_month` to pull the exact records holding a month's close open
(`no_business_category`, `guessed_category`, `unmatched_transfer`,
`unconfirmed_client`, `unconfirmed_payee`):

```sh
candor transactions list --unsorted-month YYYY-MM --limit 100 --reason "Read records holding this month's close open"
```

Each row lists `unsorted_reasons` and `unsorted_counterparties` (the exact
names `counterparties.confirm` takes).

## Clients, contractors, and payer kinds

Confirm payers and payees so client revenue, 1099 contractor totals, and
processor payout checks read cleanly:

```sh
candor counterparties confirm --file COUNTERPARTY.json --reason "Confirm whether this counterparty is a client, contractor, or payment processor"
```

## Gross processor payouts

Card processors and marketplaces (Stripe, Square, PayPal, Etsy) deposit net
payouts after fees. First confirm the processor with `counterparties.confirm`
and read its exact payer label from `data.query` `cashflow`'s
`business.payouts_net.payers`, then pull its net payouts:

```sh
candor transactions list --payouts-net-payer "PAYER_LABEL" --limit 100 --reason "Read net processor payouts to record gross"
```

Record each payout with `transactions.breakdown.set` rather than editing the
bank deposit amount:

- **Gross sales and fees:** pass the `parts` (`sales`, `commissions_and_fees`,
  refunds, or adjustments) whose net equals the posted deposit.
- **Payout holding or releasing a reserve:** pass `holds_reserve: true` with
  no `parts`; the payout stays net so Candor stops treating it as unrecorded.

```sh
candor transactions breakdown set --file BREAKDOWN.json --reason "Record gross sales and fees or mark a reserve payout"
```
