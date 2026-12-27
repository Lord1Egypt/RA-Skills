---
name: in-transport-mumbai-police-traffic-fine
description: Verify a Mumbai or Pune traffic e-challan notice and settle the fine on the Maharashtra e-challan site (traffic challan, e-challan, Mumbai police fine).
homepage: https://transport.maharashtra.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🚔",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-maharashtra",
      "access": "browser_login",
      "languages": [
        "mr",
        "hi",
        "en"
      ],
      "users": [
        "vehicle-owners"
      ],
      "evidence": "https://mahatrafficechallan.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Verify and pay a Maharashtra traffic e-challan

## When to use

- "Challan SMS khara aahe ka?"
- "Mere gaadi par e-challan hai kya, check karo"
- "Traffic fine kaise bharun?"

## What you need

The vehicle number or the challan number from the SMS or notice. If the user sends the SMS, read it first.

## Steps

1. Read the SMS or notice: challan number, vehicle number, date, place, offence and amount. Warn the user not to open links inside a suspicious SMS.
2. Open https://mahatrafficechallan.gov.in yourself in the OpenClaw browser, not through the SMS link.
3. Search by challan number or vehicle number as the page offers and compare the result with the SMS: number, date, place and amount.
4. If the challan is not found, say it may be fake or not yet updated and tell the user to check the page later or at the traffic office; do not call it fake with certainty.
5. To settle, show the details and amount, then follow the Approval section; the user completes the payment step themselves.
6. If the site is down, times out, blocks the browser or looks different from these steps, stop, say so, link the official page and ask the user to check it or retry later; do not guess a field or a button.
   If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep OTPs, passwords or uploaded documents after the task; keep only the application or reference number if the user agrees.

## Reply

Reply in the user's language, short, with the key fact first (status, amount, due date or answer), then the next action.
If the official page could not be read or does not say something, state that and link it; do not fill the gap.

## Sources

https://mahatrafficechallan.gov.in
https://transport.maharashtra.gov.in
https://parivahan.gov.in/parivahan
