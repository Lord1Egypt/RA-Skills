---
name: in-challan-pay
description: Pay a pending e-challan on the Parivahan eChallan portal after you approve, and save the receipt (challan bharna, pay challan online, UPI, DL).
homepage: https://echallan.parivahan.gov.in/index/accused-challan
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://echallan.parivahan.gov.in/index/accused-challan",
        "checked": "2026-12-19",
      },
  }
---

# Pay a challan

## When to use

- "challan bharna hai"
- "pay challan for DL-01..."
- "Please pay this challan and save the receipt"

## What you need

The challan number, vehicle number or licence number. The user pays through their own UPI app or card; you never do.

## Steps

1. Open https://echallan.parivahan.gov.in/index/accused-challan in the browser and look up the challan as in `in-challan-check`. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Select the pending challan and read out its details and amount to the user.
3. Compare the amount on the payment page with the challan amount. If they differ, tell the user before going on.
4. After the user says yes, continue to the payment page. The payment options on the portal are UPI and card. Let the user complete the payment in their own app; wait while they do it.
5. Once paid, download or screenshot the receipt and read out the transaction reference. Look the challan up again and confirm it shows as paid.
6. If the payment fails or money is debited without a receipt, do not retry; tell the user to check the bank message and the official portal page for how to raise it.
7. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store card or UPI details. Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: paid or not paid, and the amount. Then the receipt reference and where the receipt file is.

## Sources

https://echallan.parivahan.gov.in/index/accused-challan
