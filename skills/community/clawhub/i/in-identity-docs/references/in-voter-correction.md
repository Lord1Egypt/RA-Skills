---
name: in-voter-correction
description: Correct name, age, photo or address on a voter ID with Form 8 on the ECI portal (voter ID correction, Form 8, EPIC correction).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "✏️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrants", "women"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Correct voter ID details (Form 8)

## When to use

- "voter id me naam galat"
- "Form 8 se voter card me photo badalni hai"
- "Voter ID me umar sahi karni hai"

## What you need

The voter ID (EPIC) number, what is wrong, the correct value, and a document proving it (for example a school certificate or ID).
The user will need to log in with mobile number and OTP.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in.
2. Open Form 8 and choose the correction option, not the shifting option.
3. Enter the EPIC number and the corrected field. Upload the document the user approves and read the accepted list from the page.
4. Read back the old and new value and submit only after approval.
5. Save the reference number and tell the user to track it with `in-voter-status-track`.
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
