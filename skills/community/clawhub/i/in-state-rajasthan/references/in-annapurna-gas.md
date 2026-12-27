---
name: in-annapurna-gas
description: Check Annapurna Rasoi or Rs 450 cylinder scheme steps and your registration in Rajasthan (Ujjwala gas subsidy, 450 cylinder).
homepage: https://petroleum.nic.in
metadata:
  {
    "openclaw": { "emoji": "🍳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families", "women"],
        "evidence": "https://sso.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan Rs 450 gas cylinder scheme

## When to use

- "450 rupaye wala cylinder kaise milega"
- "Is my family registered for the state gas cylinder subsidy?"

## What you need

The user's SSO ID sign-in on their own machine, the gas consumer number and the registered mobile if the portal asks. Ask for what is missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://sso.rajasthan.gov.in and have the user sign in with their SSO ID.
2. Search the SSO service list for the gas cylinder subsidy or Annapurna scheme. Read the eligibility lines and the registration steps on the service page.
3. If the user wants to check registration, open the registration status option and enter the consumer number or the SSO details as the page asks. Read the status shown.
4. Where the subsidy is paid or cylinders are filled depends on the gas company; there is no documented API, so point the user to https://petroleum.nic.in and their gas agency for questions about the cylinder itself.
5. If the scheme is not listed, the page has changed or login fails, say so and give the SSO link for the user to check the current scheme page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of the consumer number and any Aadhaar number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://sso.rajasthan.gov.in
https://petroleum.nic.in
