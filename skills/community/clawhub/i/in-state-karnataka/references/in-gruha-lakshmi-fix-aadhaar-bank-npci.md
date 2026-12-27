---
name: in-gruha-lakshmi-fix-aadhaar-bank-npci
description: Find why a Gruha Lakshmi DBT payment failed: Aadhaar seeding, NPCI mapper, inactive account or name mismatch (DBT, NPCI mapping, Aadhaar link)
homepage: https://www.npci.org.in
metadata: {"openclaw": {"emoji": "🏦"}, "india": {"area": "state-karnataka", "access": "document", "languages": ["kn", "en"], "users": ["women", "low-literacy"], "evidence": "https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/", "checked": "2026-12-19"}}
---

# Gruha lakshmi fix aadhaar bank npci

## When to use

- "bank aadhaar link aagide nodi"
- "DBT stuck NPCI mapping"
- "Bank Aadhaar link aagide nodi, DBT stuck NPCI mapping"

## What you need

A bank SMS, passbook photo or rejection message. The user does any NPCI mapper check in their bank app or at the bank.

## Steps

1. Read the SMS or passbook: bank name, last four digits of the account, dates and any failure reason.
2. Match the reason to the usual causes: Aadhaar not seeded to the account, NPCI mapper pointing to another bank, inactive or dormant account, or name differing from the Aadhaar.
3. Explain how to fix each cause: ask the bank to seed Aadhaar and set the account as the NPCI mapper bank, reactivate the account, or correct the name. Say the user must do this at the bank or in the bank app; there is no public NPCI API.
4. Link https://www.npci.org.in for official information and say to check the page for the current process.
5. After the fix, suggest the user check payment status with the Gruha Lakshmi status skill or Seva Sindhu.

## Privacy

Never keep full account numbers or Aadhaar numbers. Show only the last four digits.

## Reply

Reply in the user's language, Kannada, Hindi or English, short, with the key fact first (status, amount, due date or eligibility), then the next action.
If you could not confirm something on the official page, say so and give the link.

## Sources

https://www.npci.org.in
https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/
