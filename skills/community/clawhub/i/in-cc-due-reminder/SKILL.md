---
name: in-cc-due-reminder
description: Read a credit card statement email or SMS, give the due date and amount, and set a reminder before it to avoid a late fee (card bill due date, reminder)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "⏰"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried",
        "students"
      ],
      "evidence": "https://www.angelone.in/news/personal-finance/credit-card-spends-decline-sequentially-in-january-total-cards-rise-to-116-65-million",
      "checked": "2026-12-19"
    }
  }
---

# Credit card due date reminder

## When to use

- "mera card ka due date kab hai?"
- "remind me 3 days before card bill"
- "Mera card ka due date kab hai?"
- "Remind me 3 days before card bill is due"
- The user forwards a document or message related to this task.

## What you need

The statement email, PDF or bill SMS.
Ask for the reminder gap (default 3 days) if the user did not say.

## Steps

1. Read the message and pull out: bank and card last four digits, statement date, total amount due, minimum amount due and payment due date.
2. If the due date or amount is not visible, say so and ask for the full statement; do not guess.
3. Confirm the reminder time with the user, then create it with the assistant's own scheduler only after a yes.
4. Mention that paying only the minimum still leaves interest; offer the in-cc-minimum-due-trap skill.
5. Never pay on the user's behalf; tell them to pay through their bank app or the card issuer's official channel.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the due date and total due, then the minimum due, then the reminder you set.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in
