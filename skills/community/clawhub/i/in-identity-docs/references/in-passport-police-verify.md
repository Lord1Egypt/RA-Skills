---
name: in-passport-police-verify
description: Explain passport police verification, check its stage and know who to follow up with (police verification, mPassport Police, PCC).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "👮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["applicants"],
        "evidence": "https://www.passportindia.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Police verification status

## When to use

- "passport police verification kab"
- "Meri police verification pending hai"
- "Passport police verification ka status kaise dekhein?"

## What you need

The application reference number or file number, the state and district, and what the application tracker shows.
If the user sends a notice or SMS, read it.

## Steps

1. Open https://www.passportindia.gov.in in the OpenClaw browser, ask the user to log in or use the track application page, and read the current status of the application.
2. If the status says police verification is pending, explain that the local police station or district police does the check and the date is set by them.
3. Many states use their own police portal, and the mPassport Police app is used by police. Neither was verified when this skill was written; tell the user to check the official passport portal and their state police website for the link.
4. Tell the user what to keep ready for the visit or call: the application receipt, address proof and ID, as listed in their appointment receipt.
5. Do not call or message the police. If the status does not move for long, point the user to the grievance or contact page on https://www.passportindia.gov.in.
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
