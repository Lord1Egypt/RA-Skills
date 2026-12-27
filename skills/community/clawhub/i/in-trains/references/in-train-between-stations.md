---
name: in-train-between-stations
description: List trains between two stations with timings and classes using NTES (trains between stations, train search, Patna to Delhi trains).
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "🔀", "requires": { "config": ["browser.enabled"] } },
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

# Trains between stations

## When to use

- "Patna se Delhi ki trains"
- "trains from Pune to Nagpur tomorrow"
- "Mumbai se Lucknow kaun si train jati hai?"

## What you need

From station, to station and date. Ask for any that are missing.

## Steps

1. Open the NTES site at https://enquiry.indianrail.gov.in/ntes/ and use the trains between stations option. This is a read-only look at a public page; no login is used.
2. Enter the from and to stations (names or codes) and the date. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
3. Read for each train: number, name, departure and arrival time, running days and classes. Sort by departure time.
4. Show the five or six best fits and offer to list the rest. For seats, offer `in-seat-availability`.
5. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it. No official API exists; do not use unofficial scrapers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Table of trains with number, name, times, classes; best fit first.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
