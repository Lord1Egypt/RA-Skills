---
name: in-pmfby-enrol-deadline
description: Find the last date to enrol in PMFBY for kharif or rabi in a state and offer a reminder (fasal bima last date, PMFBY cut-off date).
homepage: https://pmfby.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📅" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "mr", "gu"],
        "users": ["farmers"],
        "evidence": "https://pmfby.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# PMFBY enrolment deadline

## When to use

- "fasal bima ki last date kab hai"
- "PMFBY last date for rabi in Madhya Pradesh"
- "Remind me before the crop insurance deadline"

## What you need

The state, the season (kharif or rabi) and the crop.
No login is needed.

## Steps

1. Open https://pmfby.gov.in/ with web_fetch and read its notifications for the season. Then check the state agriculture department's site for the cut-off date for the crop.
2. Quote the date exactly as published, with the page and its date. The cut-off differs by state, crop and season; never give a date from memory.
3. If no date is found, say so and tell the user to ask the bank, a CSC or the agriculture office. Do not guess.
4. Say that loanee farmers are usually enrolled by the bank, and that the opt-out cut-off is usually earlier; point to `in-pmfby-loanee-optout`.
5. Offer a reminder two or three days before the date, and create it only after the user says yes.
6. If the site is down, say so and link it.

## Privacy

Keep only the state, crop and date if the user agrees to a reminder.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the date first, or that it is not published yet, then the reminder offer.
Answer in the user's language.

## Sources

https://pmfby.gov.in/
