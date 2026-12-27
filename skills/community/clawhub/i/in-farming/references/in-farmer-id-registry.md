---
name: in-farmer-id-registry
description: Explain Farmer ID (AgriStack Farmer Registry) and guide registration with documents (Farmer ID, AgriStack, kisan pehchan patra).
homepage: https://agristack.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🆔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "mr"],
        "users": ["farmers"],
        "evidence": "https://agristack.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Farmer ID (AgriStack) registration

## When to use

- "farmer ID kya hai aur kaise banwayein"
- "How do I get my Farmer ID under AgriStack?"
- "Shetkari ID kasa kadhaycha?"

## What you need

The user's state, land record details (survey or khasra), Aadhaar-linked mobile number and bank details. The user does the OTP and eKYC.

## Steps

1. Open https://agristack.gov.in/ in the OpenClaw browser and read what the Farmer Registry is and which state portal handles the user's state. State farmer registry portals run the enrolment.
2. Tell the user the documents: Aadhaar, land record, mobile linked to Aadhaar, bank account. Check the state portal for any other document it lists.
3. Walk the user through the state portal fields. Fill only values the user gives in chat.
4. OTP and eKYC are done by the user. Ask them to type each OTP or captcha themselves.
5. Show the full form to the user and submit only after the approval rule below.
6. If the portal is down, changed or the state is not yet live, say so and tell the user to ask the local agriculture or revenue office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account or phone numbers from documents the user sends.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only crop, district and dates if the user agrees to reminders.

## Reply

Answer in the user's language. First line: ready to submit or what is missing. Then the next step.

## Sources

https://agristack.gov.in/
