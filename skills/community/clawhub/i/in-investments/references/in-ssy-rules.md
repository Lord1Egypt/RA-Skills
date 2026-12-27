---
name: in-ssy-rules
description: Explain Sukanya Samriddhi account rules, default revival, withdrawal at 18 and closure from the passbook (SSY, Sukanya khata, default, post office)
homepage: https://indiapost.gov.in/banking-services/saving
metadata:
  {
    "openclaw": { "emoji": "👧" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["parents", "rural"],
        "evidence": "https://indiapost.gov.in/banking-services/saving",
        "checked": "2026-12-19",
      },
  }
---

# Sukanya account rules and rescue

## When to use

- "Sukanya khata default ho gaya"
- "Beti 18 ki ho gayi, SSY se paise kaise nikalen?"
- "Can I close my daughter's Sukanya Samriddhi account?"
- The user sends a photo of the SSY passbook.

## What you need

A photo or text of the passbook pages: account opening date, girl's date of birth, the dated list of deposits.
Ask which post office or bank holds the account.
Ask what they want: revive a defaulted account, withdraw at 18, or close.

## Steps

1. From the passbook, read the opening date, the girl's date of birth and the last deposit dates.
   Mark any financial year with no deposit: that is a default.
2. For a default, explain that the account can be revived at the post office or bank branch by paying the missed minimum deposits plus the default fee.
   Commonly the fee is Rs 50 per defaulted year, but the amounts and time limits change, so tell the user to confirm them on the India Post savings page and at the counter.
3. For withdrawal at 18 or closure, list what the branch usually asks for: the passbook, the account holder's and guardian's ID and address proof, the birth certificate, and the withdrawal or closure form from the branch.
   Say the exact conditions (education, marriage, maturity) must be confirmed with the branch and the official scheme page.
4. Open https://indiapost.gov.in/banking-services/saving with `web_fetch` to confirm the current scheme details.
   If the page is down or changed, say so and ask the user to visit the post office.
5. Give the user a short checklist of documents to carry and questions to ask at the counter.
   Do not act on the account; this skill only guides.

## Privacy

Never keep the account number, Aadhaar or date of birth in memory or files.
Show only the last four digits of the account number back.

## Reply

Reply in the user's language, short.
First line: the account's state (active, defaulted for which years) or the answer to the question.
Then the documents to carry and the next step at the post office.
Always add: "Confirm amounts and dates with your post office."

## Sources

https://indiapost.gov.in/banking-services/saving
