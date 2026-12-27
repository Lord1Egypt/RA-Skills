---
name: in-festival-reminders
description: Remind family birthdays, anniversaries, barsi and festival dates computed locally from open panchang data (tithi, barsi, janmdin, festival reminder).
metadata:
  {
    "openclaw": { "emoji": "🪔" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["families"],
        "evidence": "https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Festival and birthday reminders

## When to use

- "Dadi ki barsi kab hai"
- "Remind me of Papa's birthday and our anniversary"
- Add Diwali and Karwa Chauth to the family calendar.

## What you need

The event, the person, and the date. For a barsi or tithi date the user gives the date of death or the Hindu calendar date, plus the place, since tithi can differ by location.
Ask for the tradition (region, calendar) if it matters.

## Steps

1. Save the event as a name, event type and date. For tithi events, store the tithi and month the user gives.
2. Compute the next date locally with an open panchang or holiday library. No web API is used.
3. Tell the user that tithi dates can differ by region, calendar and priest; ask them to confirm with their family priest or panchang before a ritual.
4. Offer reminders one week and one day before, and on the day. Create them only after the user says yes.
5. For a list request, show the next 30 days in date order.

## Privacy

Do not keep birth dates of children or anyone beyond the event name and date the user agreed to.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: the event and its date.
Then the reminder offered.

## Sources

https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf
