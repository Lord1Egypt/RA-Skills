---
name: in-postpaid-bill-dispute
description: Check a postpaid mobile bill for wrong charges, VAS or roaming and draft a dispute (postpaid bill, extra charge, bill galat)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Postpaid bill dispute

## When to use

- "mujhe extra charge laga hai"
- The user sends a document, SMS or screenshot about this.

## What you need

The postpaid bill as a PDF, photo or text, and the plan details.
What the user thinks is wrong.

## Steps

1. Read the bill and list: bill period, plan rental, usage charges, roaming, value added services (VAS), taxes and any one-time charges.
2. Compare each charge against the plan the user says they have. Flag charges the user did not expect: VAS or subscriptions, roaming, extra data, duplicate rental.
3. Do not say the bill is wrong; say which lines look unexpected and why.
4. Draft a dispute message to the operator's customer care with the bill number, the lines disputed and the request to reverse them with a ticket number.
5. If the operator does not fix it, point to `in-trai-complaint-escalation`.
6. For TRAI consumer rules link https://www.trai.gov.in and say to check the page.

## Privacy

Do not keep the bill or account numbers after the chat; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Give the draft dispute in a block the user can copy, then the next action.

## Sources

https://www.trai.gov.in
https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf
