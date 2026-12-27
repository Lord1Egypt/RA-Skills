---
name: in-pan-aadhaar-link-2
description: Check whether PAN is linked to Aadhaar and what an inoperative PAN means for mutual funds and demat (PAN Aadhaar link status, inoperative PAN).
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🔗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.incometax.gov.in/iec/foportal/",
        "checked": "2026-12-19",
      },
  }
---

# PAN-Aadhaar link and inoperative PAN

## When to use

- "PAN Aadhaar link hai ya nahi"
- "Is my PAN linked with Aadhaar?"
- "PAN inoperative ho gaya to MF me kya hoga?"

## What you need

The user's PAN and Aadhaar number, typed or sent by them for this one check.
A mobile for an OTP if the page asks.

## Steps

1. Open https://www.incometax.gov.in/iec/foportal/ in the OpenClaw browser and find the Link Aadhaar Status option on the home page.
2. Enter the PAN and Aadhaar the user gives and read the result message exactly as shown.
3. If the page asks for a captcha or OTP, stop and let the user type it. If the page is down or has moved, say so and ask the user to open the linked page.
4. If the result says the PAN is not linked or is inoperative, explain from the page's own notice what the user must do and what fee or deadline it states. Do not quote any fee or date that the page does not show.
5. Explain in plain words that an inoperative PAN can block KYC, redemptions or new purchases at funds and brokers, and tell the user to ask the fund house or broker what they require.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the PAN or Aadhaar number after the check.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: linked, not linked or inoperative, as shown on the page. Then the next action.

## Sources

https://www.incometax.gov.in/iec/foportal/
