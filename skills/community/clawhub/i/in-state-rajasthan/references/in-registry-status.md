---
name: in-registry-status
description: Search registered documents and encumbrance (EC) details on the Rajasthan IGRS e-Panjiyan portal (registry copy, EC certificate, sale deed search)
homepage: https://igrs.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📜", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["bank loan seekers", "land buyers"],
        "evidence": "https://igrs.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Registered document and EC search

## When to use

- "registry ki copy chahiye"
- "Is plot ka EC check karna hai"
- "How do I search a registered document in Rajasthan?"

## What you need

The document number, the sub-registrar office, the year, and the property details if the user wants an EC.
Ask why they need it (bank loan, purchase or record).

## Steps

1. Open https://igrs.rajasthan.gov.in in the OpenClaw browser and find the e-Panjiyan and document search or EC service.
2. Choose the search type the user needs (document number, party name or property) as the page lists them.
3. Enter the fields the user gave: office, year, document number. The user types any captcha.
4. Read the result: document type, date, parties and the status. For an EC, read the period and the entries listed.
5. For a certified copy or a fee, read the page and tell the user the process; do not state a fee unless printed there.
6. If no match, ask the user to check the office and year and try another search type.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep party names, property addresses or document numbers after the answer.

## Reply

Answer in the user's language, short.
First line: the document found or not found. Then the key fields and how to get a certified copy.

## Sources

https://igrs.rajasthan.gov.in
