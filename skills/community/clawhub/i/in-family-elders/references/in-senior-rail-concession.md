---
name: in-senior-rail-concession
description: Explain the senior rail ticket concession and lower berth, and fill the IRCTC booking form with the user's login (senior citizen, IRCTC, lower berth).
homepage: https://www.irctc.co.in/
metadata:
  {
    "openclaw": {
      "emoji": "🚂",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "family-elders",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "families"
      ],
      "evidence": "https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf",
      "checked": "2026-12-19"
    }
  }
---

# Senior rail ticket concession

## When to use

- "senior citizen ticket mein discount"
- "Dadi ke liye lower berth"
- "What is the senior concession on IRCTC and who gets it?"

## What you need

The user must be signed in on IRCTC in the OpenClaw browser. Ask for the journey, date, class and each passenger's name, age and gender.

## Steps

1. Open https://www.irctc.co.in/ and read the current concession rules on the site. The rules change, so never quote age limits, percentages or quotas from memory; if the page is not reachable, say it could not be verified and ask the user to check the site.
2. Ask the user to sign in themselves. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
3. On the booking form enter the journey details the user gave. Enter each passenger's details exactly as the user states, and set the berth preference to lower if they ask.
4. Show the fare summary and passenger list, then stop for the Approval step below.
5. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep passenger ID numbers.

## Reply

Answer in the user's language. First line: the concession rule as shown on the site, or that it could not be verified. Then the booking status and the next action.

## Sources

https://www.irctc.co.in/
