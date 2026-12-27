# Business reviews and period closings

Load this when `workspace_setup.kind` is `business`.

## Weekly check-ins and period reviews

In addition to routine weekly check-ins, Candor runs monthly, quarterly, and
year-end period reviews (`review.period`). A weekly review never supersedes an
open period review.

- **Attached figures:** a business review area may carry `figure`, one of
  Candor's own computed figures as it reads right now. When `no_longer` is set,
  the figure no longer supports the area; confirm in the records and record the
  outcome (`set_aside` or `looked_into`).
- **Unset inputs:** check `saved_state.settings` for business inputs still
  unset (entity/tax inputs, reserve account, account roles) and settle them
  with the typed writes rather than notes.
- **Standing decisions:** check earlier period closings' standing decisions in
  the opening (they carry across reviews for 13 months). Settle or reopen a
  decision when the records or the owner answer it.

## Closing an open period review

When going over an open monthly, quarterly, or year-end review with the owner:

1. Read the period's underlying figures (`data.query` `cashflow`, `taxes.get`)
   and any records referenced by its areas.
2. Record outcomes for each area you looked into (`looked_into`, `set_aside`,
   or `waiting_on_person`).
3. Once you and the owner have reviewed the period, close it via
   `reviews.update` with a plain-language summary and any standing decisions
   they settled on:

```sh
candor reviews update --file OUTCOME.json --reason "Record review outcomes and close the open period review"
```

4. Offer a snapshot of the closed review. If the owner requests or agrees
   to keep it, load `period_review`, preview the page and save it after
   closing so it includes the decisions. Attach it as agreed with
   `reviews.update` using `review` and `report_key`.

```sh
candor templates get period_review --reason "Read the period review template to save the period page"
```

For deeper dives raised by an area, check `area.template` or
`saved_state.reports.suggested_templates` (`cash_ahead`, `tax_estimate`,
`clients`, `costs`, `for_my_preparer`).
