# Example: a plumber who also lets a flat (quarter 1, 2026-27)

Invented data. Ana Kowalski is a sole-trader plumber (`SE1`) and lets 14 Elm Road (`PROP`). Her business account
export is `business.csv`, her rent account `rent.csv`, and she photographed three receipts, typed into
`receipts.csv`.

```bash
python3 scripts/prepare_records.py business.csv rent.csv --account-names "Business,Rent" --config business.json \
    --receipts receipts.csv --out records.csv
```

45 bank transactions and 3 receipts became 48 records. 15 had a check note. Reviewing them with Ana:

- Two payments from people's names were customers paying invoices: turnover.
- Tesco and Costa were personal. The restaurant in August was a client lunch: business entertainment.
- "ODD JOBS SUPPLIES LTD" was materials (cost of goods); "JOHN LEWIS" was personal.
- Each Halifax mortgage payment of £850 was split using the lender's statement: the interest (£410 in May, £405
  in June) as residential finance costs, the rest as personal capital.
- The insurance lines were business insurance and landlord insurance, as suggested.

The Shell receipt matched its card payment and the Toolstation invoice matched its bank payment, so neither was
counted twice; the cash car wash became a record of its own. The £300 from the business account to the rent
account was recognised as a transfer between her own accounts.

```bash
python3 scripts/quarter_totals.py records.csv --config business.json --quarter 1
```

Result (`update-q1.md`), cumulative 6 April to 5 July 2026, due 7 August 2026:

- Kowalski Plumbing: turnover £4,165.25; expenses £1,540.64 across eight categories.
- 14 Elm Road: rent £3,450.00; expenses £223.00; residential finance costs £815.00 on their own line.
