---
name: in-hosp-med-reminder
description: Set medicine, follow-up visit and test reminders from a prescription or discharge summary after the user confirms (dawai reminder, BP goli, follow-up).
homepage: https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
metadata:
  {
    "openclaw": { "emoji": "⏰" },
    "india":
      {
        "area": "health-care",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["chronic patients", "elders"],
        "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
        "checked": "2026-12-19",
      },
  }
---

# Medicine and follow-up reminders

## When to use

- "subah sham BP ki goli yaad dilao"
- "Remind me to take my medicines and go for follow-up"
- The user sends a prescription or discharge summary and asks for reminders.

## What you need

The prescription or discharge summary, and the times the user wakes up, eats and sleeps. Ask for these if missing.

## Steps

1. Read the document and list each medicine with its dose, times a day, and number of days, plus follow-up dates and tests.
2. Turn the written timing into clock times that fit the user's day, for example 'twice a day' to 8:00 and 20:00, and 'after food' to just after breakfast and dinner. Mark unclear instructions and ask the user.
3. Show the full schedule to the user: each reminder, time, start date and end date.
4. Create the reminders with the assistant scheduler only after the user says yes to that exact schedule. Create one at a time and read each back.
5. Add follow-up visit and test reminders one day before the date.
6. If the user wants to change a time or stop a reminder, edit or remove it and confirm.
7. Do not change doses or advise on missed doses; tell the user to ask the doctor or pharmacist.

## Privacy

Keep only the medicine names, times and dates needed for reminders, and delete them when the course ends.
Do not keep patient names or ID numbers.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Confirm what is set: medicine, time, days. Then offer to add follow-up and test reminders.

## Sources

https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
