---
name: in-namma-metro-fare-route
description: Give Namma Metro route, fare, first and last train times and smart card help for Bengaluru (BMRCL, metro fare, Purple line, Green line, Whitefield).
homepage: https://english.bmrc.co.in
metadata:
  {
    "openclaw": {
      "emoji": "🚇",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "commuters"
      ],
      "evidence": "https://english.bmrc.co.in/",
      "checked": "2026-12-19"
    }
  }
---

# Namma Metro route, fare and timings

## When to use

- "Namma Metro Whitefield to MG Road"
- "metro fare Majestic"
- "Whitefield inda MG Road ge metro fare yeshtu?"

## What you need

The start and end stations and the time of travel. For smart card or top-up help, ask which card and what problem; the user does any login or payment.

## Steps

1. Open https://english.bmrc.co.in and find the fare table, route map and timings pages. The fare table is public; there is no official API. If the page is down or changed, say so and ask the user to check the site.
2. Find the start and end stations, name the line or lines, and say if an interchange is needed and where.
3. Read the fare for that pair from the fare table and the first and last train times from the timings page. Do not quote from memory.
4. For smart card help, explain the top-up options listed on the BMRCL page. If the user wants to top up online, they log in and pay themselves.
5. If a captcha or OTP appears, stop and let the user type it.
6. If the station names are unclear, ask the user which station they mean.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep smart card numbers or phone numbers after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: fare and the line or interchange, then timings and any tip.

## Sources

https://english.bmrc.co.in/
