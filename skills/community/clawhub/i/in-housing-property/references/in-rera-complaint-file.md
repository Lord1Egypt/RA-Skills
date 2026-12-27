---
name: in-rera-complaint-file
description: Prepare and file a RERA complaint against a builder for delay, defects or refund, then track it (RERA complaint, possession delay, refund)
homepage: https://maharera.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏗️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi", "mr"],
        "users": ["buyers"],
        "evidence": "https://www.freepressjournal.in/mumbai/maharera-relief-to-homebuyers-resolves-5267-complaints-between-october-2024-july-2025",
        "checked": "2026-12-19",
      },
  }
---

# File RERA complaint

## When to use

- "builder possession nahi de raha, RERA mein complaint karni hai"
- "How do I file a RERA complaint for delayed possession?"
- "Builder ne paisa wapas nahi kiya, RERA complaint kaise karun"

## What you need

The user's state, the project's RERA registration number, the builder's name, the builder-buyer or allotment agreement, payment receipts, and the dates promised and actual. The user must be logged in to their state RERA portal in the OpenClaw browser.

## Steps

1. Ask for the state. State RERA portals differ; the Maharashtra one is https://maharera.maharashtra.gov.in. For another state, ask the user for the official RERA site and check the address is a government site.
2. Read the user's agreement and receipts and write a short fact sheet: project, agreed possession date, amounts paid, what went wrong, and the relief wanted (possession with interest, refund, or fixing a defect).
3. Open the portal's complaint section in the user's logged-in browser. Find the complaint form for the user's state; the form name and fee differ by state, so read them off the page and do not quote from memory.
4. Fill each field from the fact sheet. Upload the agreement and receipts. Stop at any field you cannot fill from the user's documents and ask the user.
5. If a captcha or OTP appears, ask the user to complete it. If the portal is down or the page layout has changed, stop, tell the user, and give the portal link to retry later.
6. Show the user the full filled form and the fee. After a yes, submit, then read back the complaint number.
7. Offer to check status later with the in-rera-complaint-status skill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language. First line: whether the form was filed and the complaint number, or what is still needed. Then the next action.

## Sources

https://maharera.maharashtra.gov.in
https://www.freepressjournal.in/mumbai/maharera-relief-to-homebuyers-resolves-5267-complaints-between-october-2024-july-2025
