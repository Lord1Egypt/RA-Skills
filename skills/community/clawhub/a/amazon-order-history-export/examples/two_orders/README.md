# Example: a small Amazon download

`Retail.OrderHistory.1.csv` is an invented file in the layout of Amazon's "Request your data" download: four items
in three orders, one of them cancelled, with "Not Available" in the columns Amazon leaves empty.

    python scripts/amazon_orders.py examples/two_orders --out examples/two_orders/output --tag "Office=ink,paper,chair" --tag "Kids=kids"

## What it writes

`amazon-orders.csv` (one row per order; the cancelled chair is left out):

```
date,order_id,items,products,total,refunded,net,currency,website
2026-03-02,111-0000001-0000001,3,"Printer ink, black XL | Copy paper, 500 sheets",45.33,0.00,45.33,USD,Amazon.com
2026-04-15,111-0000002-0000002,1,Kids' building blocks set,34.56,0.00,34.56,USD,Amazon.com
```

The report it prints:

```
# Amazon order history report

- Retail.OrderHistory.1.csv: items, 4 rows

Items: 4 in 3 orders, from 02 Mar 2026 to 20 Apr 2026

| Year | Currency | Spent | Orders | Items | Refunded | Net |
|---|---|---|---|---|---|---|
| 2026 | USD | 79.89 | 2 | 4 | 0.00 | 79.89 |

## By tag

- Office (USD): 45.33
- Kids (USD): 34.56

## Biggest spends by product

- Kids' building blocks set: USD 34.56
- Printer ink, black XL: USD 26.99
- Copy paper, 500 sheets: USD 18.34

## Notes

- 1 cancelled item is listed but left out of spending.
- No refund or return file was given, so refunds are 0. Amazon's download has them in a separate CSV.
- Totals are Amazon's figures per item. A card statement shows charges per shipment, so its amounts can differ from order totals.
```

It also writes `amazon-orders.xlsx`, `amazon-items.csv`, the month, year and tag summaries, and `budget-import.csv`.
