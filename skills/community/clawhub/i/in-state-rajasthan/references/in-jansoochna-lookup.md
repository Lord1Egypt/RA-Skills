---
name: in-jansoochna-lookup
description: Look up public records on Rajasthan Jan Soochna Portal: pension, MGNREGA, scholarship, beneficiaries, tenders (Jan Soochna, RTI, pension list).
homepage: https://jansoochna.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["activists", "everyone", "rural"],
        "evidence": "https://jansoochna.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Jan Soochna lookup

## When to use

- "Jan Soochna se mera pension dekho"
- "Check MGNREGA payment for my village"
- "gaon ke tender aur labharthi ki list batao"

## What you need

What to look up (pension, MGNREGA, scholarship, scheme beneficiary or tender), the district, block or ward, and the person's name or ID if searching a person. Ask if missing.

## Steps

1. Open https://jansoochna.rajasthan.gov.in in the OpenClaw browser; these are open pages.
2. Pick the category the user wants, then the district and the block or ward as the page asks.
3. Search by name or ID. If a captcha or OTP appears, stop and ask the user to type it themselves.
4. Read the rows: name, scheme, amount and date as shown. If many rows match, ask the user for the father's or husband's name to narrow down.
5. If nothing is found, say the portal shows no record; it does not prove nothing is due. Suggest the local office.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

These are public records, but do not keep other people's names or IDs after answering. Show only the last four digits of any ID.

## Reply

Answer in the user's language.
First line: the record found, with amount and date, or that none was found. Then the next action.

## Sources

https://jansoochna.rajasthan.gov.in
