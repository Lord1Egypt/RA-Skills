---
name: in-pmjay-package-check
description: Explain whether Ayushman Bharat PM-JAY covers a procedure like hernia or knee replacement and its package (Ayushman package, HBP rate, free operation).
homepage: https://pmjay.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🩺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["poor families"],
        "evidence": "https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/",
        "checked": "2026-12-19",
      },
  }
---

# Is my procedure covered by PM-JAY

## When to use

- "Ayushman me hernia operation free hai?"
- "Is knee replacement covered under Ayushman Bharat?"
- "Ayushman ke package ki list dikhao"

## What you need

The procedure or treatment name, and the state.
Ask for the doctor's written diagnosis if the user has it; coverage depends on the exact procedure.

## Steps

1. Open https://pmjay.gov.in/ in the OpenClaw browser and find the Health Benefit Package (HBP) list or document. This page was not verified from our checker network.
2. Search the list for the procedure name and its speciality. Note the package name, code and rate if shown.
3. If the list is a PDF or spreadsheet, search it for the procedure and nearby synonyms. If you find nothing, say that plainly.
4. Say that state schemes may add or change packages, and that private hospitals need pre-authorisation before cashless care.
5. If the site does not load, say so and give the link for the user to open. Do not quote a rate from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep medical details or reports after the chat unless the user asks.

## Reply

Reply in the user's language, short, with the key fact first.
First line: covered, not found, or unclear.
Then the package name and rate only if read from the official list.
End with: confirm with the hospital's Ayushman help desk.

## Sources

https://pmjay.gov.in/
https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/
