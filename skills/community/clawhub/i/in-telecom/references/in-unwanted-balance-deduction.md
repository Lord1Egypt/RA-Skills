---
name: in-unwanted-balance-deduction
description: Explain why mobile balance was deducted from a forwarded SMS or statement (balance kat gaya, paise kate, VAS, data charge, TRAI).
homepage: https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf
metadata:
  {
    "openclaw": { "emoji": "💸" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone", "rural"],
        "evidence": "https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Explain a balance deduction

## When to use

- "balance kaise kata"
- "Mere recharge ke paise kaise khatam ho gaye?"
- "Why was Rs 10 deducted from my prepaid balance?"
- The user forwards a deduction SMS, a usage statement or a screenshot of the operator app.

## What you need

The deduction SMS, a statement or a screenshot of the usage or balance screen.
If the user sends nothing, ask for the SMS that shows the deduction, with its date and time.

## Steps

1. Read the document and pull out: date and time, amount deducted, balance before and after, and the reason or service name written in the SMS.
2. Sort the reason into one of these plain groups:
   - Calls or SMS beyond the plan, charged at out-of-bundle rates.
   - Mobile data used after the pack was exhausted or expired.
   - A paid subscription such as caller tune, games, news or astrology (a value added service, VAS).
   - Roaming, premium-number or international usage.
   - A reason the document does not state.
3. For each group, say in one line what the SMS shows and what the user can check next.
4. If the cause is a subscription, point to the `in-vas-deactivate` skill.
5. If the reason is not stated, do not guess.
   Tell the user to ask the operator for an itemised statement and to open the TRAI release linked in Sources, which is the official source on consumer protection for tariffs and charges.
6. If the user says they never agreed to a charge, tell them to complain to the operator first and to keep the SMS and the complaint number.
   Say to check the linked TRAI page for the current complaint route; do not quote a helpline number you have not read.

## Privacy

Do not keep the mobile number, account details or balance history.
Show the number back only as the last four digits.

## Reply

Answer in the user's language, in short sentences.
First line: what was deducted, how much and the most likely reason.
Then the next action, for example "Want me to help stop this subscription?".

## Sources

https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf
