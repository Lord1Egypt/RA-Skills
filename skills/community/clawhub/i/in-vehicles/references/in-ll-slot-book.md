---
name: in-ll-slot-book
description: Check slot availability and book a learner or driving licence test at your RTO on Sarathi (DL test slot, LL slot, RTO appointment).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "women"],
        "evidence": "https://saiindia.gov.in/webroot/uploads/download_audit_report/2025/Report-No.-8-of-2025_PA-on-RTO_UK_English_23-12-2025-signed-069b034a052dc00.75012488.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Book learner or DL test slot

## When to use

- "DL test slot book karna hai"
- "driving test slot nahi mil raha"
- ""Driving test slot nahi mil raha, kya karun?""

## What you need

The application number, date of birth, the state and RTO, and the test type (LL or DL). The user logs in to Sarathi.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/, choose the state and go to the slot booking page for LL test or DL test.
2. Ask for the application number and date of birth. Enter them and read the available dates and RTOs.
3. If no slots show, say that slots can be limited at some RTOs, check other dates and nearby RTOs the state allows, and tell the user to check again later. Do not use unofficial agents.
4. Show the user the slot and RTO you propose and wait for the yes before booking.
5. After booking, read the confirmation and tell the user to download it and carry ID proof. Offer a reminder for the day before.
6. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
7. If the page is down or has changed, say so, do not guess, and give the official link for the user to open.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the application number after booking. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: slot date, time and RTO. Then what to carry.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
