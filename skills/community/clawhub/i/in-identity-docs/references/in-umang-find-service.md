---
name: in-umang-find-service
description: Point to the right UMANG service for a government document task, with steps (UMANG app, PF, DigiLocker, Aadhaar, passbook).
homepage: https://web.umang.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧭", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "te"],
        "users": ["everyone"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Find a government service on UMANG

## When to use

- "UMANG pe PF kaise dekhe"
- "Which UMANG service shows my pension?"
- "UMANG me DigiLocker kaise kholein?"

## What you need

What the user wants to do (see PF passbook, get a document, pay a bill) and whether they have a UMANG account.
Tamil or Telugu speakers can ask in their language; answer in it.

## Steps

1. Ask the task in the user's words.
2. Open https://web.umang.gov.in in the OpenClaw browser. The page runs on JavaScript and may be slow to load; wait for it to finish.
3. Use the search box on the page for the task name and read the services it lists. Pick the one from the right department.
4. Tell the user the steps the service page shows. UMANG signs in with a mobile number and OTP: ask the user to type the OTP themselves.
5. If the service is not found or the page will not load, say that, and name the department's own portal if the user knows it. UMANG has no open API for individuals that was verified.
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

https://web.umang.gov.in
