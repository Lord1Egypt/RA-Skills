---
name: in-refund-delay-escalation
description: Escalate a stuck refund with a letter to the platform, then NCH, bank chargeback or the consumer commission (refund pending, atka refund)
homepage: https://consumerhelpline.gov.in
metadata:
  {
    "openclaw": { "emoji": "📝" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "shoppers"],
        "evidence": "https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/",
        "checked": "2026-12-19",
      },
  }
---

# Refund escalation letter

## When to use

- "Refund atka hua hai"
- "Refund 30 din se pending hai, kya karun?"
- "Draft an escalation for my delayed refund"

## What you need

The platform, the order number, dates of order, cancellation or return, the refund amount and mode, the platform's promised refund time, ticket numbers, and the bank or UPI statement line. Proofs as screenshots.

## Steps

1. Build a timeline: order date, return or cancel date, promised refund date, today. Check that the refund is not already credited by asking for the bank or UPI statement.
2. Step 1: draft an email to the platform's grievance officer; use `in-grievance-officer-finder` to find the name and email. Include order id, amount, dates, ticket numbers and a deadline.
3. Step 2: if there is no answer by the deadline, a complaint on https://consumerhelpline.gov.in; offer `in-file-nch-complaint`.
4. Step 3: for card or net banking payments, tell the user to ask the bank about a chargeback or dispute, with the transaction reference.
5. Step 4: for a larger amount, the consumer commission; tell the user to check its official page and consider a lawyer. This is the process, not legal advice.
6. Show each letter and let the user send it.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say the step the user is at first, then the letter to send now and the next step if there is no reply.

## Sources

https://consumerhelpline.gov.in
https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/
https://consumeraffairs.nic.in
