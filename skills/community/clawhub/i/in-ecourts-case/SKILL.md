---
name: in-ecourts-case
description: Look up eCourts case status and next hearing date by CNR number (CNR, case status, next date, tareekh, court case)
homepage: https://ecourts.gov.in/ecourts_home/
metadata:
  {
    "openclaw": {
      "emoji": "⚖️",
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
        "litigants"
      ],
      "evidence": "https://njdg.ecourts.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Check court case status

## When to use

- "Mere case ki next date kya hai"
- "CNR number se status batao"
- "Check my court case status"

## What you need

The CNR number (16 characters), or the court, case type, number and year. The user types the captcha.

## Steps

1. Open https://ecourts.gov.in/ecourts_home/ in the browser and go to the case status search, which uses the services.ecourts.gov.in site.
2. Search by CNR number if the user has it; otherwise by court, case type, case number and year.
3. A captcha is required. Ask the user to type it themselves or send it in chat for this one use. There is no open API, so do not try to bypass the captcha.
4. Read: case title, stage, last hearing, next hearing date, court and judge, and any order linked.
5. For overall statistics only, the public NJDG page is https://njdg.ecourts.gov.in/ ; it does not show an individual case's private details.
6. Offer a reminder before the next date.
7. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the next hearing date and court. Then the stage and any order, then the offer of a reminder. Say that this is not legal advice and to ask the lawyer for decisions.

## Sources

https://ecourts.gov.in/ecourts_home/
https://njdg.ecourts.gov.in/
