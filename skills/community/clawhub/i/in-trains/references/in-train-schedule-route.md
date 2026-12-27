---
name: in-train-schedule-route
description: Show the stops, halts and timings of a train by number or name using NTES (train schedule, route, kahan kahan rukti hai, halt).
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "rural"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Train schedule and route

## When to use

- "12951 kahan kahan rukti hai?"
- "Show the stops of Rajdhani Express"
- "Is train me Kota par kitni der rukti hai?"

## What you need

The train number or name, and optionally the station the user cares about.

## Steps

1. Open the NTES site at https://enquiry.indianrail.gov.in/ntes/ and use the train schedule option. This is a read-only look at a public page; no login is used.
2. Enter the train number or name. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
3. Read each stop in order: station name and code, arrival, departure, halt time, day of journey and distance.
4. If the user asked about a station, answer for it first and then offer the full list.
5. Mention that times can change in a new timetable; to check a date, offer `in-train-running-status`. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. The asked station first, then the stop list in short lines.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
