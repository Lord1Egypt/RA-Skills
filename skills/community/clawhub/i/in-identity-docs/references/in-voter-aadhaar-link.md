---
name: in-voter-aadhaar-link
description: Link a voter ID with Aadhaar using Form 6B on the ECI portal (voter ID Aadhaar link, EPIC, Form 6B, NVSP).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["voters"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Link voter ID with Aadhaar

## When to use

- "voter id aadhaar link"
- "Mera voter card Aadhaar se link karna hai"
- "Form 6B kaise bharein?"

## What you need

The user's voter ID (EPIC) number, the Aadhaar number (typed by the user), and the mobile number for OTP.
Say that linking is voluntary and the user decides.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in with mobile number and OTP.
2. Find Form 6B (Aadhaar number submission) in the forms list.
3. Enter the EPIC number, state and the Aadhaar number the user types. Check the name that appears matches the user.
4. Read back the form and submit only after approval.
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
