---
name: in-train-running-status
description: Say where a train is now and how late it is at the user's station using NTES live status (running status, train kahan hai, late, delay).
homepage: https://enquiry.indianrail.gov.in/mntes/
metadata:
  {
    "openclaw": { "emoji": "📍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "families-picking-up-passengers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=1703201",
        "checked": "2026-12-19",
      },
  }
---

# Train running status

## When to use

- "12301 abhi kahan hai?"
- "Rajdhani kitni late hai?"
- "Where is train 12951 now?"

## What you need

The train number (or name) and the user's station. If it is a train that started a day earlier, ask for the start date.

## Steps

1. Open https://enquiry.indianrail.gov.in/mntes/ in the browser. This is a read-only look at a public page; no login is used.
2. Enter the train number and choose the start date. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
3. Read: last station crossed and time, current delay in minutes, and the expected arrival at the user's station.
4. If the train has not started or was cancelled or diverted, say what the page shows.
5. Say that the data can lag by a few minutes. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it. No official API exists; do not use unofficial scrapers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Where it is and the delay first, then expected time at the user's station.

## Sources

https://enquiry.indianrail.gov.in/mntes/
https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=1703201
