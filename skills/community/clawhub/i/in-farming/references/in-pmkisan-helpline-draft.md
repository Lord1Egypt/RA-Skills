---
name: in-pmkisan-helpline-draft
description: Draft a PM-KISAN complaint for the grievance cell or CPGRAMS, for a missing instalment or a wrong record (PM Kisan complaint, shikayat, CPGRAMS).
homepage: https://pmkisan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://www.angelone.in/news/government-schemes/pm-kisan-23rd-instalment-not-received-check-status-fix-ekyc-and-raise-complaint-to-get-2-000-instalment",
        "checked": "2026-12-19",
      },
  }
---

# PM-KISAN grievance draft

## When to use

- "PM Kisan complaint kahan karein"
- "Draft a complaint, my instalment is not received"
- "Kist nahi aayi, shikayat likho"

## What you need

The registration number, the instalments missing, the status the portal shows, the bank's last four digits, and a short description.
The user types any OTP and captcha.

## Steps

1. First check the status with `in-pmkisan-status` so the complaint states the reason shown (eKYC, bank, land seeding, name mismatch).
2. Draft a short complaint: name, registration number, state and district, instalment missed, the portal status, what was tried, and the request.
3. Show the routes: the PM-KISAN portal at https://pmkisan.gov.in/ (look for its help or grievance page), or CPGRAMS at https://pgportal.gov.in. For the helpline numbers, read them off the portal's own page and say to confirm there.
4. If the user picks a portal route, open it in the OpenClaw browser, fill the draft and attach files; the user types the OTP and captcha.
5. Tell the user to save the registration or docket number and a screenshot.
6. If a page is down or has changed, say so and give the other route.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, bank or mobile numbers; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Give the draft first, then where to file it, then what to save.
Answer in the user's language.

## Sources

https://pmkisan.gov.in/
https://pgportal.gov.in
