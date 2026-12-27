---
name: in-passport-status
description: Track a passport application with file number and date of birth (passport status, file number, ARN, passport dispatch).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "📍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["applicants"],
        "evidence": "https://www.passportindia.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Track passport application

## When to use

- "passport status file no ..."
- "Mera passport kab aayega?"
- "Passport application ka status check karo"

## What you need

The passport file number (it starts with letters for the PSK) and the applicant's date of birth.
If the user sends the receipt, read the number from it.

## Steps

1. Open https://www.passportindia.gov.in in the OpenClaw browser and find the track application status link. The deep link /AppOnlineProject/statusTracker/trackStatusInpNew returned 404 when this skill was written, so find the page by menu.
2. Choose the application type, enter the file number and date of birth the user gives.
3. If a captcha appears, ask the user to type it.
4. Read the status shown, with date and stage. Do not guess delivery dates; if dispatch is shown, tell the user to watch for the postal tracking number the page may give.
5. If no record is found, check the file number letter by letter with the user. There is no API; the check is web only.
6. If a captcha appears, ask the user to type it. If an OTP is sent, ask the user to type it in the browser or send it in chat for this one use. If the page is down or shows an error, say so, ask the user to try again later, and link the official page. If the page looks different from these steps, tell the user what you see and follow the on-screen labels instead of guessing.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, passport, voter ID (EPIC) or bank account numbers in memory or files; show only the last four digits back.
Do not keep downloaded PDFs, photos or OTPs after the task is done.

## Reply

Answer in the user's language, short.
First line: the key fact (status, result or the next step).
Then the next action for the user, with the official link.

## Sources

https://www.passportindia.gov.in
