---
name: in-seller-order-reconcile
description: Match an Amazon, Flipkart or Meesho settlement report with orders and flag short payments (seller payout, settlement, commission, TCS, payment kam aayi).
homepage: https://sellercentral.amazon.in
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["shopkeepers", "small-sellers", "women-entrepreneurs"],
        "evidence": "https://meesho.io/",
        "checked": "2026-12-19",
      },
  }
---

# Reconcile marketplace payouts

## When to use

- "is hafte ka settlement check karo"
- "Payment kam aayi, kahan gaya paisa?"
- "Reconcile my Flipkart settlement CSV with my orders"

## What you need

The settlement or payment report downloaded by the user: Amazon Seller Central https://sellercentral.amazon.in, Flipkart Seller Hub https://seller.flipkart.com or Meesho https://supplier.meesho.com.
Also the order report for the same dates, and the bank credit amount.
Ask the user to download them; you cannot log in for them.

## Steps

1. Ask which marketplace and which settlement date or period. Open the files the user sends (CSV, Excel or PDF).
2. Read the column headers first and list them back. Marketplaces rename columns, so map them by meaning: order id, item price, commission or fee, shipping fee, GST or TCS on fees, returns or refunds, and net payout.
3. For each order, compute: item price minus every fee and deduction, and compare it with the net payout line. Add up the totals.
4. Compare the total with the bank credit the user states. Name the gap in rupees.
5. List the orders that look wrong: no payout line, a deduction that appears twice, a return charged without a matching return, or a fee that differs from the same product's other orders.
6. Do not assume the fee rates. Tell the user to compare against the fee page in their own seller account, and give the Seller Central, Seller Hub or Meesho link to raise a ticket there.
7. If a file has a layout you cannot read, say which columns are missing and ask for a different export.

## Privacy

Do not keep customer names, addresses or phone numbers from the reports. Keep only order ids and amounts for the current check. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: total expected, total received and the gap in rupees.
Then the list of orders to raise with the marketplace, each with the amount.
End with the next action, for example "Want a ticket message drafted?".

## Sources

https://sellercentral.amazon.in
https://seller.flipkart.com
https://supplier.meesho.com
