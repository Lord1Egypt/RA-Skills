---
name: in-puc-reminder
description: Read a PUC slip photo or SMS and set a reminder before it expires (PUC expiry, PUC kab tak valid, pollution certificate reminder).
homepage: https://puc.parivahan.gov.in/puc/
metadata:
  {
    "openclaw": { "emoji": "⏰" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://thesecretariat.in/article/rising-e-challans-a-concern-for-transporters",
        "checked": "2026-12-19",
      },
  }
---

# PUC reminder

## When to use

- "PUC kab tak valid hai"
- ""Is photo se bata do PUC kab expire hoga""
- ""Remind me a week before my PUC expires""

## What you need

A photo, PDF or SMS of the PUC certificate.

## Steps

1. Read the document or message the user sends; if it is unreadable, ask for a clearer photo or the PDF.
2. Pull out the vehicle number, test date, valid-up-to date and the centre.
3. Tell the user how many days are left, or that it has expired.
4. Offer two reminders: one 15 days before and one 3 days before expiry. Create them only after the user says yes.
5. If the user wants to verify or renew, point to `in-puc-find-center`.

## Privacy

Keep only the vehicle number and the expiry date if the user agrees to a reminder. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: valid till date and days left. End with 'Want reminders?'.

## Sources

https://puc.parivahan.gov.in/puc/
