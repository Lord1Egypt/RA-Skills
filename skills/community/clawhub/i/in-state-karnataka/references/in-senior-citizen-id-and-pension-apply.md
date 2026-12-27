---
name: in-senior-citizen-id-and-pension-apply
description: Apply for the Sandhya Suraksha old-age pension and senior citizen ID on Seva Sindhu with your approval (vrudhapya vetana, pension status).
homepage: https://sevasindhu.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["elders", "families"],
        "evidence": "https://www.deccanherald.com/india/karnataka/number-of-requests-for-services-on-seva-sindhu-portal-increasing-1125995.html",
        "checked": "2026-12-19",
      },
  }
---

# Apply for senior citizen ID and pension

## When to use

- "vrudhapya vetana arji"
- "old age pension status Karnataka"
- "Meri maa ke liye old age pension apply karna hai"

## What you need

The applicant's name, date of birth, district and mobile number for OTP. Ask for documents the Seva Sindhu service page lists; the user will sign in on their own machine.

## Steps

1. Open https://sevasindhu.karnataka.gov.in in the OpenClaw browser and ask the user to sign in with their mobile number and OTP. There is no open API.
2. Find the old-age pension (Sandhya Suraksha) service and the senior citizen ID service. Read the eligibility and the document list on the page and tell the user what to keep ready.
3. Fill the form only from what the user told you. Do not guess any field. Show every field value and ask for a yes before submitting.
4. After submission, note the acknowledgement number and offer `in-track-seva-sindhu-application`. For an existing pension, use the status option on the same portal to read the status.
5. If the portal is down, the OTP is delayed, or the page changed, stop and tell the user; do not retry in a loop. Say to check the linked official page.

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
