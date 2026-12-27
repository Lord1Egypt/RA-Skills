---
name: in-nach-mandate-stop
description: Explain how to cancel or change an e-NACH or UPI AutoPay auto-debit for a loan or subscription (auto debit band, mandate, EMI, autopay)
homepage: https://www.npci.org.in/what-we-do/nach/product-overview
metadata:
  {
    "openclaw": { "emoji": "🔁", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.npci.org.in/what-we-do/nach/product-overview",
        "checked": "2026-12-19",
      },
  }
---

# Stop or change auto-debit mandate

## When to use

- "auto debit band kaise karu?"
- "How do I cancel the Netflix autopay mandate on UPI?"
- "EMI ka NACH mandate change karna hai"

## What you need

Which mandate (loan EMI, subscription, SIP), the bank account or UPI app it runs from, and the merchant name.
For portal steps: the user logged in to net banking or the UPI app on their own machine.

## Steps

1. Ask whether it is a loan EMI mandate or a subscription. Warn that stopping a loan EMI mandate does not cancel the loan: unpaid EMIs bring late fees and a bad credit report. Ask the user to arrange another way to pay first.
2. For a UPI AutoPay mandate: tell the user to open their UPI app, find the AutoPay or Mandates section, select the merchant and choose revoke. Menu names differ by app.
3. For an e-NACH mandate: open the bank's net banking in the OpenClaw browser, ask the user to log in, and look for a mandate or standing instruction section. If none, ask for the lender's request channel.
4. Read the mandate details back: merchant, amount, frequency, next debit date.
5. Before revoking, show the mandate and wait for approval (see Approval).
6. Afterwards, ask the user to check the bank SMS confirming revocation and to confirm the next debit does not happen.
7. Explain the NPCI background from the linked page. Do not give legal advice about disputes; for a wrongful debit suggest the bank complaint route.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://www.npci.org.in/what-we-do/nach/product-overview
