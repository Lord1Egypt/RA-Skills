---
name: in-services-tenant-verification
description: Submit tenant details to Maharashtra Police for tenant verification as a landlord (tenant verification form, tenant police intimation)
homepage: https://citizen.mahapolice.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏘️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["landlords"],
        "evidence": "https://citizen.mahapolice.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Tenant police intimation

## When to use

- "tenant verification form"
- "Kirayedar ki police verification kaise hogi"
- "Landlord tenant intimation form kasa bharaycha"

## What you need

The landlord's login, the tenant's name, permanent address and ID details, the rented property address, the agreement date, and a tenant photo or ID scan if the form asks.

## Steps

1. Open https://citizen.mahapolice.gov.in in the OpenClaw browser and ask the landlord to log in, typing OTP and captcha themselves.
2. Find the tenant verification or tenant intimation option. If it is not on the portal, say so and tell the user to ask the local police station.
3. Fill landlord, property, tenant and agreement fields from the user's documents. Ask for anything missing.
4. Upload the documents the form asks for. Never ask for more than the form needs.
5. Show the full summary, and after approval submit. Save the acknowledgement number.
6. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the tenant's ID details or address after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://citizen.mahapolice.gov.in
