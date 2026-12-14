# Business taxes and preparer handoff

Load this when `workspace_setup.kind` is `business`.

## Start from Candor's tax and cashflow figures

Read Candor's computed tax state, cashflow, and Schedule C-aligned category
totals before scanning raw transactions:

```sh
candor taxes get --reason "Read tax safe harbor, marked tax payments, and 1099 contractor totals"
candor data query cashflow --reason "Read business profit and tax set-aside figures"
candor data query categories --since YEAR-01-01 --until YEAR-12-31 --reason "Read business totals by Schedule C line"
```

`taxes.get` returns:
- `taxes`: prior-year safe-harbor inputs, federal quarterly checkpoints, marked
  and recorded payments, and unmarked `tax_payment` transactions.
- `tax_set_aside`: profit and self-employment tax pacing for the tax year.
- `contractor_totals`: confirmed 1099 payees split into card-account payments
  vs non-card payments (`paid_otherwise`), threshold status, and `to_sort`
  counts waiting on sorting.

For an S corporation, partnership, or C corporation, Candor withholds
safe-harbor and self-employment estimates and frames category totals for the
preparer's company return.

## Save tax inputs and mark payments

Never guess missing tax inputs. Copy known values from saved context once and
ask the owner for the rest, then save with `taxes.update` (include `started_on`
when the business launched mid-year so pacing covers only active months):

```sh
candor taxes update --file TAX_INPUTS.json --reason "Save business tax inputs"
```

Mark each `tax_payment` transaction with its `tax_year` and federal/state
jurisdiction, or record payments made outside the business accounts and
prior-year overpayments applied:

```sh
candor taxes payments update --file TAX_PAYMENTS.json --reason "Mark tax payments with tax year and jurisdiction"
```

Confirm 1099 contractors so `contractor_totals` stays complete:

```sh
candor counterparties confirm --file COUNTERPARTY.json --reason "Confirm contractor for 1099 totals"
```

## Preparer pages and accountant export

Use Candor's templates when the owner wants a saved page for quarterly pacing
or their accountant:

```sh
candor templates get tax_estimate --reason "Read the quarterly tax estimate template"
candor templates get for_my_preparer --reason "Read the preparer handoff template"
```

For spreadsheets, point the owner to Export in Candor Settings
(`https://app.candor.money/settings`), which packages annual business category
totals with Schedule C lines, monthly income and expenses, payers, and marked
tax payments. State safe-harbor and set-aside assumptions plainly; final tax
treatment belongs to the preparer.
