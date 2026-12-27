---
name: in-gruha-lakshmi-status
description: Check why a Gruha Lakshmi monthly payment is late and what to fix: Aadhaar-bank link, ration card, e-KYC (Gruha Lakshmi, DBT status, installment)
homepage: https://sevasindhu.karnataka.gov.in
metadata: {"openclaw": {"emoji": "💸", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-karnataka", "access": "browser_login", "languages": ["kn", "en"], "users": ["women", "rural"], "evidence": "https://www.deccanherald.com/india/karnataka/26-lakh-women-yet-to-receive-gruha-lakshmi-financial-aid-for-september-2758963", "checked": "2026-12-19"}}
---

# Gruha lakshmi status

## When to use

- "Gruha Lakshmi hana bandilla"
- "Gruhalakshmi installment status"
- "Gruha Lakshmi hana bandilla yaake?"

## What you need

The acknowledgement number, or the Aadhaar or ration card number the status page asks for, and the user's mobile number.

## Steps

1. Open https://sevasindhu.karnataka.gov.in and find the Gruha Lakshmi application or DBT payment status page. Open the page in the OpenClaw browser. The user logs in themselves; if the login needs an OTP or captcha, ask the user to type it.
2. Enter the number the user gave. The page may show a captcha; ask the user to type it.
3. Read the status, the last payment month and any remark.
4. If a remark points to Aadhaar-bank link, ration card or e-KYC, explain the fix. For a bank link problem, use the in-gruha-lakshmi-fix-aadhaar-bank-npci skill.
5. If the status gives no reason, suggest the 1902 call centre named on the Seva Sindhu home page or the local taluk office.
6. If the page is down, times out or looks different from these steps, do not guess: tell the user, give the linked official page and ask them to try later or visit the office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, Kannada, Hindi or English, short, with the key fact first (status, amount, due date or eligibility), then the next action.
If you could not confirm something on the official page, say so and give the link.

## Sources

https://sevasindhu.karnataka.gov.in
https://www.deccanherald.com/india/karnataka/26-lakh-women-yet-to-receive-gruha-lakshmi-financial-aid-for-september-2758963
