---
name: in-lpg-price-today
description: Find today's LPG cylinder price (14.2 kg, 19 kg, 5 kg) for the user's city and explain the change (aaj gas cylinder ka rate, LPG price Delhi)
homepage: https://mopng.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "💰",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "utilities",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "households",
        "shopkeepers",
        "students"
      ],
      "evidence": "https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/",
      "checked": "2026-12-19"
    }
  }
---

# Today's LPG cylinder price

## When to use

- "aaj gas cylinder ka rate"
- "LPG price Delhi"
- "commercial cylinder price"

## What you need

The city or pincode and the cylinder size (14.2 kg, 19 kg or 5 kg).

## Steps

1. There is no official price API. Read the price from the public price pages of the oil marketing companies; no login is needed. The Indian Oil price page at https://iocl.com/prices-of-petroleum-products is not confirmed, so check that it opens and shows LPG; otherwise use the company sites: https://cx.indianoil.in, https://myhpgas.in or https://my.ebharatgas.com.
2. Find the row for the user's city and cylinder size. Report the price and the date shown on the page.
3. If the user asks why it changed, say that the page or the oil company's notice gives the reason; do not guess. If the user asks about the delivery price they paid, ask for the cash memo and compare.
4. If no page shows the price, say so, and tell the user to check the distributor or the company site.
5. Do not use third-party price sites unless the user asks, and say that they are not official.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, account numbers or ID numbers from what the user shares. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first.
First line: the price for the city and size, with the date. Then why it changed if the source says.

## Sources

https://iocl.com/prices-of-petroleum-products
https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/
