---
name: in-navratri-garba-events
description: Find Garba, Dandiya nights, melas, pandals and Ramlila in your city from event sites (Navratri, garba pass, Durga Puja, mela near me).
homepage: https://in.bookmyshow.com
metadata:
  {
    "openclaw": { "emoji": "💃", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["hi", "gu", "bn", "mr"],
        "users": ["families", "women", "youth"],
        "evidence": "https://trends.google.com/trends/explore?geo=IN&q=rangoli%20design",
        "checked": "2026-12-19",
      },
  }
---

# Garba, melas and local cultural events

## When to use

- "Mumbai mein garba kahan hai"
- "Kolkata pandal hopping route"
- "Ramlila near me"

## What you need

The city, the dates, and a budget or group size. Needs the OpenClaw browser enabled; for tickets the user logs in on their own machine.

## Steps

1. Open https://in.bookmyshow.com and https://www.district.in in the browser, set the city, and search 'Garba', 'Dandiya', 'Navratri' or 'Ramlila'. There is no public API, so read the page only.
2. Read event name, venue, date, time, ticket price and 'sold out' status for each result.
3. For free melas and pandals, check https://www.incredibleindia.gov.in and the state tourism page, and ask the user to check the pandal committee's own social page for timings; do not state timings you did not read.
4. If the site shows a captcha, an OTP or a login wall, stop and ask the user to do it themselves; do not retry in a loop. If the page layout changed or the site is down, say so and give the site link for the user to open.
5. Never press book or pay. If the user wants tickets, show the event, date, seats and price and follow the Approval rule.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's login, phone number or payment details.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
A short list: event, venue, date and time, price, then the link to open. Warn about resale or fake passes and say to buy only from the listed official ticketing page.

## Sources

https://in.bookmyshow.com
https://www.district.in
https://www.incredibleindia.gov.in
https://trends.google.com/trends/explore?geo=IN&q=rangoli%20design
