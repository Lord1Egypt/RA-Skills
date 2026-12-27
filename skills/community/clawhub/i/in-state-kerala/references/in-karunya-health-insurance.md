---
name: in-karunya-health-insurance
description: Check Karunya Arogya Suraksha (KASP) eligibility and empanelled hospitals in Kerala (KASP card, Ayushman Bharat, hospital list)
homepage: https://beneficiary.nha.gov.in
metadata:
  {
    "openclaw": {"emoji": "🏥", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["elders", "families"],
        "evidence": "https://sha.kerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Karunya Arogya Suraksha and hospital cover

## When to use

- "KASP card eligibility"
- "Karunya hospital list"
- "കാരുണ്യ ആരോഗ്യ സുരക്ഷ പദ്ധതിയിൽ ആശുപത്രി ഏതെല്ലാം?"

## What you need

The user's district, the treatment needed, and for eligibility the ration card details or the beneficiary details the page asks for.

## Steps

1. Open https://sha.kerala.gov.in in the OpenClaw browser and read the scheme page for who is covered.
2. For hospitals, find the empanelled hospital list and filter by the user's district and, if listed, the specialty.
3. For a beneficiary check, follow the link from the site to the national beneficiary portal https://beneficiary.nha.gov.in. The user enters their own mobile and OTP.
4. Read the result as shown. Do not say a treatment is or is not covered beyond what the page states; tell the user to confirm with the hospital's help desk.
5. No API exists. If a page fails, give the links and suggest asking the hospital or local body.
6. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep ration card, Aadhaar or medical details; show the last four digits only. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: eligible, not found, or could not check. Then hospitals near the user, then the next action.

## Sources

https://sha.kerala.gov.in
https://beneficiary.nha.gov.in
