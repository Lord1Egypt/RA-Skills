---
name: in-lpg-find-distributor
description: Find the nearest LPG distributor, contact number and timings by pincode from the oil company locators (nearest gas agency, gas dealer number)
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": {
      "emoji": "📍",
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
        "migrants"
      ],
      "evidence": "https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/",
      "checked": "2026-12-19"
    }
  }
---

# Find nearest distributor

## When to use

- "nearest gas agency"
- "gas dealer ka number"

## What you need

The pincode or area, and the oil company (Indane, HP Gas or Bharat Gas). If unknown, check all three.

## Steps

1. Open the distributor locator on the company site: Indane https://cx.indianoil.in, HP Gas https://myhpgas.in, Bharat Gas https://my.ebharatgas.com. These locators are public pages; there is no documented API, so read the page the way a user would.
2. Enter the pincode in the locator's search box and read the distributor name, address, phone and timings.
3. If the page shows several, list up to three nearest ones.
4. If the page has changed or has no locator, say so and ask the user to check the company site or the cash memo.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, account numbers or ID numbers from what the user shares. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first.
List the distributor name, address, phone and timings, one per line.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/
