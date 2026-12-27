---
name: in-passport-renew
description: Reissue or renew a passport on expiry or when pages are full (passport renewal, passport renew, reissue, ECNR, pages full).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔄", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["nris", "salaried"],
        "evidence": "https://www.passportindia.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Renew passport

## When to use

- "passport renew karna hai"
- "My passport expires next month, how to renew?"
- "Passport ke pages full ho gaye"

## What you need

The user's Passport Seva login (they log in themselves), the old passport details, and the reason (expiry, pages full, damage).
Ask whether they want normal or Tatkal.

## Steps

1. Open https://www.passportindia.gov.in in the OpenClaw browser and ask the user to log in.
2. Choose the option for re-issue of passport and fill the form from the old passport. Show the user each section before moving on.
3. Confirm the documents listed on the page with the user and upload only the ones they approve.
4. Book the appointment as in `in-passport-appointment`. Read back the fee, scheme and slot shown on the screen before paying.
5. Save the ARN and appointment receipt. Tell the user to carry the old passport and originals to the PSK.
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
