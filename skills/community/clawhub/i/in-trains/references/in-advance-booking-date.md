---
name: in-advance-booking-date
description: Work out the date booking opens for a travel date using the 60-day advance reservation period (ARP, advance booking, kab se ticket milegi)
homepage: https://indianrailways.gov.in
metadata:
  {
    "openclaw": { "emoji": "📅" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# When does train booking open

## When to use

- "15 Feb ki ticket kab se milegi?"
- "When can I book for 3 March?"
- "Diwali ki ticket kis din se khulegi?"

## What you need

The travel date (the date the train leaves the boarding station). If the user gives only a festival name, ask for the exact date.

## Steps

1. Take the journey date from the user. Today's date is the one in your context.
2. The advance reservation period (ARP) is 60 days. Booking opens 60 days before the travel date; count the travel date as day 0. Subtract 60 days from it to get the opening date.
3. If the opening date is already past, say booking is open now. If the travel date is more than 60 days ahead, give the opening date and how many days remain.
4. Remind the user that trains starting from a station earlier on the route, and special trains, may follow different rules; the date is for the boarding station's start. For Tatkal, say it opens in a separate window the day before; check the IRCTC page for the exact timing.
5. Tell the user to confirm on the IRCTC train search page, because the rule can change. The rule is in the linked PIB release.

## Privacy

This skill needs no personal data. Do not store the journey date unless the user wants a reminder.

## Reply

First line: the date booking opens, as a day and date, and how many days away it is. Then one line asking them to confirm on IRCTC.

## Sources

https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
https://indianrailways.gov.in
https://www.irctc.co.in
