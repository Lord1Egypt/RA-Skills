---
name: in-emigration-clearance-ecr
description: Check if emigration clearance is needed for a job abroad and if a recruiting agent is registered on e-Migrate (ECR, ECNR, e-Migrate, agent).
homepage: https://emigrate.gov.in/ext/raList.action
metadata:
  {
    "openclaw": { "emoji": "🛂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["hi", "ml", "te", "ta", "bn"],
        "users": ["low-literacy", "jobseekers", "workers"],
        "evidence": "https://emigrate.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Emigration check (ECR/ECNR) and e-Migrate

## When to use

- "Do I need ECR for Saudi job?"
- "Agent registered hai ki nahi?"
- "ECR passport kya hota hai?"

## What you need

The destination country, the job type, the user's passport type (ECR or ECNR) and the agent's name. Ask the user to log in themselves if they want to use e-Migrate.

## Steps

1. Ask the destination country and job. Explain that emigration clearance is checked against the passport category and the country, and tell the user to confirm it on https://emigrate.gov.in.
2. Open https://emigrate.gov.in in the OpenClaw browser. For registration or login, let the user type their details, OTP and captcha.
3. To check an agent, open the recruiting agent list at https://emigrate.gov.in/ext/raList.action and search for the agent name the user gave. Read the licence status shown.
4. If the agent is not listed, tell the user not to pay and to check again with the exact registered name. Do not accuse anyone.
5. Read the visa and offer letter if the user sends them: list the employer, wages, duration and country, and say what is missing.
6. If the page is down or the layout changed, stop and send the user to the e-Migrate home page. Offer to explain in simple words.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store passport numbers, agent payments or OTPs; show only the last four digits.

## Reply

Reply in the user's language, in simple words. First line: whether the agent is listed, or "not found, do not pay yet". Then the next step.

## Sources

https://emigrate.gov.in
https://emigrate.gov.in/ext/raList.action
