---
name: in-university-admission-deadlines
description: Keep a personal calendar of entrance, form and counselling dates by exam from NTA and other official sites (JEE, NEET, CUET, admission deadline).
homepage: https://nta.ac.in/
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "parents"],
        "evidence": "https://nta.ac.in/",
        "checked": "2026-12-19",
      },
  }
---

# University admission deadline calendar

## When to use

- "Meri sab exams ki dates ek jagah dikhao"
- "Make a calendar of CUET and JEE Main dates for me"
- "NEET counselling ki dates kya hain?"

## What you need

The list of exams the student cares about and the year. Ask which ones if the user does not say.

## Steps

1. For each exam, open the official site, starting from https://nta.ac.in/ for NTA exams, and find the latest notice or bulletin.
2. Read: registration start and last date, correction window, admit card, exam dates, result and counselling dates. Quote them exactly.
3. Build one table, sorted by date: exam, event, date, source link. Mark dates not yet announced as "to be announced".
4. Ask before creating reminders. Create them only after the user says yes, one a week before and one a day before each last date.
5. Re-check the pages when the user asks, since dates change; say when each date was read.
6. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
The table first, with the next three dates on top. Then ask whether to set reminders. Say every date comes from the linked notice and should be re-checked.

## Sources

https://nta.ac.in/
