---
name: in-pnr-from-sms-photo
description: Read a forwarded ticket SMS, e-ticket PDF or photo and list PNR, train, date, class and passengers (PNR, ERS, ticket SMS, photo).
homepage: https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
metadata:
  {
    "openclaw": { "emoji": "📱" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en", "ta", "bn", "mr"],
        "users": ["elders", "low-literacy", "rural"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Read PNR from a ticket SMS or photo

## When to use

- "ye ticket ka photo hai, details batao"
- "read my ticket SMS"
- "Ye SMS mein PNR kya hai?"

## What you need

A photo, screenshot, PDF, email text or SMS text of the ticket. If the photo is blurry or cut off, ask for a clearer one.

## Steps

1. Read the file or text. Pull out: PNR (10 digits), train number and name, journey date, boarding and destination stations, class, quota, and for each passenger the booking and current status, coach and berth.
2. Mark any field you cannot read clearly as unclear; never guess digits of the PNR. Ask the user to confirm the PNR by reading it back.
3. If any passenger is RAC or WL, say so and offer to check the latest status with the `in-pnr-status` skill.
4. If the image is not a railway ticket, say so and ask what the user wants read.
5. No portal is opened; this skill works only from what the user sends.

## Privacy

Do not keep passenger names, ID numbers or phone numbers from the ticket.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. First line: train, date, boarding station. Then passengers one per line. End with the next action.

## Sources

https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
