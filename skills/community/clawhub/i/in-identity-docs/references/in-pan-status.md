---
name: in-pan-status
description: Track a PAN card application status with the acknowledgement number (PAN application status, NSDL, acknowledgement number).
homepage: https://tin.tin.nsdl.com/pantan/StatusTrack.html
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["applicants"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Track PAN application

## When to use

- "PAN application status 12345"
- "Mera PAN card abhi tak nahi aaya, status batao"
- "PAN ka acknowledgement number se status dekho"

## What you need

The acknowledgement number from the PAN application receipt (SMS, email or PDF).
If the user has only the receipt as a photo, read the number from it and confirm it with the user.

## Steps

1. Open https://tin.tin.nsdl.com/pantan/StatusTrack.html in the OpenClaw browser. This link could not be verified when the skill was written; if it does not load, open https://www.incometax.gov.in and look for the PAN status or services links instead.
2. Choose the PAN application type that matches the receipt, enter the acknowledgement number and the other fields the page asks for.
3. The page shows a captcha. Ask the user to type it.
4. Read the status text exactly as shown, with the date if given. Do not guess when the card will arrive.
5. If no record is found, check the number digit by digit with the user, then say to check the linked official page or the application receipt.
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

https://tin.tin.nsdl.com/pantan/StatusTrack.html
https://www.incometax.gov.in
