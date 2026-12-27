---
name: in-voter-search-name
description: Find your name in the electoral roll, including after the Special Intensive Revision, with part, serial number and polling station (voter list).
homepage: https://electoralsearch.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "bn"],
        "users": ["voters", "migrants"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Find name in electoral roll

## When to use

- "voter list me naam hai?"
- "Check my name in the electoral roll"
- "Voter pattiyalil peyar irukka?"

## What you need

The user's voter ID (EPIC) number, or name, age or date of birth, state, district and relative's name.
If the user sends the old voter card or a notice, read the details from it.

## Steps

1. Open https://electoralsearch.eci.gov.in in the OpenClaw browser and pick the search option (by EPIC number or by details).
2. Enter what the user gave. If a captcha appears, ask the user to type it. There is no open API; use the web page only.
3. Read the result: name, part number, serial number and polling station.
4. If the name is not found, check the spelling and state with the user, and try the other search type. If still missing after a revision, say the name may have been removed.
5. Point to Form 6 on https://voters.eci.gov.in for a missing name and offer `in-voter-register-new`; tell the user to ask the local election office about any deadline.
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

https://electoralsearch.eci.gov.in
https://voters.eci.gov.in
