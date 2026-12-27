---
name: in-tds-form15
description: Help fill Form 15G or 15H so a bank does not cut TDS on FD interest for low income or senior citizens (Form 15G, Form 15H, TDS on FD, senior citizen)
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "📝" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "homemakers"],
        "evidence": "https://www.incometax.gov.in/iec/foportal/",
        "checked": "2026-12-19",
      },
  }
---

# Form 15G/15H for FD interest

## When to use

- "FD pe TDS na kate form"
- "Mere papa senior citizen hain, 15H kaise bharein?"
- "Which form do I give the bank to stop TDS on interest?"
- The user sends the bank's blank Form 15G or 15H, or an FD interest certificate.

## What you need

The form format from the user's bank (blank PDF or photo).
Ask for: age (15H is for senior citizens, 15G for others), estimated total income for the year, FD details from the bank, and whether tax would be nil on that income.
Ask the user to type PAN themselves if it is needed in the draft, or leave it blank.

## Steps

1. Check the rules on https://www.incometax.gov.in/iec/foportal/ with `web_fetch`.
   If the page is down or changed, say so and tell the user to ask the bank.
2. Explain the choice: Form 15H for a senior citizen, Form 15G for an individual below senior age, only when the person's tax on total income would be nil.
   Say that giving a wrong declaration is an offence, so the user must check the income figure.
3. Read the bank's form and list each field: name, PAN, status, previous year, estimated income, income already declared on other 15G/15H forms, and the FD account numbers and amounts.
4. Prepare a draft of the answers in chat, field by field, using only what the user told you.
   Leave unknown fields marked "to fill".
5. Tell the user the form goes to the bank branch or the bank's own portal, usually at the start of each financial year.
   Ask them to check with the bank for its process and deadline.
6. This skill does not submit anything for the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full PAN, Aadhaar or bank account numbers in memory or files.
Show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: which form applies (15G or 15H) and whether the user seems to qualify.
Then the field-by-field draft and where to hand it in.
Say this is not tax advice and a chartered accountant can confirm.

## Sources

https://www.incometax.gov.in/iec/foportal/
