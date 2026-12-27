---
name: in-voter-booth-find
description: Find your polling station, BLO name and contact on the ECI portal (polling booth, BLO, matdan kendra, voter slip).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "📍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en", "ta"],
        "users": ["voters"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Find polling booth and BLO

## When to use

- "mera polling booth kahan hai"
- "Who is my BLO?"
- "Mazhaiyil enga vote podanum? polling booth"

## What you need

The user's voter ID (EPIC) number, or name, age, state, district and relative's name.
If the user sends a voter slip or card, read the number from it.

## Steps

1. Open https://electoralsearch.eci.gov.in in the OpenClaw browser, search by EPIC number or by details.
2. If a captcha appears, ask the user to type it.
3. From the result read the part number, serial number and polling station. Open the polling station or BLO details link if shown, on https://voters.eci.gov.in or the result page.
4. Give the BLO name and contact only as the page shows them. If they are not shown, say so.
5. If the voter is not found, offer `in-voter-search-name`.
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
