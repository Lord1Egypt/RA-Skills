---
name: in-upsc-eligibility-calculator
description: Work out UPSC age limit, number of attempts and category relaxation from the notification (UPSC CSE age limit, attempts, OBC, SC, PwBD).
homepage: https://upsc.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🧮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["aspirants"],
        "evidence": "https://upsc.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# UPSC eligibility and attempts calculator

## When to use

- "OBC ke liye UPSC mein kitne attempts?"
- "How many attempts do I have left for UPSC CSE?"
- "Meri age UPSC ke liye theek hai kya? DOB 12 March 1999"

## What you need

Date of birth, category (General, EWS, OBC, SC, ST), PwBD status, ex-serviceman status if any, attempts already used, and the exam year.

## Steps

1. Open https://upsc.gov.in/ and find the latest Civil Services Examination notification PDF.
2. Read in it the age limit, the cut-off date for age, the maximum number of attempts and the relaxations by category. Quote them. Do not use numbers from memory.
3. Compute the age on the cut-off date from the date of birth. Show the working.
4. Apply the category relaxation and attempt rule from the notification. Count attempts as the notification defines them and say what counts as an attempt.
5. Show the result: eligible, not eligible or needs a check, with the clause you used.
6. If the notification for the year is not out, use the latest one and say it may change.
7. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
First line: eligible or not, and the attempts left. Then the working in two or three lines. Tell the user to confirm against the notification.

## Sources

https://upsc.gov.in/
