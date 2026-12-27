---
name: in-household-bills
description: Track due dates of power, water, gas and DTH bills across the family from bills the user forwards (bill due date, bijli bill, gas bill, DTH).
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["families"],
        "evidence": "https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Household bills tracker

## When to use

- "is mahine ke bill"
- "What bills are due this week?"
- The user forwards an electricity bill PDF or SMS.

## What you need

Each bill as a photo, PDF or SMS text: the provider, amount, due date and the account in whose name it is.
Ask once if the due date is unreadable.

## Steps

1. Read each bill and pull out: provider, type (power, water, gas, DTH), billing month, amount, due date. Note the last four digits of the consumer number only.
2. Add to a local list sorted by due date.
3. Flag bills due within 7 days, and any that show an overdue or late-fee line on the bill itself.
4. Offer reminders three days before the due date, created only after the user says yes.
5. You do not pay bills. For payment, point the user to the provider's own app or site printed on the bill; never ask for a UPI or card PIN.
6. If a bill amount looks far above the earlier ones, say so and suggest checking the meter reading with the provider.

## Privacy

Do not keep full consumer, card or bank numbers.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: how many bills are due soon and the nearest due date.
Then a short list: provider, amount, due date.

## Sources

https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf
