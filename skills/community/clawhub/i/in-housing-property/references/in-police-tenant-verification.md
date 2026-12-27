---
name: in-police-tenant-verification
description: Help a landlord or tenant complete police verification of a tenant on a state police citizen portal (tenant verification, Delhi Police, Maharashtra)
homepage: https://citizen.mahapolice.gov.in
metadata:
  {
    "openclaw": { "emoji": "🛡️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["landlords", "tenants"],
        "evidence": "https://delhipolice.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Tenant police verification

## When to use

- "Tenant verification form kaise bhare Delhi police"
- "Landlord ko tenant ki police verification karani hai"
- "How do I submit tenant verification on the Maharashtra police portal?"

## What you need

The state and city, the landlord's and tenant's names, the property address, the tenant's permanent address and ID, and photos or ID scans if the portal asks for them.

## Steps

1. Ask the state and city. Portals differ. Examples: https://delhipolice.gov.in (Delhi) and https://citizen.mahapolice.gov.in (Maharashtra). For other states, ask the user for the official police citizen portal.
2. Open the portal in the OpenClaw browser and find the tenant or servant verification service under the citizen services.
3. Fill only what the user gave: landlord details, tenant details, property address, tenancy start date. Leave unknown fields blank and ask.
4. Upload files only when the user sends them. Do not describe or guess ID numbers.
5. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
6. Before submitting, show every field and wait for the approval below.
7. After submitting, read out the acknowledgement number the portal shows.
8. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the tenant's ID numbers, photos or addresses after the chat. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: submitted or what is missing, with the acknowledgement number. Then the next action, for example collect the certificate when issued.

## Sources

https://delhipolice.gov.in
https://citizen.mahapolice.gov.in
