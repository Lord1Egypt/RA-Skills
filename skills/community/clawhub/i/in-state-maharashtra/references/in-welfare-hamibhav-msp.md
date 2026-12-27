---
name: in-welfare-hamibhav-msp
description: Guide a farmer registration for Maharashtra soybean or cotton MSP purchase (hamibhav, MSP, soybean registration, NAFED, kapus kharedi).
homepage: https://www.nafed-india.com
metadata:
  {
    "openclaw": {
      "emoji": "🌾",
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
        "farmers"
      ],
      "evidence": "https://www.nafed-india.com",
      "checked": "2026-12-19"
    }
  }
---

# MSP procurement registration for soybean and cotton

## When to use

- "Soybean hamibhav nondani kashi karaychi?"
- "Kapas MSP par bechne ke liye registration kaise karein?"
- "Hamibhav kendra kuthe aahe?"

## What you need

The farmer's mobile for OTP, the 7/12 extract with the crop sown, the bank account passbook (last four digits only), and the district.

## Steps

1. Open https://www.nafed-india.com in the OpenClaw browser. It is the national NAFED site; the Maharashtra procurement registration portal was not confirmed, so find the procurement or farmer registration link on it.
2. If you cannot find a Maharashtra registration link, say so and ask the user to check the linked site or their local agriculture office or procurement centre.
3. If a registration form is found, read the eligibility and document list, and fill it from what the user gave you.
4. Use the `in-view-7-12` skill if the user needs help reading the 7/12 extract.
5. Show the summary, then follow the Approval section before submit.
6. Do not state the MSP price or the last date from memory.
7. If the site is down, times out, blocks the browser or looks different from these steps, stop, say so, link the official page and ask the user to check it or retry later; do not guess a field or a button.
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

https://www.nafed-india.com
