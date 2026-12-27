---
name: in-dl-suspension-status
description: Check whether a driving licence shows as suspended or revoked on Sarathi and explain what the status means (DL suspended, licence cancel, challan).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "⛔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers"],
        "evidence": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "checked": "2026-12-19",
      },
  }
---

# Is my DL suspended

## When to use

- "mera licence suspend to nahi hai"
- "DL suspended because of challan"
- "Is my driving licence valid or cancelled?"

## What you need

DL number, date of birth and state.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser, select the state, and find the DL details service. Enter the DL number and date of birth. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Read the status and any suspension, revocation or disqualification dates shown.
3. Explain only what the page shows. The rules for suspension under the Motor Vehicles (Amendment) Act 2019 were not confirmed here; do not quote durations or points. Point to the issuing RTO for the reason and the way to restore the licence.
4. If the status is clear but the user has pending challans, offer `in-challan-check`.
5. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: the status as shown (valid, suspended, revoked). Then dates, and the next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
