---
name: in-pf-multiple-uan
description: Detect multiple UANs held by one person and guide merging them into one (do UAN, multiple UAN, UAN merge, PF account merge).
homepage: https://unifiedportal-mem.epfindia.gov.in/memberinterface/
metadata:
  {
    "openclaw": {
      "emoji": "🔀",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "employment-labour",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2136592",
      "checked": "2026-12-19"
    }
  }
---

# Merge multiple UANs

## When to use

- "mere paas 2 UAN hai"
- "Do UAN ko ek kaise kare"
- "I got a new UAN at my new job, what now?"

## What you need

Both UAN numbers if the user has them, or old passbook and offer letters. The user's login for the member portal.

## Steps

1. Ask how many UANs the user thinks they have and the employers for each. Use the old payslips or messages the user sends to find them.
2. Open https://unifiedportal-mem.epfindia.gov.in/memberinterface/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
3. Log in with the current UAN. Check the KYC details and the service history; read the page for old member IDs.
4. The usual fix is the One Member One EPF Account (Transfer) request to move the old account into the current UAN; use `in-pf-transfer` for that.
5. If the old UAN is linked to different KYC or cannot be found, use the grievance route at https://epfigms.gov.in/ through `in-pf-grievance-draft`; that site did not respond when last checked.
6. Never create another UAN. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN numbers only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Say whether duplicate UANs were found, then the fix route.

## Sources

https://unifiedportal-mem.epfindia.gov.in/memberinterface/
https://epfigms.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
