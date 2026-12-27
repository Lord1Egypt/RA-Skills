---
name: in-deadline-reminder
description: Set reminders for complaint and appeal deadlines such as RTI 30 days, bank 45 days, consumer helpline 30 days (RTI, appeal, shikayat, yaad dilana)
homepage: https://rti.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "⏰"
    },
    "india": {
      "area": "civic-complaints",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://rti.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Reminders for complaint deadlines

## When to use

- "30 din baad yaad dilana ki RTI ka jawab aaya ya nahi"
- "Remind me to appeal if the bank does not reply"
- "NCH complaint ka follow-up reminder lagao"

## What you need

What was filed (RTI, bank complaint, NCH complaint or other), the date it was filed, and the reference number.

## Steps

1. Ask what was filed, with which office, on which date, and the reference number.
2. Pick the waiting period: 30 days for an RTI reply, 45 days for a bank complaint, 30 days for a National Consumer Helpline complaint. These are the windows commonly stated; tell the user to confirm the period on the official page or in the acknowledgement letter, since it can differ.
3. Work out the due date from the filing date and say it with the day of the week.
4. Offer two reminders: a few days before the due date and on the due date. Create them in the user's calendar only after the user says yes.
5. In the reminder text put the office, reference number and the next step, for example first appeal for RTI or escalation for a bank or NCH complaint. Use `in-escalation-ladder` for the next step.
6. Do not store the reference number beyond the reminder text.

## Privacy

Keep only the office name, reference number and due date in the reminder, and only if the user agrees. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the due date. Then the reminder times you will set and the next step on that date.

## Sources

https://rti.gov.in/
