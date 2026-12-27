---
name: in-lpg-booking-status
description: Check whether a booked LPG cylinder has been dispatched and when it will arrive, and explain the delivery code (gas delivery status, DAC, cylinder kab aayega)
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": {
      "emoji": "📦",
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
        "elders",
        "households"
      ],
      "evidence": "https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/",
      "checked": "2026-12-19"
    }
  }
---

# Cylinder booking and delivery status

## When to use

- "mera cylinder kab aayega"
- "gas delivery status"
- "DAC code kya hai"

## What you need

The LPG company, the consumer number or registered mobile, and the user's login. A forwarded distributor SMS also works.

## Steps

1. If the user forwards the distributor SMS, read the booking number, the status and any delivery code from it first.
2. Otherwise open the company portal after login: Indane https://cx.indianoil.in, HP Gas https://myhpgas.in, Bharat Gas https://my.ebharatgas.com. Open booking history and read the latest booking, its status and date.
3. Explain the delivery code (DAC): the code sent by SMS that the user gives the delivery person to confirm delivery. Never ask the user to share it in chat.
4. If the status is booked but not dispatched for several days, suggest `in-lpg-grievance` and ask for the booking date.
5. If a captcha or OTP appears, ask the user to enter it. If the page is down or looks different from these steps, say so, give the official link and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, account numbers or ID numbers from what the user shares. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first.
First line: the status and the date. Then what to do next, such as keep the DAC ready or complain.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.newsonair.gov.in/all-domestic-lpg-consumers-receive-refills-at-regulated-retail-selling-prices-mopng-in-ls/
