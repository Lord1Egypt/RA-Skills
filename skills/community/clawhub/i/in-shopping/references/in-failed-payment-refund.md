---
name: in-failed-payment-refund
description: Check a debited-but-failed online payment against RBI refund timelines and draft a bank or UPI dispute (paise kat gaye, UPI failed refund, TAT)
homepage: https://cms.rbi.org.in/
metadata:
  {
    "openclaw": { "emoji": "↩️" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban shoppers"],
        "evidence": "https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/",
        "checked": "2026-12-19",
      },
  }
---

# Money debited but order failed

## When to use

- "Paise kat gaye par order nahi hua"
- "UPI payment failed but money deducted at checkout"
- "When will my failed payment be refunded?"

## What you need

The bank or UPI SMS (date, time, amount, reference number), the order or checkout screenshot, and whether the money has come back.
Ask for any missing.

## Steps

1. Read the debit: date, amount, merchant and reference number. Check whether a credit-back SMS exists.
2. The refund timeline for failed payments is set by RBI. Do not state the number of days from memory; tell the user to check the bank's own page or the RBI site https://www.rbi.org.in, and say that the timelines can vary by payment type.
3. Using the date given, tell the user the day to count from and ask them to confirm the deadline from the bank's page.
4. If overdue, draft a complaint to the bank with date, amount and reference number. For UPI, mention the NPCI dispute page https://www.npci.org.in/what-we-do/upi/dispute-redressal-mechanism. If the bank does not reply, the RBI complaint portal is https://cms.rbi.org.in.
5. You do not file anything; the user sends it from their own bank app. Never ask for a PIN or OTP.

## Privacy

Never keep full card, account or UPI ID numbers; show only the last four digits. Keep nothing after the draft.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: refund due date to check and whether it has passed.
Then the draft message and links.

## Sources

https://cms.rbi.org.in/
https://www.npci.org.in/what-we-do/upi/dispute-redressal-mechanism
https://www.rbi.org.in/
