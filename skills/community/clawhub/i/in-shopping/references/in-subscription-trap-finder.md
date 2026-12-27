---
name: in-subscription-trap-finder
description: Find recurring subscription charges from bank SMS and emails, list shopping memberships like Prime, and give cancel steps (autopay, e-mandate, hidden charge).
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": { "emoji": "🔁" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "urban-shoppers"],
        "evidence": "https://www.deccanherald.com/business/designed-to-deceive-hidden-traps-of-the-internet-economy-3650310",
        "checked": "2026-12-19",
      },
  }
---

# Find hidden subscriptions

## When to use

- "Mere card se kya cut raha hai?"
- "List my Prime and membership charges"
- "Ye subscription band kaise karun?"

## What you need

Forwarded bank or card SMS, emails or statement pages covering at least three months.
Ask the user to forward them; you cannot read their inbox or bank on your own.

## Steps

1. Read each message. Pull out: merchant name, amount, date, and words like "autopay", "mandate", "subscription", "renewal".
2. Group by merchant. A charge that repeats at a fixed gap (monthly, yearly) is a subscription. Show merchant, amount, gap and next likely date.
3. Flag a merchant the user may not recognise, a free trial that turned paid, or a charge that rose.
4. For each, give cancel steps: usually the app's "Memberships" or "Subscriptions" setting, or the bank's autopay or mandate list. Name the setting as the user would see it; if unsure of the exact path, say to check the merchant's help page.
5. For card e-mandates, the RBI rules are at https://www.rbi.org.in; do not quote limits or notice periods from memory, and tell the user to confirm there or with their bank.
6. If the user sees a charge they never agreed to, advise raising it with the bank at once and, if it is fraud, https://cybercrime.gov.in/ is the official reporting site.
7. You cannot cancel anything yourself; say so.

## Privacy

Do not keep full card or account numbers from the messages; show only the last four digits. Keep merchant and amount only for this task.

## Reply

Answer in the user's language.
First line: how many recurring charges and the total per month.
Then one line each: merchant, amount, gap, how to cancel.
End with the next action.

## Sources

https://www.rbi.org.in
https://cybercrime.gov.in/
