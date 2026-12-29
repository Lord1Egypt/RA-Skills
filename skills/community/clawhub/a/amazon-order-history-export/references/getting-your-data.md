# Getting your Amazon order history

## The download (all Amazon sites)

Amazon's old "Order History Reports" page is gone; the replacement is the privacy download.

1. Signed in on the Amazon website: Account, **Request your data** (under "Manage your data"; the help pages also link
   to it).
2. Choose the data category **Your Orders** (or "Request all your data" for everything), then **Submit request**.
3. Confirm the request from the email (or the message in your Amazon account).
4. Amazon emails again when it's ready, often within hours, sometimes days. Download the zip from the link.

Pass the zip as it is. Inside:

- `Retail.OrderHistory.1/Retail.OrderHistory.1.csv`: one row per item for Amazon.com (or your main site).
  `Retail.OrderHistory.2`, `.3` and so on hold other Amazon sites you ordered from.
- Return and refund CSVs in their own folders (names vary). The skill finds any CSV with an order ID and a refund
  amount column and matches refunds to orders by order ID. CustomerReturns files (return requests, no amount) are
  ignored. A refund counts in the year it was paid.
- Digital orders (Kindle, apps, video; `Digital Items.csv` and similar) are in separate folders with different
  columns. They're listed in the report as not read, and aren't in the totals, unless they carry the usual order
  columns (Order ID with Total Owed or Unit Price).

## Columns worth knowing (Retail.OrderHistory)

Order ID, Order Date (UTC, ending in Z), Currency, Unit Price, Unit Price Tax, Shipping Charge, Total Discounts,
Total Owed, Shipment Item Subtotal and Tax, ASIN, Quantity, Payment Instrument Type, Order Status, Shipment Status,
Ship Date, Product Name, plus addresses and gift fields. Many cells say "Not Available"; the skill treats them as
blank. Shipment Item Subtotal and its Tax are for the whole shipment when several items ship together.

## Older reports

Downloads from the old Order History Reports page (Items report: Order Date as mm/dd/yy, Title, Category, ASIN/ISBN,
Purchase Price Per Unit, Item Subtotal, Item Total) read too, and add a Category column.

## Amazon Business

Amazon Business accounts have their own reports (Business Analytics). Their CSVs usually read, because the column
names are similar (Order ID, Order Date, Item Net Total); check the report's file list to see which were used.

## Why totals can differ from a card statement

Amazon charges the card when each shipment leaves, so one order can be several charges, and gift card or promotional
balances reduce what the card pays. The download gives item figures, not charges.
