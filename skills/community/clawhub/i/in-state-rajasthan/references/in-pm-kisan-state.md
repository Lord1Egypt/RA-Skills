---
name: in-pm-kisan-state
description: Check PM-KISAN instalment status, beneficiary status and fix eKYC or Aadhaar mismatch for Rajasthan farmers (PM Kisan kist, kisan samman nidhi)
homepage: https://pmkisan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://pmkisan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PM-KISAN instalment status

## When to use

- "PM Kisan ki kist nahi aayi, check karo"
- "Mera eKYC pending dikha raha hai"
- "How do I check my PM-KISAN status?"

## What you need

The registration number or the mobile number linked to PM-KISAN, and the user's own presence to enter the OTP and captcha.
Ask which instalment is missing.

## Steps

1. Open https://pmkisan.gov.in in the OpenClaw browser.
2. Find the Know Your Status or beneficiary status option on the home page.
3. Ask the user for the registration number, or use the option for finding it with a mobile number if the page offers one. The user types the captcha and any OTP.
4. Read the status lines: instalments paid, any line that says eKYC, land seeding or Aadhaar verification is pending or failed.
5. If eKYC is pending, tell the user the options shown on the page (OTP eKYC on the portal, or biometric eKYC at a common service centre) and let them choose.
6. If the status shows an Aadhaar or bank mismatch, tell the user to correct it with the bank or through the edit option on the page, and not to share the OTP with anyone.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the registration number, full Aadhaar or bank account; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the status in one sentence. Then the pending item and the exact link or place to fix it.

## Sources

https://pmkisan.gov.in
