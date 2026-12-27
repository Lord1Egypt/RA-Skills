---
name: in-passport-apply
description: Guide a new passport application: fill the form, upload documents and book a PSK slot (fresh passport, passport apply, Passport Seva, Tatkal).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "🛂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["pilgrims", "salaried", "students"],
        "evidence": "https://www.passportindia.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Apply for a new passport

## When to use

- "passport banwana hai"
- "fresh passport documents list"
- "Naya passport ka form kaise bhare?"

## What you need

The user's Passport Seva login (they log in themselves), the applicant's details as on their documents, and which documents they hold.
Ask whether the passport is for an adult or a child, and whether they want normal or Tatkal.

## Steps

1. Open https://www.passportindia.gov.in in the OpenClaw browser and ask the user to register or log in. Ask them to type the password and any OTP.
2. Choose 'Apply for Fresh Passport' (or the nearest matching label) and fill each field from the user's documents. Show the user each section before moving on.
3. Upload only the documents the user approves. Use the portal's document advisor or the linked official page to confirm the list for the user's case.
4. Pay and book the appointment only after approval. Read back the fee, scheme (normal or Tatkal) and the PSK, date and time shown on the screen.
5. Save the application reference number (ARN) and the appointment receipt, and tell the user to carry the original documents to the appointment.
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
