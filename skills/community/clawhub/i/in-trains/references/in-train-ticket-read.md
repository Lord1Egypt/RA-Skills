---
name: in-train-ticket-read
description: Read an IRCTC e-ticket or SMS and give journey details, coach, berth and reminders (PNR, ERS, e-ticket, boarding station).
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🎫" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en", "bn", "ta", "te", "mr", "gu", "kn", "ml"],
        "users": ["students", "salaried", "families", "elders"],
        "evidence": "https://www.irctc.co.in",
        "checked": "2026-12-19",
      },
  }
---

# Read a train ticket

## When to use

- "Mera train ticket dekh ke batao kab aur kahan se chadhna hai"
- "What coach and berth did I get on this ticket?"
- The user forwards an IRCTC e-ticket PDF, an IRCTC booking email, or the booking SMS.

## What you need

The ticket as a PDF, a screenshot, the email text or the SMS text.
If the user only gives a PNR number, use the `in-pnr-status` skill instead.

## Steps

1. Read the ticket and pull out: PNR, train number and name, date, boarding station, destination, departure and arrival times, class, quota, and each passenger's booking and current status (CNF, RAC, WL with number), coach and berth.
2. Check the boarding station: it can differ from the "From" station; give the boarding one.
3. If any passenger is RAC or WL, say so plainly and offer to check the latest status with `in-pnr-status`.
4. Offer two reminders: one the evening before and one three hours before departure.
   Create them only after the user says yes.

## Privacy

Do not keep passenger ID numbers or phone numbers from the ticket.
Keep only the PNR, train and date if the user agrees to reminders.

## Reply

Answer in the user's language.
First line: train, date, departure time and boarding station.
Then each passenger's status, coach and berth on its own line.
End with the next action, for example "Want reminders?".

## Sources

https://www.irctc.co.in
