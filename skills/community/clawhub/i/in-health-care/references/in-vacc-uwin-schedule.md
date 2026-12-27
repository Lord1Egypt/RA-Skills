---
name: in-vacc-uwin-schedule
description: Show a child's immunisation schedule from U-WIN and set vaccine reminders (bachche ka tika, UIP schedule, vaccination due dates, baby vaccine).
homepage: https://uwin.mohfw.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "rural", "women"],
        "evidence": "https://uwin.mohfw.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Child vaccination schedule and reminders

## When to use

- "bachche ka tika kab lagega"
- "What vaccines are due for my 6 month old?"
- "Baby ke tike ki yaad dilana"

## What you need

The child's date of birth and the registered mobile number for U-WIN.
The user logs in themselves.

## Steps

1. Open https://uwin.mohfw.gov.in/ in the OpenClaw browser and ask the user to log in with the mobile number and type the OTP and captcha.
2. Open the child's record and read: vaccines done with dates, and vaccines due with due dates.
3. If the child is not found, ask the user to check the number or ask the health worker or the centre to register the child.
4. Offer a reminder for each due date, a day before. Create them only after the user says yes.
5. Do not state a schedule from memory; use what the portal shows. If the portal is down, link the page and say to check it or ask the ANM or health centre.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first.
First line: next vaccine due and its date.
Then the list of done and pending ones, and the reminder offer.

## Sources

https://uwin.mohfw.gov.in/
