---
name: in-health-complaint
description: Draft a hospital overcharge, negligence or Ayushman card claim complaint to the state, NMC or consumer commission (PM-JAY, 14555, hospital bill)
homepage: https://www.nmc.org.in/
metadata:
  {
    "openclaw": {
      "emoji": "🏥",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "civic-complaints",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "families",
        "patients"
      ],
      "evidence": "https://pmjay.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Hospital overcharge or negligence complaint

## When to use

- "Hospital ne zyada bill banaya"
- "Ayushman card claim rejected hua"
- "Complaint about medical negligence"

## What you need

The hospital name and city, the bills and discharge summary, dates, what went wrong, and for Ayushman the card or beneficiary details.

## Steps

1. Ask what happened: overcharging, a refused cashless treatment, a rejected claim or suspected negligence. Collect the hospital, dates, bills and papers.
2. For Ayushman Bharat PM-JAY, open https://pmjay.gov.in/ in the browser and use the grievance section; the helpline listed is 14555. Enter the beneficiary and hospital details and what was refused.
3. For a professional conduct complaint about a doctor, tell the user to see the National Medical Commission page https://www.nmc.org.in/ and the state medical council for the process.
4. For a money or service claim, offer a consumer case; use `in-edaakhil-fee` and `in-edaakhil-file`.
5. Draft the complaint with facts in date order and the relief asked. Show it first.
6. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
7. Read out any grievance number shown.
8. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: where the complaint goes. Then the draft or grievance number and the next step. This is not medical or legal advice.

## Sources

https://pmjay.gov.in/
https://www.nmc.org.in/
https://e-jagriti.gov.in/
