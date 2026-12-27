---
name: in-irdai-bima-bharosa
description: Raise an insurance complaint on IRDAI Bima Bharosa and track its status (IRDAI complaint, shikayat, claim not settled, insurer grievance)
homepage: https://bimabharosa.irdai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "📣",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "credit-insurance",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://bimabharosa.irdai.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Complaint to insurer/IRDAI

## When to use

- "IRDAI me shikayat kaise kare?"
- "Track my Bima Bharosa complaint"
- "Insurer ne claim pay nahi kiya, complaint karni hai"

## What you need

The insurer name, policy number, claim number if any, a short description of the issue with dates, and proof of earlier contact with the insurer.
Ask for a mobile number and email the user will use for registration.

## Steps

1. Open https://bimabharosa.irdai.gov.in in the OpenClaw browser. The portal offers New User Register, Complaint, Track Complaint and Unclaimed Amount, and says complaints are attended within 14 days.
2. If the user is new, the user registers. If they are returning, the user logs in. The user types the OTP and captcha.
3. Go to Complaint. Fill the fields from the user's facts: insurer, policy details, nature of complaint and description. Keep the description factual and dated.
4. Attach the files the user approves.
5. Before submit, show every field and attachment to the user, as in Approval.
6. After submit, note the complaint reference and tell the user to use Track Complaint on the same site.
7. If the site is down, a field is missing, or the layout changed, stop, say what you see and give the link.
8. If no resolution is given, suggest `in-insurance-ombudsman-complaint`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not save passwords, OTPs or session cookies.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://bimabharosa.irdai.gov.in
