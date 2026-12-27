---
name: in-pmkisan-status
description: Check PM-KISAN beneficiary status and instalments received, and why one is stuck (PM Kisan ka paisa aaya kya, kisan samman nidhi status, e-KYC).
homepage: https://pmkisan.gov.in/BeneficiaryStatus_New.aspx
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "te", "mr", "or"],
        "users": ["farmers"],
        "evidence": "https://www.angelone.in/news/government-schemes/pm-kisan-23rd-instalment-not-received-check-status-fix-ekyc-and-raise-complaint-to-get-2-000-instalment",
        "checked": "2026-12-19",
      },
  }
---

# PM-KISAN payment status

## When to use

- "PM Kisan ka paisa aaya kya"
- "kisan samman nidhi status"
- "Check my PM-KISAN instalment status"

## What you need

The registration number, or the Aadhaar-linked mobile number or account number, as the page allows.
The user types the captcha and any OTP.
If the registration number is lost, the page has a way to find it by mobile.

## Steps

1. Open https://pmkisan.gov.in/BeneficiaryStatus_New.aspx in the OpenClaw browser. It could not be reached in our check, so if it fails, start at https://pmkisan.gov.in/ and open Know Your Status.
2. Enter the registration number the user gives, or choose the other option the page offers. Ask the user to type the captcha and OTP.
3. Read the status: each instalment (credited, in process, rejected), the date, and the status flags such as eKYC, bank (Aadhaar) seeding and land seeding.
4. If an instalment is stuck, say which flag is not done and what fixes it: eKYC (`in-pmkisan-ekyc`), bank account seeding (the bank), land record or name mismatch (the state agriculture office). For a complaint, use `in-pmkisan-helpline-draft`.
5. Helplines in our notes are 155261 and 011-24300606; the second came from a news site, so confirm both on the official page before giving them.
6. If the portal is down or changed, say so and link the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the registration, Aadhaar or account numbers; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the latest instalment status first, then why one is stuck, then the fix.
Answer in the user's language.

## Sources

https://pmkisan.gov.in/
https://pmkisan.gov.in/BeneficiaryStatus_New.aspx
