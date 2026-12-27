# Workflow, files and rules

## Who and when

MTD for Income Tax applies to sole traders and landlords by qualifying income (gross self-employment plus property
income, before expenses) on the tax return two years earlier: over £50,000 in 2024-25 means from 6 April 2026;
over £30,000 in 2025-26 from 6 April 2027; over £20,000 in 2026-27 from 6 April 2028.

Quarterly updates are **cumulative**: each covers the tax year so far.

| Update | Standard period | Calendar period (if chosen) | Deadline |
|---|---|---|---|
| 1 | 6 Apr - 5 Jul | 1 Apr - 30 Jun | 7 Aug |
| 2 | 6 Apr - 5 Oct | 1 Apr - 30 Sep | 7 Nov |
| 3 | 6 Apr - 5 Jan | 1 Apr - 31 Dec | 7 Feb |
| 4 | 6 Apr - 5 Apr | 1 Apr - 31 Mar | 7 May |

An update is needed for each business even with nothing to report. No accounting or tax adjustments go into
quarterly updates (disallowable items, accruals, capital allowances): those are made once after update 4, before
the tax return. Corrections to earlier months simply go into the next cumulative update.

## business.json

```json
{
  "tax_year": "2026-27",
  "calendar_quarters": false,
  "businesses": [
    {"id": "SE1", "name": "Kowalski Plumbing", "type": "self-employment"},
    {"id": "PROP", "name": "14 Elm Road", "type": "uk-property", "consolidated": true, "annual_turnover": 13800}
  ],
  "accounts": {"Business": "SE1", "Rent": "PROP", "Savings": "personal"},
  "subcontractors": ["Dan Price Electrical"],
  "rules": [{"match": "ACME TIMBER", "category": "cost_of_goods", "business": "SE1"}]
}
```

- `type`: `self-employment`, `uk-property` or `foreign-property`. Each sole trade is its own business.
- `accounts`: the names given with `--account-names`, mapped to a business id, or `personal` (everything from that
  account is left out). Transactions mentioning another listed account are treated as transfers.
- `consolidated`: report just total income and total expenses (allowed when that business's turnover is under the
  £90,000 VAT threshold). Give `annual_turnover` (last year's, or expected); otherwise this year's income so far is
  scaled to 12 months. Over the threshold, the full categories are produced with the reason. Residential finance
  costs are always reported separately. Some software applies this only when every business is under £90,000:
  check with theirs.
- `rules`: the person's own regular payees, checked before the built-in rules. Optional `direction` (in/out),
  `status`, `note`, and `"check": true` to keep asking.

## records.csv

| Column | Meaning |
|---|---|
| id | stable ID (keeps decisions with `--keep`); rows you add can use any unique id |
| date, account, description, amount | from the statement; money in is positive, money out negative |
| business, category | business id and category code (see categories.md); blank unless status is business |
| status | business, personal, transfer, duplicate, receipt-matched, ignore |
| note | why: the rule that matched, the receipt it was matched to, or your reason |
| check | not empty = still needs a person's decision; clear it when settled |
| source | file and row it came from (or "manual" for rows you add) |

Edit it directly. To split a row (a mortgage payment, a mixed shop): change its amount to the business part and
add a row with the rest (new id, `source` manual, status personal). A refund from a supplier is a positive amount
in the expense category; a refund to a customer is a negative amount in turnover.

## Each quarter

1. Export the new statements (or all of them) and receipts.
2. `prepare_records.py ... --keep records.csv --out records.csv`: earlier decisions, splits and added rows are kept.
3. Review the rows with `check`.
4. `quarter_totals.py records.csv --config business.json --quarter N --previous update-q(N-1).json`.
5. Enter the cumulative figures in MTD-compatible or bridging software and send by the deadline.

## Landlord points

- Mortgage: only the interest is a residential finance cost (relief comes as a tax reduction, so it's reported
  apart from expenses). Capital repayments are personal.
- Letting agent paying rent net of fees: record the gross rent as `rent_income` and the fees as `property_fees`,
  from the agent's statement (add the fee as a row and raise the rent row to the gross amount).
- Jointly owned property: record your share only. HMRC allows simplified records for joint lets; ask their accountant.
- Furnished holiday lettings no longer have separate rules from April 2025; treat them as property income.

## Limits

- Doesn't submit to HMRC or do the year-end tax return; needs MTD-compatible or bridging software to send.
- Not tax advice. Category suggestions come from keyword rules and always flag what they aren't sure about.
- Capital purchases (vans, large equipment), use of home, and mixed business/private use need the person's or
  their accountant's judgement.
