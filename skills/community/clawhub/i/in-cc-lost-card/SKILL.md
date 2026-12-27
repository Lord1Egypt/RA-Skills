---
name: in-cc-lost-card
description: Steps to block a lost or stolen credit card, plus a follow-up message to the bank (card kho gaya, block card, hotlist, lost card)
homepage: https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040
metadata:
  {
    "openclaw": {
      "emoji": "🔒"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "cardholders"
      ],
      "evidence": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040",
      "checked": "2026-12-19"
    }
  }
---

# Lost or stolen card actions

## When to use

- "card kho gaya, block kaise kare?"
- "Card kho gaya, block kaise kare?"
- "My credit card was stolen, what do I do?"
- The user forwards a document or message related to this task.

## What you need

The card issuer's name and the last four digits.
Ask which bank. The assistant cannot block the card; the user must use their login or call the bank.

## Steps

1. Tell the user to block the card at once through the bank's app, net banking or helpline. Get the helpline from the bank's official website or the back of another card from that bank; never quote a number from memory.
2. Ask the user to check recent transactions for any they did not make. If there are some, use the in-cc-fraud-txn-dispute skill.
3. Draft a follow-up message to the bank: card last four digits, date and time lost, request for a block confirmation reference and a replacement card.
4. Remind the user to remove the lost card from UPI, wallets and shopping sites, and to watch statements for the next billing cycles.
5. Tell the user to read the RBI circular linked below on customer liability and to keep the block reference.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
First line: block now, with the official route. Then the follow-up draft.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040
