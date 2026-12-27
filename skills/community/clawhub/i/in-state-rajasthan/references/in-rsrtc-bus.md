---
name: in-rsrtc-bus
description: Search RSRTC bus routes, fares and concessions on the Rajasthan roadways portal (RSRTC, Rajasthan roadways, bus ticket, Jaipur to Udaipur)
homepage: https://rsrtconline.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚌", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["commuters", "elders", "students"],
        "evidence": "https://rsrtconline.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# RSRTC bus routes, fares and concessions

## When to use

- "Jaipur se Udaipur bus kitne baje hai?"
- "RSRTC me senior citizen ko kitni chhoot milti hai?"
- "Show buses from Ajmer to Kota tomorrow"

## What you need

The from and to towns, the date, and the number of passengers.
For a concession, ask the passenger type (senior citizen, student, other).

## Steps

1. Open https://rsrtconline.rajasthan.gov.in in the OpenClaw browser.
2. Enter the from and to towns and the date in the search form. Pick the town names from the list shown.
3. Read the results: service type, departure and arrival time, fare and seats available.
4. For concessions, find the concession or fare information on the page and quote it as printed; do not give a percentage unless printed.
5. To book, the user logs in and types any captcha or OTP; the user pays only on the official payment page.
6. Stop at the passenger and fare review page.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep passenger names, phone numbers or ID numbers after the answer.

## Reply

Answer in the user's language, short.
First line: the best match with time and fare. Then two alternatives and the next step.

## Sources

https://rsrtconline.rajasthan.gov.in
