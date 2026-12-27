---
name: in-voter-register-new
description: Guide Form 6 online registration for a new voter aged 18 and above and track it (voter ID kaise banaye, first time voter, Form 6, EPIC).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗳️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "youth"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Register as a new voter (Form 6)

## When to use

- "voter id kaise banaye"
- "first time voter"
- "Mai 18 saal ka ho gaya, voter card kaise banwau?"

## What you need

The user's date of birth, address proof, a photo and age proof, and a mobile number for OTP.
If the user already has a voter ID, say so and offer `in-voter-search-name` instead.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in with mobile number and OTP.
2. Open Form 6 (new voter registration).
3. Fill state, assembly constituency, name, relative's name, date of birth and address from the documents. Check each with the user.
4. Upload the photo and the documents the user approves. Read the accepted list from the page.
5. Read back the whole form and submit only after approval. Save the reference number and offer `in-voter-status-track`.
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
