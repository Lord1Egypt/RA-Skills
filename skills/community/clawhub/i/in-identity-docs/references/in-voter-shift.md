---
name: in-voter-shift
description: Shift your voter ID to a new constituency after moving, using Form 8 (voter id address change, shifting, shehar badal liya).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrants", "students"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Shift constituency after move

## When to use

- "shehar badal liya voter id update"
- "Move my voter registration to my new city"
- "Voter ID me naya address dalna hai"

## What you need

The voter ID (EPIC) number, the new address in full, an address proof, and the mobile number for OTP.
Ask if the move is within the same constituency or to another one.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in.
2. Open Form 8 and choose the shifting of residence option.
3. Enter the EPIC number and the new address. Choose the same-constituency or another-constituency option as the page words it.
4. Upload the address proof the user approves and read back the form.
5. Submit only after approval. Save the reference number and offer `in-voter-status-track`.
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
