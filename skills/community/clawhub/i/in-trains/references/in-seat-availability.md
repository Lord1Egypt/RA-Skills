---
name: in-seat-availability
description: Check seat or berth availability for a train, date, class and quota on IRCTC (seat availability, SL, 3A, waitlist, train search).
homepage: https://www.irctc.co.in/nget/train-search
metadata:
  {
    "openclaw": { "emoji": "💺", "requires": { "config": ["browser.enabled"] } },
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

# Seat availability

## When to use

- "Howrah Mumbai 25 Dec SL mein seat hai?"
- "Is there a 3A seat on 12301 next Friday?"
- "Kal ki train me seat available hai kya?"

## What you need

From and to stations, date, train (or all trains), class and quota. Ask for any that are missing.

## Steps

1. Open https://www.irctc.co.in/nget/train-search in the user's browser. If it asks for sign-in for this query, ask the user to log in themselves.
2. Enter From, To and date, pick the quota, and search. Open the availability for the class asked.
3. Read each date's status: AVAILABLE with count, RAC, or WL with number, and note that it is a live reading that can change.
4. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
5. Do not click Book Now or continue to passenger details. If the user wants to book, tell them to do it themselves, or ask for approval as below.
6. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Best option first (train, class, status), then alternatives.

## Sources

https://www.irctc.co.in/nget/train-search
https://www.irctc.co.in
