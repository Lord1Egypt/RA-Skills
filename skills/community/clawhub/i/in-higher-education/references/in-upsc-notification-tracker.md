---
name: in-upsc-notification-tracker
description: Track UPSC CSE, ESE, CDS, NDA and CAPF notices, last dates and age and attempt rules from upsc.gov.in (UPSC notification, CSE 2027).
homepage: https://upsc.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["aspirants", "students"],
        "evidence": "https://upsc.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# UPSC and exam notification alerts

## When to use

- "UPSC CSE 2027 notification kab aayega?"
- "Mere attempts kitne bache hain?"
- "When is the last date for NDA?"

## What you need

The exam the user wants and, for eligibility, date of birth, category and attempts used.

## Steps

1. Open https://upsc.gov.in/ and go to the examinations pages, then the exam calendar and the latest notices.
2. Find the exam asked. Read: notification date, last date to apply, exam date, vacancies, and age and attempt rules. Quote them exactly.
3. If the notification is not yet out, give the tentative date from the official exam calendar and say it is tentative.
4. For eligibility, compute age from the notification's cut-off date, or use `in-upsc-eligibility-calculator`.
5. Tell the user to apply only on the official UPSC portal and to beware of look-alike sites.
6. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
First line: the exam, whether the notice is out, and the last date. Then eligibility in a line. End with the next action.

## Sources

https://upsc.gov.in/
