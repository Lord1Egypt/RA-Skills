---
name: in-voter-status-track
description: Track a voter ID Form 6 or Form 8 application by reference number on the ECI portal (voter application status, reference number).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "📊", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["applicants"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Track Form 6/8 status

## When to use

- "voter application status"
- "Mere Form 6 ka status kya hai?"
- "Voter ID kab aayega, application track karo"

## What you need

The application reference number, and the mobile number if the page asks for it.
If the user sends an SMS or screenshot, read the number from it.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and find the track application status option.
2. Enter the reference number the user gives and the other fields the page asks for.
3. If a captcha appears, ask the user to type it.
4. Read the status as shown, with date. Do not guess when the card will be ready.
5. If the status is rejected, read the reason as shown and say which form can fix it, for example `in-voter-correction`.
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

https://voters.eci.gov.in
