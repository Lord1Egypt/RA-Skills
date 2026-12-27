---
name: in-pmay-eligibility
description: Check eligibility and category (EWS, LIG, MIG) for PMAY-Urban 2.0 and apply with Aadhaar OTP (PM Awas Yojana, awas yojana eligibility)
homepage: https://pmay-urban.gov.in
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["low-literacy", "urban-poor", "women"],
        "evidence": "https://pmay-urban.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PMAY eligibility check

## When to use

- "Mujhe PM Awas Yojana mein ghar mil sakta hai kya?"
- "Am I eligible for PMAY-Urban 2.0 as an LIG family?"
- "Awas yojana ke liye form bharna hai"

## What you need

Annual household income, whether any family member owns a pakka house, the state and city, and the user's Aadhaar-linked mobile for the OTP step.
Ask in simple words and one question at a time.

## Steps

1. Ask the questions above. Do not decide eligibility yourself; income bands and conditions change.
2. Open https://pmay-urban.gov.in in the OpenClaw browser and read the public pages on eligibility and the income categories (EWS, LIG, MIG). Tell the user which category their income appears to fall in under the page's current text.
3. If the user wants to apply, use the application option on the portal. It uses Aadhaar OTP; the user types the OTP themselves.
4. Fill only the fields the user gave. Leave blank anything unknown and ask.
5. Before submitting, show every field and wait for the approval below.
6. After submitting, read out the application or assessment ID; tell the user to keep it for `in-pmay-apply-status`.
7. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
8. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar or income details; remember only the category you told the user. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, in short words. First line: likely category and whether the portal says they can apply. Then the next action.

## Sources

https://pmay-urban.gov.in
