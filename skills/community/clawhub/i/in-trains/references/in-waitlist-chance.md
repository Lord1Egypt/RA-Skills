---
name: in-waitlist-chance
description: Estimate whether a waitlisted or RAC train ticket may confirm from its position, train, quota and day (WL, RAC, confirmation chance, PNR, Tatkal)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🎲" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["migrant workers", "salaried", "students"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Waitlist confirmation chance

## When to use

- "mera WL 12 hai, confirm hoga kya?"
- "Will my RAC ticket confirm?"
- The user sends a ticket screenshot and asks if it will clear.

## What you need

A ticket screenshot, PDF, SMS or email showing train, date, class, quota, and the current status such as WL 12 or RAC 5.
If the user gives only a PNR, use the `in-pnr-status` skill to read the latest status first.

## Steps

1. Read from the document: train number, date, boarding station, class, quota (General, Tatkal, Ladies and so on), and the booking and current status.
2. If the status is old, ask the user for the latest one or use `in-pnr-status`.
3. Make a rough guess in plain words (likely, uncertain, unlikely) using: how small the WL number is, how many days remain before departure, the quota (Tatkal and some quotas rarely move), and whether it is a busy day such as a holiday or festival.
4. Say clearly that this is the assistant's own estimate, not an IRCTC figure, and that IRCTC's own confirmation-probability feature is inside its app.
5. Remind the user that the chart is prepared a few hours before departure and the final status shows only then; the user should check the official PNR enquiry again after that.
6. Offer fallbacks: other trains on the route, a different date, or the Vikalp option for future bookings (`in-upgrade-vikalp`).
7. Do not promise a result.

## Privacy

Do not keep passenger names, ID numbers or phone numbers from the ticket.
Keep only the PNR and train if the user agrees to a reminder.

## Reply

Answer in the user's language.
First line: your estimate in one word and the status it is based on.
Then the reason in one line, and the next action, for example "Check again after the chart".

## Sources

https://www.irctc.co.in
https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html
