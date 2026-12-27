---
name: in-life-cert-deadline-reminder
description: Remind the family of the pensioner's life certificate window (Nov 1-30, 80+ from Oct 1) and re-remind until done (life certificate, jeevan pramaan, DLC).
homepage: https://jeevanpramaan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "⏰" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["families", "pensioners"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2275162",
        "checked": "2026-12-19",
      },
  }
---

# Life certificate deadline reminder

## When to use

- "Remind me about Papa's life certificate in October"
- "pension band na ho isliye yaad dilao"
- Is Mummy's life certificate due this month?

## What you need

The pensioner's name, age (80 or older or not), the pension body (EPFO, CPAO, state treasury, bank) and whether the certificate is already done.

## Steps

1. Tell the user the common window is November 1 to 30, and pensioners aged 80 and above can submit from October 1. This comes from DoPPW circulars; the pension body's own rule decides, so ask the user to confirm it with the body.
2. Confirm with the user if the pensioner is 80 or older, to pick the start date.
3. Offer reminders: October 1 for 80+, November 1 for others, then weekly until the user says it is done, and a last one in the final week of November. Create them only after the user says yes.
4. On each reminder, link to `in-jeevan-pramaan-howto` for the steps.
5. When the user says it is done, stop the reminders and offer `in-jeevan-pramaan-status`.
6. Check https://jeevanpramaan.gov.in/ and PIB notices for any date change for the year before the first reminder.

## Privacy

Keep only the pensioner's first name and the pension body, not the PPO or bank details.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: the reminder dates set.
Then what to do before the date.

## Sources

https://jeevanpramaan.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2275162
