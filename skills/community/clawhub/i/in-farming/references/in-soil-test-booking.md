---
name: in-soil-test-booking
description: Find the nearest soil testing lab and explain how to collect and submit a soil sample (mitti jaanch kahan hogi, soil test lab, soil health card)
homepage: https://soilhealth.dac.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔬", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "te"],
        "users": ["farmers"],
        "evidence": "https://www.newsonair.gov.in/over-25-crore-soil-health-cards-distributed-to-farmers-across-country-says-govt",
        "checked": "2026-12-19",
      },
  }
---

# Get my soil tested

## When to use

- "Mitti jaanch kahan hogi?"
- "Nearest soil testing lab kahan hai?"
- "How do I get my soil tested?"
- The user sends a related document, photo or screenshot.

## What you need

The user's state and district, and the number of fields.
If the user has a login on the portal, use it for any lab or sample page.

## Steps

1. Open https://soilhealth.dac.gov.in/ in the OpenClaw browser and find the lab locator or the sample registration page.
2. Choose the state and district, then read the lab names, address and contact the page shows. If the locator fails, tell the user to check the linked page or the district agriculture office.
3. Explain sample collection as the portal or lab instructs. Ask the user to check the portal guidance for depth and pattern; do not invent them.
4. If the portal has a sample registration form, fill only what the user confirms.
5. On a captcha or OTP, ask the user to type it. If the portal is down or has changed, say so and give the link.
6. Tell the user to ask the lab for the expected date of the report and the Soil Health Card.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://soilhealth.dac.gov.in/
https://www.newsonair.gov.in/over-25-crore-soil-health-cards-distributed-to-farmers-across-country-says-govt
