---
name: in-metro-ahmedabad-surat
description: Ahmedabad and Surat metro timings, fares and routes from Gujarat Metro Rail (GMRC) (metro timing, metro fare, Ahmedabad metro, Surat metro).
homepage: https://www.gujaratmetrorail.com
metadata:
  {
    "openclaw": { "emoji": "🚇", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["commuters"],
        "evidence": "https://www.gujaratmetrorail.com",
        "checked": "2026-12-19",
      },
  }
---

# Metro info

## When to use

- "metro timing Ahmedabad"
- "Ahmedabad metro ka fare kitna hai?"
- "Surat metro ka route kya hai?"

## What you need

The city, the start and end stations and the time of travel.

## Steps

1. Open the OpenClaw browser and go to https://www.gujaratmetrorail.com.
2. Find the timings, fares or route pages for the city the user named.
3. Read the first and last train times, the fare between the two stations and the stations on the route as the page shows them.
4. If the page has no fare chart or the line is not open yet, say so.
5. If the site is down, say so and tell the user to check the site or the metro station notice.
6. If the site shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves, or send it in chat for this one use.
7. If the site is down, times out or looks different from these steps, say so, give the official link and ask the user to try again later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep travel details.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short.
Put the key fact first, then the next action.

## Sources

https://www.gujaratmetrorail.com
