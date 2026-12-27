---
name: in-city-bus-brts
description: Find Ahmedabad AMTS, BRTS and Surat or Rajkot city bus information and routes (AMTS, BRTS, Janmarg, city bus route, Surat bus)
homepage: https://www.suratmunicipal.gov.in
metadata:
  {"openclaw": {"emoji": "🚌", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["commuters", "students"], "evidence": "https://ahmedabadbrts.org", "checked": "2026-12-19"}}
---

# City bus and BRTS info

## When to use

- "AMTS route Maninagar thi Thaltej"
- "Ahmedabad BRTS ka route batao"
- "Which city bus goes from Surat station to Adajan?"

## What you need

The city, the start and the end place, and the time of travel if known.

## Steps

1. Pick the city. For Ahmedabad BRTS use https://ahmedabadbrts.org. For Surat use https://www.suratmunicipal.gov.in. No public data feed was confirmed, so use the browser only.
2. Open the site in the OpenClaw browser and look for the route list, route finder or timetable.
3. Find the routes that cover the start and the end place. Read the route number, main stops and any timing the page shows.
4. If no direct route is listed, offer one change point from the routes you read, and say it is a suggestion to be checked.
5. If the page has no route info for the city, say so. For AMTS and Rajkot, say you could not confirm an official page here and ask the user to check the city corporation site or the bus stop board.
6. Do not quote fares or frequency from memory. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's home or work address after the answer.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://ahmedabadbrts.org
https://www.suratmunicipal.gov.in
