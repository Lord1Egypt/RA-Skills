---
name: in-scholarship-sje
description: Check state scholarship status for SC, ST, OBC and minority students on the Rajasthan SJE portal (scholarship kab aayegi, SJE, post matric)
homepage: https://sje.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🎒", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://sje.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# SJE scholarship status

## When to use

- "meri scholarship kab aayegi?"
- "SJE scholarship ka status batao"
- "Why is my scholarship application pending?"

## What you need

The student's application number or SSO ID, and the year of the scholarship.
The user logs in with SSO themselves.

## Steps

1. Open https://sje.rajasthan.gov.in in the OpenClaw browser and ask the user to log in with SSO.
2. Find the scholarship status or application tracking link.
3. Enter the application number or pick the year the user gave. The user types any captcha or OTP.
4. Read the stage (submitted, verified by institute, approved, paid), any objection and the bank status shown.
5. If an objection is shown, give its text and tell the user what to correct and where.
6. Do not state a payment date unless the page shows one.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the student's name, bank account, Aadhaar or application number; show the last four digits only.

## Reply

Answer in the user's language, short.
First line: the stage in one sentence. Then any objection and the next action.

## Sources

https://sje.rajasthan.gov.in
