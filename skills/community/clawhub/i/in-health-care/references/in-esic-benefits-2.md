---
name: in-esic-benefits-2
description: Check ESIC insured person details, the IP number, the dispensary and medical claim status after the user logs in (ESIC, IP number, dispensary, ilaj).
homepage: https://esic.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🩺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["workers"],
        "evidence": "https://esic.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# ESIC medical benefits

## When to use

- "ESIC card se ilaj kahan ho sakta hai"
- "Mera ESIC IP number aur dispensary batao"
- "Check my ESIC medical benefit status"

## What you need

The user's ESIC IP number or registered mobile number, and the user to log in on the portal themselves.

## Steps

1. Open https://esic.gov.in/ in the OpenClaw browser and go to the insured person login or benefits section.
2. Let the user enter the IP number or mobile and the login details. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
3. After login, read the screen for: IP number (show last four digits only), employer, the assigned dispensary or hospital, and benefit or claim entries with status.
4. To find where treatment is possible, read the dispensary or empanelled hospital details the portal shows. If the portal does not list them, say so and ask the user to check at the dispensary.
5. Only read and explain. Do not file or change anything; if the user wants a form submitted, follow the Approval section.
6. If the portal is down or the page looks different, give the link and say to try later or ask the employer or the nearest ESIC branch office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the assigned dispensary and benefit status first, then the next step. Do not state benefit amounts unless the page shows them.

## Sources

https://esic.gov.in/
