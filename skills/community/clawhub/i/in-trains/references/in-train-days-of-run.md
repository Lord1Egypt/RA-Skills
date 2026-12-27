---
name: in-train-days-of-run
description: Tell which weekdays a train runs and its next running date using NTES (train running days, kis din chalti hai, daily train).
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Days a train runs

## When to use

- "ye train kis kis din chalti hai?"
- "Which days does 12951 run?"
- "Kya yeh train kal chalegi?"

## What you need

The train number or name, and the date if the user asks about one day.

## Steps

1. Open the NTES site at https://enquiry.indianrail.gov.in/ntes/ and use the train schedule or timetable option. This is a read-only look at a public page; no login is used.
2. Enter the train number or name. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
3. Read the days-of-run row (Mon to Sun, or daily). If the user gave a date, say whether the train runs that weekday.
4. Note that special cancellations, diversions and festival changes may not show; for a specific date, tell the user to confirm on the NTES running status page.
5. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it. No official API exists; do not use unofficial scrapers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Days first (or yes/no for the date asked), then the caveat.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
