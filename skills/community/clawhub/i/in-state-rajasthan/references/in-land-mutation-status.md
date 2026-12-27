---
name: in-land-mutation-status
description: Track a Rajasthan land mutation (namantran, intiqal) application status by application number on Apna Khata (mutation status).
homepage: https://apnakhata.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📑", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "heirs", "land-buyers"],
        "evidence": "https://apnakhata.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Mutation status

## When to use

- "zameen ka namantran kab hoga"
- "Check my mutation application status"
- "intiqal ka status application number se dekho"

## What you need

The mutation application number. If missing, ask the user to find it on the receipt or SMS.

## Steps

1. Open the TrackMutationAvantan page on https://apnakhata.rajasthan.gov.in in the OpenClaw browser.
2. Enter the application number. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the stage, the date and the remark or objection shown.
4. Explain simply: mutation changes the owner name in the revenue record after a sale, inheritance or partition. A stage like notice or objection period is a normal step; do not promise a date.
5. If it looks stuck, tell the user to contact the tehsil or patwari with the application number.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha.

## Reply

Answer in the user's language.
First line: the current stage and date. Then any remark and the next action.

## Sources

https://apnakhata.rajasthan.gov.in
