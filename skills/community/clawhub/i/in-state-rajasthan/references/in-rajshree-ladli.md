---
name: in-rajshree-ladli
description: Check eligibility and claim status for the Rajshri girl child scheme in Rajasthan (Rajshree Yojana, beti yojana, girl child benefit)
homepage: https://rajshri.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "👧", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "women"],
        "evidence": "https://rajshri.rajasthan.gov.in#unverified",
        "checked": "2026-12-19",
      },
  }
---

# Rajshri girl child scheme

## When to use

- "beti ke liye Rajshri yojana ke baare me batao"
- "Mere Rajshri claim ka status kya hai?"
- "Is my daughter eligible for the Rajshri scheme?"

## What you need

The child's date of birth, the family's district, and the claim or application number for a status check.
Note: the portal https://rajshri.rajasthan.gov.in did not respond from the checker on 2026-12-19. Say so and ask the user to confirm the current official page.

## Steps

1. Try https://rajshri.rajasthan.gov.in in the OpenClaw browser.
2. If it does not load, tell the user the portal could not be reached, and ask them to check the Rajasthan government pages or an e-Mitra centre for the current address. Do not guess another link.
3. If it loads, read the scheme page for eligibility and the stages of benefit and say what it says without rounding or adding amounts.
4. For a status check, ask the user to log in and type any OTP or captcha, enter the number, and read the stage.
5. Report only what is shown.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the child's name, date of birth or Aadhaar after the answer.

## Reply

Answer in the user's language, short.
First line: eligible as per the page, or the claim stage. Then the next document or step.

## Sources

https://rajshri.rajasthan.gov.in
