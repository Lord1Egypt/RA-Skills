---
name: in-platform-number
description: Find the platform a train arrives at or leaves from at a station using NTES (platform number, kis platform, platform no, station board).
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "🚉", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families", "low-literacy"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=1703201",
        "checked": "2026-12-19",
      },
  }
---

# Platform number of a train

## When to use

- "Kanpur me 12559 kis platform par aayegi?"
- "What platform will train 12301 come on at Howrah?"
- "Is train ka platform number batao"

## What you need

The train number (or name) and the station. Ask for the station if missing. Platform is usually known only close to arrival.

## Steps

1. Open the NTES station board at https://enquiry.indianrail.gov.in/ntes/ in the browser. This is a read-only look at a public page; no login is used.
2. Choose the station board / station search option, enter the station name or code, and read the row for the train: scheduled and expected arrival, departure and platform.
3. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
4. If the platform column is empty or says not available, say the platform is not announced yet and suggest checking again 30 to 60 minutes before arrival and the station display boards.
5. Platforms can change at short notice; tell the user to confirm on the station announcement. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Give the platform first, then expected time and a note that it can change.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=1703201
