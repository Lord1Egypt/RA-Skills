---
name: in-escom-bill-pay-and-status
description: Look up an outstanding BESCOM or MESCOM electricity bill by account ID and pay it with the user's approval (BESCOM bill pay, due date, Bescom One)
homepage: https://bescom.co.in/
metadata:
  {
    "openclaw": { "emoji": "🔌", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["households"],
        "evidence": "https://mescom.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# ESCOM bill status and payment

## When to use

- "BESCOM bill pay"
- "current bill due date"
- "Meri bijli ka bill kitna baaki hai BESCOM"

## What you need

The account ID (RR number) and which ESCOM (BESCOM or MESCOM). Ask for them if missing.

## Steps

1. Open https://bescom.co.in/ for BESCOM or https://mescom.karnataka.gov.in for MESCOM and find the bill view and pay option.
2. Enter the account ID the user gave and read the amount due, due date and last payment.
3. Show the amount and due date to the user. Only if they ask to pay, go to the official payment page; the entry lists BillDesk/BBPS as the payment partner.
4. Payment: the user enters their own UPI or card details and PIN. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
5. After payment, ask the user for the receipt and read the reference number back.
6. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the full account ID or payment details. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://bescom.co.in/
https://mescom.karnataka.gov.in
