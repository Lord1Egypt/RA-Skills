---
name: in-widow-disability-pension
description: Apply for widow, disability and Manaswini pensions and track DBT credit on Seva Sindhu with your approval (vidhava vetana, pension).
homepage: https://sevasindhu.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "♿", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["disabled", "women"],
        "evidence": "https://www.deccanherald.com/india/karnataka/number-of-requests-for-services-on-seva-sindhu-portal-increasing-1125995.html",
        "checked": "2026-12-19",
      },
  }
---

# Widow and disability pension

## When to use

- "vidhava vetana"
- "disability pension Karnataka"
- "Vidhwa pension ke liye Karnataka mein apply karna hai"

## What you need

The applicant's name, district, mobile number and the pension type. The user signs in themselves; ask for the documents the service page lists.

## Steps

1. Open https://sevasindhu.karnataka.gov.in in the OpenClaw browser and ask the user to sign in with mobile and OTP (no open API).
2. Find the widow, disability or Manaswini pension service. Read its eligibility and document list and tell the user.
3. Fill the form only from the user's facts, show all values, and wait for a yes before submitting.
4. After submission, note the acknowledgement number and offer `in-track-seva-sindhu-application`. For payment not received, tell the user to check the bank account linked for DBT and the status on the portal.
5. If the portal is down, the OTP is delayed or the page changed, stop and tell the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://sevasindhu.karnataka.gov.in
