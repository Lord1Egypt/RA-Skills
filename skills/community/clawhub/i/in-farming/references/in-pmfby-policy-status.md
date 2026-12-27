---
name: in-pmfby-policy-status
description: Check whether a PMFBY crop insurance application was accepted and get the policy number (fasal bima policy ban gayi, application status, receipt number).
homepage: https://pmfby.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🧾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "mr"],
        "users": ["farmers"],
        "evidence": "https://pmfby.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# PMFBY policy and application status

## When to use

- "meri fasal bima policy ban gayi kya"
- "Check my PMFBY application status"
- "Receipt number se policy dekho"

## What you need

The application receipt number, the season and year. The user types the captcha and any OTP.
If the user has no receipt number, ask for the bank, CSC or agent that enrolled them.

## Steps

1. Open https://pmfby.gov.in/ in the OpenClaw browser and go to 'Application Status' in the Farmer Corner.
2. Choose the season and year, then enter the receipt number the user gave. Ask the user to type the captcha and any OTP.
3. Read: status (accepted, pending, rejected), policy number, crop, area, sum insured and premium.
4. If rejected or pending, read the reason shown. Say what the user can do: contact the bank, CSC or agent that enrolled them, or use `in-pmfby-grievance`.
5. If the portal shows nothing, say that the record may not be uploaded yet and the user should try again later or ask the enrolling bank or CSC.
6. If the page is down or has changed, say so and link it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the receipt or policy number; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the status and the policy number first, then anything pending, then the next action.
Answer in the user's language.

## Sources

https://pmfby.gov.in/
