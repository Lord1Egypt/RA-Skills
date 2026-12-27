---
name: in-used-check-before-buy
description: Check a used vehicle before buying: RC, hypothecation, challans, insurance, PUC (used car check, second hand bike, challan)
homepage: https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["buyers"],
        "evidence": "https://www.businesstoday.in/latest/economy/story/red-fort-blast-puts-spotlight-on-rc-transfer-delays-used-car-market-has-outgrown-regulation-say-dealers-502211-2025-11-14",
        "checked": "2026-12-19",
      },
  }
---

# Check a used vehicle before buying

## When to use

- "second hand gaadi lena hai kya check kare"
- "used bike checklist"

## What you need

The vehicle number, the seller's RC copy and insurance paper, and the owner's mobile number if the portal sends an SMS.
If something is missing, ask for it before starting.

## Steps

1. Confirm the vehicle number and read the seller's RC copy: owner name, chassis and engine number, hypothecation entry.
2. Open the Vahan search https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml. The nrservices page https://vahan.parivahan.gov.in/nrservices/ returned HTTP 503 when checked, so say so if it is still down. Read make, model, fuel, registration date, insurance and PUC.
3. Search the vehicle on the Parivahan eChallan lookup (open it from https://parivahan.gov.in/) for pending challans. Each lookup needs a captcha typed by the user.
4. Compare portal values with the RC copy and list any mismatch or open loan entry.
5. Say that an RC with hypothecation needs the bank's NOC and Form 35 before sale. See `in-rc-hypothecation-removal`.
6. Finish with a short red-flag list. Do not say the vehicle is safe to buy; that is the user's call.
7. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
8. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.


## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
https://parivahan.gov.in/
https://vahan.parivahan.gov.in/nrservices/
