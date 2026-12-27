---
name: in-voter-nri
description: Register as an overseas (NRI) voter with Form 6A on the ECI portal (NRI voter, overseas elector, Form 6A, passport).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["en"],
        "users": ["nris"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# NRI voter registration (Form 6A)

## When to use

- "NRI voter registration"
- "How can I register as an overseas elector?"
- "Form 6A kaise bharein?"

## What you need

The user's passport details, the Indian address where the passport address belongs, a recent photo and passport copy, and a mobile or email for OTP.
The user must be an Indian citizen living abroad; the portal states the full rules.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in or register.
2. Open Form 6A (overseas elector).
3. Fill the fields from the passport: name, date of birth, passport number, and the Indian address. Check each with the user.
4. Upload the documents the user approves, and read the accepted list from the page.
5. Read back the form and submit only after approval. Save the reference number.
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
