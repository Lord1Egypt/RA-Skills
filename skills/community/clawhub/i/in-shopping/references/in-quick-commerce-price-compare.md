---
name: in-quick-commerce-price-compare
description: Compare one grocery cart across Blinkit, Zepto, Instamart and BigBasket including fees (sabse sasta, price compare, quick commerce)
homepage: https://blinkit.com
metadata:
  {
    "openclaw": { "emoji": "⚖️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "shoppers"],
        "evidence": "https://www.ibef.org/news/quick-commerce-orders-soar-to-rs-64-000-crore-us-7-47-billion-in-fy25-to-touch-rs-2-00-000-crore-us-23-34-billion-by-fy28",
        "checked": "2026-12-19",
      },
  }
---

# Compare quick commerce prices

## When to use

- "Milk bread eggs sabse sasta kahan?"
- "Compare onions price on Zepto vs Blinkit"
- "Which app is cheapest for this cart?"

## What you need

The item list with sizes and quantities, and the delivery location the user is signed in with. The user must be logged in on each app's site in the OpenClaw browser. Terms of the sites restrict scraping, so use only the user's own session.

## Steps

1. Confirm each item, brand and pack size so the comparison is like for like.
2. In the logged-in browser, open each site: https://blinkit.com, https://www.zeptonow.com, https://www.swiggy.com and https://www.bigbasket.com. Check the delivery location is the user's.
3. Add the items to a cart on each site one by one; do not open many pages at once. Read the item price, delivery fee, handling and small-cart fee, and the total. Do not place any order.
4. Note out-of-stock items and substitutions. Present a table with one row per app: items cost, fees, total, delivery time shown.
5. If a site shows a captcha, asks for an OTP, or the layout changed, skip it and say so. Empty the carts you made if the user asks.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Name the cheapest total including fees first, then the table and the gap to the next one.

## Sources

https://blinkit.com
https://www.zeptonow.com
https://www.swiggy.com
https://www.bigbasket.com
