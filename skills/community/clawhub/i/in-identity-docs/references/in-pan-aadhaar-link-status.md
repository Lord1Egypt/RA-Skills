---
name: in-pan-aadhaar-link-status
description: Check whether the user's PAN is linked to Aadhaar and operative using the income tax portal's Link Aadhaar Status page (PAN inoperative, link status).
homepage: https://eportal.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["investors", "salaried", "small traders"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PAN-Aadhaar link status

## When to use

- "PAN Aadhaar link hai ya nahi?"
- "मेरा पैन इनऑपरेटिव हो गया क्या?"
- "Is my PAN linked to Aadhaar?"

## What you need

The user's PAN and Aadhaar number. No login is needed, but the page asks for a captcha, which the user types.

## Steps

1. Open https://eportal.incometax.gov.in/iec/foportal/ in the OpenClaw browser and find the 'Link Aadhaar Status' quick link on the home page. There is no API; the deep link has returned errors, so use the home page link.
2. Enter the PAN and Aadhaar number as the user gave them.
3. The page asks for a captcha. Ask the user to type it or to read it from the screen to you; do not try to solve it yourself.
4. Read the message shown (for example linked, not linked, or in process) and quote it as shown.
5. If the page is down, shows an error or looks different, tell the user, give the link, and ask them to try again later.
6. If not linked, offer `in-pan-aadhaar-link`. If it says 'inoperative', use the portal's wording and point to the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the status exactly as the portal says. Then the next action.

## Sources

https://www.incometax.gov.in
https://eportal.incometax.gov.in/iec/foportal/
