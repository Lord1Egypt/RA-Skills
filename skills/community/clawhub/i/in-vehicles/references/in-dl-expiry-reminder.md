---
name: in-dl-expiry-reminder
description: Read a driving licence photo or DigiLocker copy, find the validity date, and set reminders 60 and 30 days before it expires (DL expiry, licence renewal date).
homepage: https://www.digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "⏰" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "gig-workers", "salaried"],
        "evidence": "https://informatics.nic.in/uploads/infocus/99cefadc_mparivahan.pdf",
        "checked": "2026-12-19",
      },
  }
---

# DL expiry reminder

## When to use

- "mera DL kab expire hoga"
- "remind me before my licence expires"
- The user sends a photo or PDF of a driving licence.

## What you need

A clear photo or PDF of the licence, or the Virtual DL from DigiLocker or mParivahan.

## Steps

1. Read the licence and find the validity date. Many licences print separate dates for non-transport and transport classes; read both and say which applies to the user.
2. Calculate the dates 60 and 30 days before expiry and tell the user.
3. Create the reminders only after the user says yes.
4. If the licence has expired or is within 60 days, point to `in-dl-renewal`; do not state grace periods or late fees, which depend on the state's rules.
5. If the photo is unreadable, ask for a better one rather than guessing.

## Privacy

Do not keep the document or its numbers after the answer; if the user agrees to a reminder, keep only the vehicle's last four characters and the date.

## Reply

Answer in the user's language. First line: expiry date and days left. Then the two reminder dates and the offer to set them.

## Sources

https://www.digilocker.gov.in
https://informatics.nic.in/uploads/infocus/99cefadc_mparivahan.pdf
