---
name: in-pmkisan-register
description: Guide a new PM-KISAN registration with documents and state verification (PM Kisan mein naam kaise judega, new farmer registration).
homepage: https://pmkisan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✍️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://pmkisan.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# New PM-KISAN registration

## When to use

- "PM Kisan mein naam kaise judega"
- "How do I register for PM-KISAN?"
- "Naya farmer registration ke liye kya chahiye"

## What you need

The state, district and village; documents ready: Aadhaar, bank account details, land record, mobile number. The user types the OTP and captcha.
If the user is not sure about eligibility, point to the eligibility notes on the portal.

## Steps

1. Open https://pmkisan.gov.in/ in the OpenClaw browser and go to Farmers Corner, then New Farmer Registration.
2. The user enters the Aadhaar number, mobile, state and captcha, and types the OTP. You do not type them.
3. Fill the form only with what the user gives: name, bank account details, land details, category. Show the draft first.
4. Explain that the state government verifies the record afterwards; this can take time. Tell the user to save the registration number.
5. Offer to check the status later with `in-pmkisan-status` and to complete eKYC with `in-pmkisan-ekyc`.
6. If the portal is down, has changed or the user cannot use it, say so and send the user to the nearest CSC or the local village revenue or agriculture office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the full Aadhaar or bank account number; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the first step first, then the documents, then what happens after submission.
Answer in the user's language.

## Sources

https://pmkisan.gov.in/
