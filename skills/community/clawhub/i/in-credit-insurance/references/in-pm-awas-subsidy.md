---
name: in-pm-awas-subsidy
description: Check PMAY-Urban 2.0 or PMAY-Gramin home loan subsidy eligibility and application status (PMAY, awas yojana, CLSS, home loan subsidy)
homepage: https://pmayg.nic.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["low-income", "rural", "women"],
        "evidence": "https://pmay-urban.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Home loan subsidy PMAY-U 2.0 / PMAY-G

## When to use

- "PMAY me kitni subsidy milegi?"
- "Am I eligible for the PMAY home loan subsidy?"
- "Mera PMAY application status batao"

## What you need

Whether the home is urban or rural, annual household income, whether the family owns a pucca house, and the beneficiary ID or application number for status.
For portal steps: the user logged in themselves.

## Steps

1. Ask urban or rural. Urban goes to https://pmay-urban.gov.in, rural to https://pmayg.nic.in.
2. Open the right portal in the OpenClaw browser and read the current eligibility and subsidy rules from the portal pages. Do not quote subsidy amounts from memory.
3. Compare the rules with the user's income and housing details, and say eligible, not eligible or unclear.
4. For status, use the "assessment status" or beneficiary search on the portal with the beneficiary ID or application number. Ask the user for any captcha.
5. Read back the stage shown and the next step.
6. pmayg.nic.in was unreachable from the checker. If a portal is down, say so and ask the user to try later or visit the local body or gram panchayat office.
7. For applying, guide the steps on the portal or the lender; do not submit without approval (see Approval).

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://pmay-urban.gov.in
https://pmayg.nic.in
