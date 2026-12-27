---
name: in-cghs-card
description: Get CGHS card, wellness centre, referral and reimbursement help for central government staff and pensioners (CGHS card, CGHS dispensary)
homepage: https://cghs.mohfw.gov.in/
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
      "area": "health-care",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "govt-employees",
        "pensioners"
      ],
      "evidence": "https://cghs.mohfw.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# CGHS beneficiary help

## When to use

- "CGHS card ke liye apply kaise karein"
- "CGHS wellness centre kahan hai"
- "CGHS reimbursement claim steps"

## What you need

The user's CGHS beneficiary ID and city if they need a wellness centre; the user logs in themselves.

## Steps

1. Open https://cghs.mohfw.gov.in/ in the OpenClaw browser.
2. For a card: read the page for the application route for serving staff or pensioners and list the documents it names.
3. For wellness centres or empanelled hospitals: use the page's search by city and read what it shows.
4. For login pages: the user types the beneficiary ID, password, OTP and captcha.
5. Read the service the user asked for (card status, referral, claim) and report it.
6. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep CGHS IDs, Aadhaar, PAN or bank numbers.
Show only the last four digits.

## Reply

Answer in the user's language, short.
Answer the question first (status or the next form), then the document list.

## Sources

https://cghs.mohfw.gov.in/
