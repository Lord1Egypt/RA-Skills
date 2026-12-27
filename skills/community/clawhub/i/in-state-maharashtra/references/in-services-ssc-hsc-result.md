---
name: in-services-ssc-hsc-result
description: Find Maharashtra SSC or HSC results and the hall ticket on the board site or DigiLocker (12th result, 10th result, hall ticket)
homepage: https://mahahsscboard.in
metadata:
  {
    "openclaw": { "emoji": "📝", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["students"],
        "evidence": "https://mahahsscboard.in",
        "checked": "2026-12-19",
      },
  }
---

# SSC/HSC results and hall ticket

## When to use

- "12th result"
- "10th result kab lagega"
- "Mera hall ticket kaise download karu"

## What you need

Class (SSC or HSC), roll or seat number, mother's name or other detail the result page asks for, and for DigiLocker the user's own login.

## Steps

1. Open https://mahahsscboard.in and look at the notices, result and hall ticket links. Report dates only as shown.
2. For a result, follow the board's result link, enter the seat number and other fields the page asks for, and ask the user to type any captcha. There is no public API for individuals.
3. Read the marks, percentage and pass or fail status as shown. Do not alter or round figures.
4. For a digital marksheet, DigiLocker needs the user's own login; ask them to sign in and type the OTP.
5. For a hall ticket, the school or college usually gives it; check the board notices for the current method.
6. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://mahahsscboard.in
