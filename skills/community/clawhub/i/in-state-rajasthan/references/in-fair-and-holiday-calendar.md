---
name: in-fair-and-holiday-calendar
description: Check Rajasthan government holidays and fair dates such as Pushkar and Ramdevra (Rajasthan holiday list, bank holiday, mela, chhutti).
homepage: https://rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan holidays and fairs

## When to use

- "is Monday bank holiday in Rajasthan"
- "Rajasthan me agle mahine kaun si sarkari chhutti hai"
- "Ramdevra mela kab hai"

## What you need

The date or month the user asks about, and the district if a fair is local. Ask if missing.

## Steps

1. Open https://rajasthan.gov.in in the OpenClaw browser and find the holiday list PDF (look for the holiday or calendar link on the home page or in its menus).
2. Open the PDF for the current year and read the row for the date asked: holiday name, day, and whether it is a general or restricted holiday as the list itself says.
3. For a fair such as Pushkar or Ramdevra, search the same list for the name. If the date is not there, say the list does not show it and ask the user to check the district collector's office or the linked portal; do not guess dates.
4. A bank holiday is set by the RBI and the banks, not by this list; if the user asks about banks, say the state list may differ and ask them to confirm with their bank.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep names, ID numbers or phone numbers from the page or document after answering. Show only the last four digits of any ID.

## Reply

Answer in the user's language.
First line: yes or no, the date and the holiday name. Then one line on what the list covers and the next action.

## Sources

https://rajasthan.gov.in
