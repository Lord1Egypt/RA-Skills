---
name: in-pf-advance-claim
description: Explain PF advance (Form 31) for illness, housing, marriage or education and guide the member portal claim (PF advance, Form 31, PF se paisa nikalna).
homepage: https://unifiedportal-mem.epfindia.gov.in/memberinterface/
metadata:
  {
    "openclaw": {
      "emoji": "🏥",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "employment-labour",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2136592",
      "checked": "2026-12-19"
    }
  }
---

# PF advance for illness, housing, marriage or education

## When to use

- "PF se advance kaise nikale"
- "Can I take PF advance for my daughter's marriage"
- "Medical emergency me PF advance"

## What you need

The user's UAN login (OTP), the purpose of the advance, and the amount wanted. Ask for what is missing. The user submits; you only guide.

## Steps

1. Ask the purpose: illness, housing, marriage or education. Read the rules for that purpose in the EPFO FAQ on https://www.epfo.gov.in/ and tell the user the conditions and documents; do not quote limits from memory.
2. Open https://unifiedportal-mem.epfindia.gov.in/memberinterface/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
3. Go to the online claim section and choose the advance (Form 31) option. Read the page and guide the user through each field.
4. Check the bank account and KYC shown on the page against what the user expects. If they do not match, stop and use `in-pf-kyc-update`.
5. Note that auto-settlement is described for advances up to Rs 1 lakh in the linked PIB release; ask the user to confirm the current limit on the page.
6. Stop at the final page. Show the values and wait for the user's yes. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN and bank numbers only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Say whether the advance looks possible and the documents needed, then the next step.

## Sources

https://unifiedportal-mem.epfindia.gov.in/memberinterface/
https://www.epfo.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
