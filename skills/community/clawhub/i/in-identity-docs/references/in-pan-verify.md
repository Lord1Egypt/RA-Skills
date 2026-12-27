---
name: in-pan-verify
description: Check whether a PAN is valid and matches a name, for employers and shops (verify PAN, PAN validity, PAN name match, Verify Your PAN).
homepage: https://eportal.incometax.gov.in
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["employers", "shopkeepers"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Verify a PAN

## When to use

- "is this PAN valid"
- "Is PAN ko verify karo, naam match karta hai?"
- "Naye employee ka PAN check karna hai"

## What you need

The PAN, the full name as on the PAN, and the date of birth or incorporation date if the page asks.
Only verify a PAN the person has given the user for a lawful reason such as payroll or invoicing.

## Steps

1. Open https://eportal.incometax.gov.in in the OpenClaw browser and use the 'Verify Your PAN' service without logging in, if the page allows it.
2. Enter the PAN, full name and date the page asks for, exactly as the user gives them.
3. The page shows a captcha. Ask the user to type it. If an OTP to a mobile number is asked, ask the user to type it.
4. Read the result as shown, for example valid or not valid, and whether the details matched. Do not add your own conclusion.
5. For bulk or API checks, say the bulk route is for registered partners only and point to the Income Tax portal.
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

https://www.incometax.gov.in
https://eportal.incometax.gov.in
