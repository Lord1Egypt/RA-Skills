---
name: in-alternate-trains
description: Find other trains, nearby dates, nearby stations or split journeys when a train is full or waitlisted (alternate train, WL, no seat, Tatkal)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🔀", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrant workers", "salaried", "students"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Find another train when no seat

## When to use

- "sab train full hai, koi alternative?"
- "No berth Delhi to Patna on 10th, what else?"
- "Waiting list hai, doosri train batao"

## What you need

From and to stations, travel date, class, quota, and how flexible the user is (dates, nearby stations, changing trains).

## Steps

1. Open https://www.irctc.co.in/nget/train-search in the OpenClaw browser. Search availability for the asked date; the search page needs no login but booking does.
2. Note trains with available seats or short waitlists. Then search the day before and day after, if the user allows.
3. Try nearby stations at both ends (for example the next big station) and note them as options, saying the user must reach that station.
4. For a split journey, search the first half to a big junction on the route and the second half from there. Say that the two tickets are separate and a missed connection is the user's risk.
5. Use the open timetable data at https://data.gov.in only to check that a train runs on that day. Check the IRCTC page, not old data, for seats.
6. If a captcha or login appears, ask the user to complete it. If IRCTC is down or the page layout has changed, say so and suggest trying later or using a railway counter.
7. Give at most 4 options. Do not book anything; for booking, use the `in-book-ticket` skill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

List options as: train, date, departure, class, seat status. Mark the best one first. End by asking which to book.

## Sources

https://www.irctc.co.in
https://www.irctc.co.in/nget/train-search
https://data.gov.in
