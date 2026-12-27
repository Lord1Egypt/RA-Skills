---
name: in-pan-duplicate-merge
description: Explain and file the surrender of a duplicate PAN when the user holds more than one PAN (two PAN cards, duplicate PAN, surrender).
homepage: https://www.pan.utiitsl.com
metadata:
  {
    "openclaw": { "emoji": "🗃️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Fix multiple PANs

## When to use

- "Mere paas do PAN hain, kya karun?"
- "दो पैन कार्ड हैं, एक सरेंडर करना है"
- "I have two PANs, how do I surrender one?"

## What you need

Both PAN cards or numbers, and which one the user wants to keep (normally the one used for tax returns and bank records). The user pays and types OTPs.

## Steps

1. Explain that a person is meant to have only one PAN and the extra one is surrendered through the PAN correction or change request flow. Check the official page for the process and any penalty; do not state one.
2. Ask the user which PAN is linked to their bank, employer and tax returns. Keep that one. Do not choose for them.
3. Open https://www.pan.utiitsl.com or the NSDL portal (not verified; reach it from https://www.incometax.gov.in) and start the correction request.
4. Enter the PAN to keep and, in the field for other PANs held, the PAN to surrender, as the form asks.
5. On a captcha, OTP, outage or changed page, stop, tell the user, and give the link.
6. Note the acknowledgment number. Tell the user not to use the surrendered PAN and to tell their bank and employer which PAN to use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: which PAN is kept and which is surrendered, and whether the request was submitted. Then the next action.

## Sources

https://www.pan.utiitsl.com
https://www.incometax.gov.in
