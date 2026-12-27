---
name: in-irctc-down-alt
description: Tell if IRCTC is down and give a retry plan and other ways to book (IRCTC not working, site down, server error, Tatkal crash)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "⚠️" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html",
        "checked": "2026-12-19",
      },
  }
---

# IRCTC is down: what to do

## When to use

- "IRCTC chal nahi raha"
- "IRCTC site not loading at Tatkal time"
- "Booking page error aa raha hai, ab kya karu?"

## What you need

What the user sees: a blank page, an error message, a slow page, or a payment problem. And the time.

## Steps

1. Ask what the page shows. Check the IRCTC home page at https://www.irctc.co.in with web_fetch for any outage or maintenance notice. If the notice exists, read it to the user.
2. If the site opens but is slow: wait a minute, close extra tabs, try once more. Do not advise repeated rapid refreshing.
3. Ask whether money was deducted. If yes, use `in-booking-failed-money-deducted`.
4. Give other channels: the IRCTC app on the phone, the RailOne app, a railway reservation counter at a station, or an authorised agent. Warn about agents who ask extra money, and check an agent's ticket with `in-agent-ticket-verify`.
5. If the problem keeps up, say to check the official IRCTC page for support contacts; do not give numbers from memory.

## Privacy

Do not store the user's login, PNR or payment details.

## Reply

First line: whether IRCTC shows an outage notice. Then the next step in a short list.

## Sources

https://www.irctc.co.in
https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html
