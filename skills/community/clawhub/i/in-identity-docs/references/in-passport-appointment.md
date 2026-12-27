---
name: in-passport-appointment
description: Book or reschedule a Passport Seva Kendra appointment and find the nearest PSK or POPSK (passport appointment, PSK, POPSK, reschedule).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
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

# Book/reschedule PSK appointment

## When to use

- "passport appointment reschedule"
- "Mere paas ke passport kendra ka slot dikhao"
- "Passport appointment ki date badalni hai"

## What you need

The user's Passport Seva login and the application reference number (ARN) or file number.
Ask whether they want to book a new slot, reschedule, or only find the nearest centre.

## Steps

1. Open https://www.passportindia.gov.in in the OpenClaw browser and ask the user to log in.
2. For a new slot or a change, open the saved or submitted applications list, pick the application and choose the appointment option (book, reschedule).
3. Read the available PSK, dates and times back to the user and let them pick. Read the fee or rescheduling limits the page states; do not quote them from memory.
4. For the nearest centre, use the portal's PSK locator or search by city. A deep link /AppOnlineProject/locatePsk returned 404 when this skill was written, so find the page by menu.
5. After confirmation, save the new appointment receipt and tell the user the date, time and centre.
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
