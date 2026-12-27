---
name: in-lpg-commercial
description: Help small shops, dhabas and hostels with 19 kg commercial LPG price, booking and a GST invoice (19 kg cylinder rate, commercial gas GST bill)
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": {
      "emoji": "🍳",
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
        "dhaba-owners",
        "shopkeepers"
      ],
      "evidence": "https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/",
      "checked": "2026-12-19"
    }
  }
---

# Commercial cylinder 19 kg help

## When to use

- "19 kg cylinder rate"
- "dhaba ke liye gas"
- "commercial gas GST bill"

## What you need

The business name, GSTIN if the user wants a GST invoice, the city and pincode, the oil company, and the business account login if booking.

## Steps

1. Ask whether the user has a commercial connection or wants one. Commercial LPG is separate from domestic.
2. For price, read the 19 kg price for the user's city from the oil company's public pages; prices are public. Use `in-lpg-price-today` for the method and do not quote a figure from memory.
3. To book, open the company's business portal after login: Indane https://cx.indianoil.in, with HPCL and BPCL equivalents. Read the price and delivery address before booking.
4. For GST, the invoice should carry the distributor's GSTIN and the user's GSTIN if given. Ask the user to check the invoice; do not advise on input tax credit. Point to a tax professional.
5. If a captcha or OTP appears, ask the user to enter it. If the page is down or looks different from these steps, say so, give the official link and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the GSTIN or the account number beyond the session.

## Reply

Reply in the user's language, short, with the key fact first.
First line: the 19 kg price with the date read, then what is needed to book or get a GST invoice.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/
