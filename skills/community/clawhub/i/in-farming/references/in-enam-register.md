---
name: in-enam-register
description: Guide a farmer through eNAM registration and list the documents needed (eNAM registration, Aadhaar, passbook, mobile, mandi).
homepage: https://enam.gov.in/web/
metadata:
  {
    "openclaw": { "emoji": "📝", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "mr", "te"],
        "users": ["farmers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2251543",
        "checked": "2026-12-19",
      },
  }
---

# Register as farmer on eNAM

## When to use

- "eNAM mein registration kaise karein"
- "What documents do I need to register as a farmer on eNAM?"
- "eNAM par farmer registration ka form bharna hai"

## What you need

The user's state and nearest mandi, and the documents: Aadhaar, bank passbook or cancelled cheque, and a mobile number linked to Aadhaar.

## Steps

1. Open https://enam.gov.in/web/ in the OpenClaw browser and find the farmer registration page.
2. Tell the user the documents to keep ready: Aadhaar, bank passbook with IFSC, mobile number. Check the page for any other document it lists, such as land or mandi details.
3. Fill the form fields only with details the user gives in chat. Do not guess any value.
4. Registration needs an OTP and approval by the mandi. Ask the user to type the OTP and captcha themselves.
5. Show the full filled form to the user and submit only after the approval rule below.
6. After submission, tell the user the mandi must approve it and to note the registration number.
7. If the page is down or changed, say so and give the link to retry.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account or phone numbers from documents the user sends.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only crop, district and dates if the user agrees to reminders.

## Reply

Answer in the user's language. First line: ready to submit, or what is missing. Then the next action.

## Sources

https://enam.gov.in/web/
https://pib.gov.in/PressReleasePage.aspx?PRID=2251543
