---
name: in-vacc-uwin-certificate
description: Download a vaccination certificate from U-WIN or CoWIN with the user's own OTP login (vaccine certificate, COVID certificate, tika praman patra).
homepage: https://www.cowin.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📄", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students", "travellers"],
        "evidence": "https://uwin.mohfw.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Download a vaccination certificate

## When to use

- "vaccine certificate chahiye"
- "Download my COVID vaccine certificate"
- "Bachche ka vaccination certificate U-WIN se nikalo"

## What you need

The mobile number registered for the vaccination, and the person's name.
Ask which portal: CoWIN for COVID vaccine, U-WIN for other vaccines. If unsure, try U-WIN first.

## Steps

1. Open https://uwin.mohfw.gov.in/ (or https://www.cowin.gov.in/ for COVID) in the OpenClaw browser.
2. Ask the user to enter the registered mobile number and type the OTP and captcha themselves.
3. Open the beneficiary or certificate section, select the right person, and choose to download the certificate.
4. Save it in the downloads folder and tell the user the file name. Do not email or upload it anywhere.
5. If no record is found, check the mobile number with the user, and try the other portal once. If both fail, say to visit the vaccination centre.
6. If a portal is down or has changed, say so and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first.
First line: the certificate was downloaded, with the file name, or why not.
Then the next action.

## Sources

https://uwin.mohfw.gov.in/
https://www.cowin.gov.in/
