---
name: in-lpg-book-cylinder
description: Book an LPG refill with the user's distributor after confirming price and delivery slot (gas book, LPG cylinder booking, cylinder book karna)
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": {
      "emoji": "🔥",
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
        "en",
        "ta",
        "mr"
      ],
      "users": [
        "elders",
        "households",
        "women"
      ],
      "evidence": "https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/",
      "checked": "2026-12-19"
    }
  }
---

# Book LPG refill

## When to use

- "gas book kar do"
- "LPG cylinder book karna hai"
- "எரிவாயு சிலிண்டர் புக் செய்"

## What you need

The LPG company (Indane, HP Gas or Bharat Gas), the consumer number or registered mobile, and the user's own login to the company portal or app.

## Steps

1. Ask which company the connection is with. Open the matching portal in the user's logged-in browser: Indane https://cx.indianoil.in, HP Gas https://myhpgas.in, Bharat Gas https://my.ebharatgas.com.
2. Open the refill booking page. Read: cylinder type, the price shown, the delivery address and the delivery slot if offered.
3. Show the user the price and address. If the price is far above the published price for their city, use `in-lpg-price-today` before booking.
4. After the user says yes, submit the booking. The OMCs also run WhatsApp and IVRS booking numbers; tell the user to take those from the company's own site or their cash memo.
5. Give the booking reference. Mention that the delivery code (DAC) arrives by SMS and is to be shared only with the delivery person at the door.
6. If a captcha or OTP appears, ask the user to enter it. If the page is down or looks different from these steps, say so, give the official link and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, account numbers or ID numbers from what the user shares. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first.
First line: booked or not, with the reference. Then the price and the expected delivery.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/
