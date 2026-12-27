---
name: in-explain-cc-statement
description: Read a credit card statement PDF and explain total due, minimum due, interest, fees, GST and due date in plain words (HDFC, SBI, ICICI card bill explained)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "🧾"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "students",
        "salaried",
        "beginners"
      ],
      "evidence": "https://www.angelone.in/news/personal-finance/credit-card-spends-decline-sequentially-in-january-total-cards-rise-to-116-65-million",
      "checked": "2026-12-19"
    }
  }
---

# Explain my credit card statement

## When to use

- "ye statement samjhao, itna interest kyun laga?"
- "explain this HDFC card bill"
- "Ye statement samjhao, itna interest kyun laga?"
- "Explain this HDFC card bill"
- The user forwards a document or message related to this task.

## What you need

The statement PDF. Many banks lock it with a password; the user supplies it (often date of birth or card digits as the bank states) and you open it locally.
Do not ask for the full card number.

## Steps

1. Open the PDF locally; if it asks for a password, ask the user to type it and do not keep it.
2. Pull out: statement period, total due, minimum due, due date, previous balance, payments, new purchases, interest charged, fees and GST.
3. Explain each line in plain words and point out why interest was charged (for example unpaid balance carried over or cash withdrawal).
4. List unusual items: late fee, over-limit fee, forex markup, annual fee and GST on them.
5. Mention the in-cc-minimum-due-trap and in-cc-due-reminder skills if useful.
6. If a charge looks wrong, say to ask the bank in writing and note the date.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with total due, minimum due and due date, then why the interest or fees came, in a short list.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in
