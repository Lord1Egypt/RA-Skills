---
name: in-voter-download-epic
description: Download the digital voter ID e-EPIC PDF from the ECI portal (e-EPIC download, digital voter card, voter ID PDF).
homepage: https://voters.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "📥", "requires": { "config": ["browser.enabled"] } },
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

# Download e-EPIC

## When to use

- "e-EPIC download"
- "Mera voter card PDF download karna hai"
- "Digital voter ID kaise nikalein?"

## What you need

The user's voter ID (EPIC) or form reference number, and the mobile number linked to the voter record for OTP.
If no mobile is linked, say the page has a KYC step and read what it asks.

## Steps

1. Open https://voters.eci.gov.in in the OpenClaw browser and ask the user to log in.
2. Choose the e-EPIC download option and enter the EPIC or reference number.
3. The page does a KYC and OTP check. Ask the user to type the OTP; the face or eKYC step, if any, is for the user to do.
4. Download the PDF after approval and save it where the user says.
5. If the page says the e-EPIC cannot be downloaded, read the reason as shown and suggest `in-voter-correction` if details need fixing.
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
