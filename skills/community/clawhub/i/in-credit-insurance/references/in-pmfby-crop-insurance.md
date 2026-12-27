---
name: in-pmfby-crop-insurance
description: Check PMFBY crop insurance enrolment, report crop loss within 72 hours and track the claim (fasal bima, PMFBY, crop loss, kharif, rabi)
homepage: https://pmfby.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://pmfby.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Crop insurance claim and status

## When to use

- "fasal kharab hui, bima claim kaise?"
- "Mera fasal bima enrolled hai ya nahi?"
- "Crop loss report how to do PMFBY?"

## What you need

Farmer name, state, season and year, and the policy or application number from the SMS or receipt.
For the portal: the user logged in as farmer.

## Steps

1. If the crop is already damaged, say first: report the loss within 72 hours of the event. The catalog lists the 14447 helpline and the Crop Insurance app; neither was confirmed by the checker, so tell the user to confirm on https://pmfby.gov.in, and to also inform the bank or insurer.
2. Open https://pmfby.gov.in in the OpenClaw browser (it is JavaScript-rendered; wait for it to load).
3. Use farmer login and ask the user to type the OTP or captcha.
4. Check enrolment: find the policy by number, season and year. Read insurer, crop, area and sum insured.
5. For loss intimation, open the crop loss or claim intimation option, fill crop, date, cause and survey number, take approval (see Approval), and then submit.
6. Tell the user to photograph the damage and keep the acknowledgement number.
7. For status, read the claim status and say what the next step is.
8. If a page has changed, a captcha cannot be solved by the user, or the portal is down, say so, give the official link, and suggest trying again later or calling the lender or insurer.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Never keep Aadhaar or bank account numbers; show only the last four digits.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://pmfby.gov.in
