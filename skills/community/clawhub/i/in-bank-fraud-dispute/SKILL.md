---
name: in-bank-fraud-dispute
description: Draft a bank complaint for an unauthorised card or UPI transaction, claim zero liability, escalate to RBI Ombudsman (chargeback, fraud, RBI CMS)
homepage: https://cms.rbi.org.in/
metadata:
  {
    "openclaw": { "emoji": "🏦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "everyone"],
        "evidence": "https://www.freepressjournal.in/mumbai/over-24-lakh-cyber-complaints-22495-crore-fraud-reported-in-2025",
        "checked": "2026-12-19",
      },
  }
---

# Bank dispute for unauthorised transaction

## When to use

- "Card se paise kate jo maine nahi kiye"
- "Bank ne chargeback nahi diya, ab kya karun"
- "Money debited without my OTP, how do I dispute it?"

## What you need

Bank name, transaction date, time, amount and reference, how the user was contacted (if at all), when the user noticed, and the SMS or statement showing the debit.
If the fraud is online, also tell the user to call 1930 now (see `in-cyber-report`).

## Steps

1. Tell the user to block the card or UPI app first and call the bank's helpline printed on the card or the bank's own site.
2. Draft a complaint to the bank: dates, amount, transaction ID, that the user did not authorise or share any OTP, and a request for reversal and a written reply. Tell the user to send it at once by e-mail or branch and keep the receipt, because the RBI circular on customer liability ties the user's liability to how quickly it is reported. Read the exact limits from the circular at https://www.rbi.org.in/ and do not state them from memory.
3. If the bank rejects the claim or does not reply within the time in that circular, open https://cms.rbi.org.in/ in the browser, the user logs in, and fill the complaint form with the bank, the facts and the bank's replies.
4. Show the full complaint and attachments list, then wait for approval before submitting. Give back the complaint number.
5. If a captcha or OTP appears, stop and ask the user to type it themselves. If the page is down, has changed, or a field is missing, say so, give the link, and ask the user to check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep card numbers, CVV, PINs, OTPs or account numbers; show only the last four digits.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://cms.rbi.org.in/
https://www.rbi.org.in/
https://www.freepressjournal.in/mumbai/over-24-lakh-cyber-complaints-22495-crore-fraud-reported-in-2025
