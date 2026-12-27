---
name: in-pan-aadhaar-link-nri
description: Check PAN operative status and explain whether an NRI needs to link PAN with Aadhaar (PAN Aadhaar link, inoperative PAN, NRI exempt)
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PAN-Aadhaar link status NRI

## When to use

- "Is my PAN inoperative?"
- "PAN Aadhaar link karna zaruri hai?"
- "I am an NRI without Aadhaar, will my PAN stop working?"

## What you need

The user's PAN, and whether the user is a resident or NRI and has an Aadhaar. The user solves any captcha or OTP.

## Steps

1. Open the Link Aadhaar status page on https://www.incometax.gov.in/iec/foportal/ in the OpenClaw browser. There is no public API.
2. Enter the PAN and, if the page asks, the Aadhaar number, as the user gives them. If a captcha or OTP appears, ask the user to type it.
3. Read the status text on the page: whether PAN is linked, and its operative state.
4. Explain that NRIs without Aadhaar are generally exempt from linking, as the portal notes. Say that this depends on residential status and to check the portal's own wording or ask a chartered accountant.
5. If the PAN shows as inoperative, quote the page and tell the user the page's next step. Do not file anything for the user.
6. If the portal is down or has changed, give the link and ask the user to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the PAN or Aadhaar number after the chat; show only the last four digits.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://www.incometax.gov.in
https://www.incometax.gov.in/iec/foportal/
