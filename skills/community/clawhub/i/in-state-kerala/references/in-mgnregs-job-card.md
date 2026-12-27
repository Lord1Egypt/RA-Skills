---
name: in-mgnregs-job-card
description: Read your MGNREGS (Thozhilurappu) job card, wages and employment days from a document or page you send (job card, thozhilurappu, NREGA wage).
homepage: https://nrega.nic.in
metadata:
  {
    "openclaw": {
      "emoji": "⛏️"
    },
    "india": {
      "area": "state-kerala",
      "access": "document",
      "languages": [
        "ml",
        "en"
      ],
      "users": [
        "workers",
        "women"
      ],
      "evidence": "https://nrega.nic.in",
      "checked": "2026-12-19"
    }
  }
---

# Read MGNREGS job card and wages

## When to use

- "Thozhilurappu wage kittiyo?"
- "job card payment status"
- "തൊഴിലുറപ്പ് കൂലി കിട്ടിയോ എന്ന് നോക്കാമോ"
- "Mera job card ka paisa kab aayega"

## What you need

A job card photo, a muster roll, a wage slip, an SMS or a screenshot of the MIS report.
The nrega.nic.in public reports returned 503 when checked, and there is no API for individuals.

## Steps

1. Read the document and pull out: job card number (last four digits only), the person's name, days worked, wage rate, amount, work site and dates and the payment status.
2. Add up days and amounts if listed, and say if the total on the document does not match.
3. If payment is pending, explain that it is shown as pending on the document, and tell the user to ask the Panchayat or Block office with the job card.
4. The public MIS reports are at https://nrega.nic.in. If the user wants to check there, say it may be down and to try later.
5. Do not state wage rates or payment timelines from memory.

## Privacy

Do not keep job card numbers, names or bank details. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: days worked, amount and payment status. Then the next action.

## Sources

https://nrega.nic.in
