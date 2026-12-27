---
name: in-voter-list-rajasthan
description: Check a name in the Rajasthan electoral roll, voter list or SIR roll and find CEO Rajasthan info (voter list me naam, EPIC, ECI)
homepage: https://electoralsearch.eci.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗳️", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["voters"],
        "evidence": "https://ceorajasthan.nic.in",
        "checked": "2026-12-19",
      },
  }
---

# Voter list in Rajasthan

## When to use

- "voter list me naam"
- "mera naam voter list me hai ya nahi"
- "Check my EPIC number in the Rajasthan roll"

## What you need

The voter's EPIC number, or name, age, relative's name and district as the search form asks. Ask for missing items.

## Steps

1. Open https://electoralsearch.eci.gov.in in the OpenClaw browser and choose search by EPIC or by details.
2. Enter the values the user gave and pick Rajasthan as the state. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the result: name, part number, polling station and constituency as shown. Report only those.
4. If not found, check spelling and try the other search type once. Then point to the Rajasthan Chief Electoral Officer page https://ceorajasthan.nic.in. The checker could not reach it on 2026-12-19, so it may be down.
5. Adding or correcting a name is a form on the official site; explain it and link the page, do not file it.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs. Do not keep EPIC numbers.

## Reply

Reply in the user's language. First line: name found or not, with the polling station. Then the next action.

## Sources

https://electoralsearch.eci.gov.in
https://ceorajasthan.nic.in
