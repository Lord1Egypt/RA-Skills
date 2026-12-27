---
name: in-will-nomination-check
description: Check nominees across bank, FD, insurance, PF, demat and learn basic will steps (nominee update, vasiyat, will drafting, senior citizens).
metadata:
  {
    "openclaw": { "emoji": "📜" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://www.outlookmoney.com/news/around-70-of-elderly-in-india-are-financially-dependent-many-work-after-retirement-to-survive-report",
        "checked": "2026-12-19",
      },
  }
---

# Nominee and will checklist

## When to use

- "Papa ke nominee update karne hain, kahan kahan karna padega?"
- "Mummy ki FD aur insurance mein nominee kaun hai, list bana do"
- "Which of my accounts need a nominee, and do I need a will?"
- The user sends a passbook page, FD receipt, policy schedule or demat statement.

## What you need

A list of the accounts, or the documents themselves: savings and FD accounts, insurance policies, EPF or PPF, mutual funds, demat account, lockers.
There is no API; the user gives the list.
Ask only for the type, the institution name and the nominee shown on each document.

## Steps

1. Read each document the user sends and pull out: institution, account or policy type, holder name, nominee name and relation, and the date of the document.
   If a nominee is not shown, mark it "not visible" and do not guess.
2. Build a table with one row per account: nominee present, nominee name, needs a change (death, marriage, estranged relation, minor nominee), and where to change it.
3. For each institution, say the change is made through that institution's own branch, app or portal; tell the user to use the official site or app of that bank, insurer, EPFO, mutual fund house or depository, and not a link from a message or call.
4. Flag common gaps: no nominee, a nominee who has died, a minor nominee without a named guardian, and different nominees on linked accounts.
5. Explain in plain words that a nominee is generally the person who receives the money to hold for the legal heirs, and that a will is what decides who inherits. State that rules differ by asset and by personal law.
6. For will drafting, give the general outline: list the assets, name the heirs and an executor, sign in front of two witnesses, date it, and keep it in a safe place with a trusted person aware. Registration is optional.
7. Do not draft a final legal will or say who should inherit. Tell the user to talk to a lawyer for the decision, and to check the official site of each institution for its nomination form.

## Privacy

Never store full account, policy, Aadhaar, PAN, folio or demat numbers.
Show only the last four digits back.
Do not keep the will text or the list of heirs after the chat unless the user asks.

## Reply

Answer in the user's language, simple and slow-paced for elders.
First line: how many accounts have a nominee and how many are missing or need a change.
Then the table, then the next action, for example "Start with the bank FD, shall I list what to carry to the branch?".
This is general information, not legal advice.

## Sources

https://www.outlookmoney.com/news/around-70-of-elderly-in-india-are-financially-dependent-many-work-after-retirement-to-survive-report
