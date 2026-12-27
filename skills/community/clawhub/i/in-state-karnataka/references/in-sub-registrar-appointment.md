---
name: in-sub-registrar-appointment
description: Book a Karnataka sub-registrar appointment on Kaveri and list documents for sale deed, rental or GPA (Kaveri 2.0, registration, appointment).
homepage: https://kaverionline.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏛️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["buyers", "sellers"],
        "evidence": "https://www.deccanherald.com/opinion/editorial/new-logins-for-old-governance-4119957",
        "checked": "2026-12-19",
      },
  }
---

# Sub-registrar appointment

## When to use

- "registration appointment booking"
- "sale deed ge documents"
- "Sale deed ke liye Kaveri par appointment book karna hai"

## What you need

The deed type, the sub-registrar office, the property details and the preferred date. The user signs in themselves.

## Steps

1. Open https://kaverionline.karnataka.gov.in in the OpenClaw browser. This page did not respond on the last check; if it fails, tell the user and give the link.
2. Find the document list for the deed type (sale deed, rental, GPA) on the portal and give it to the user. If it is not shown, say to check the page or ask the sub-registrar office.
3. Ask the user to sign in. Pick the office and an available slot only after the user chooses. Show all details before confirming.
4. Kaveri has had outages and delayed OTPs. If it fails, do not retry in a loop; tell the user to try later.
5. Payment of stamp duty and fees is the user's step; never enter payment details.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://kaverionline.karnataka.gov.in
