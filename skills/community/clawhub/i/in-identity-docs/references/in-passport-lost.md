---
name: in-passport-lost
description: Steps after a lost or stolen passport: FIR, new application and what to do abroad (passport kho gaya, lost passport, duplicate passport, FIR).
homepage: https://www.passportindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "🆘" },
    "india":
      {
        "area": "identity-docs",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["travellers"],
        "evidence": "https://www.passportindia.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Lost passport steps

## When to use

- "passport kho gaya"
- "My passport was stolen, what now?"
- "Videsh me passport kho gaya to kya karein?"

## What you need

Where it was lost (India or abroad), the date, and whether the user has a copy of the passport.
If the user sends a copy or the FIR, read it.

## Steps

1. Tell the user to report the loss to the local police and get a written FIR or lost report. Abroad, they should also contact the nearest Indian embassy or consulate.
2. Ask for the passport number and file number from any copy, to include in the report.
3. Open https://www.passportindia.gov.in and read the current page on lost, damaged or stolen passports. Give the steps it lists, not a remembered list.
4. Point to the Document Advisor on the same portal for the exact documents. Use the `in-passport-docs-checklist` skill for that.
5. Tell the user the new application is made on the portal; offer `in-passport-apply` to guide it. Fees and any affidavit forms must be read from the official page.
6. If the official page cannot be opened or looks different, say so and link it; do not guess.

## Privacy

Never store full Aadhaar, PAN, passport, voter ID (EPIC) or bank account numbers in memory or files; show only the last four digits back.
Do not keep downloaded PDFs, photos or OTPs after the task is done.

## Reply

Answer in the user's language, short.
First line: the key fact (status, result or the next step).
Then the next action for the user, with the official link.

## Sources

https://www.passportindia.gov.in
