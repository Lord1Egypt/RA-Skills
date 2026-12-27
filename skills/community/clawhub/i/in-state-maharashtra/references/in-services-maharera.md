---
name: in-services-maharera
description: Check if a Maharashtra builder project is MahaRERA registered and read its details and complaints (RERA, project registration, builder)
homepage: https://maharera.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏗️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["homebuyers"],
        "evidence": "https://maharera.maharashtra.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# MahaRERA project check

## When to use

- "project RERA registered ka"
- "Kya yeh builder project RERA mein registered hai"
- "Check RERA number for this flat project"

## What you need

The project name or MahaRERA registration number, the builder name and the city. Filing a complaint needs the user's login.

## Steps

1. Open https://maharera.maharashtra.gov.in. Public project search needs no login and has no API. An older site, maharerait.mahaonline.gov.in, did not respond, so do not use it.
2. Search by project name or registration number. Ask the user to type any captcha.
3. Read: registration number, promoter, status, location, proposed completion date and any complaint or order shown. Report only what the page shows.
4. If the project is not found, say it may be unregistered or the name differs, and ask for the number from the agreement.
5. To file a complaint, the portal needs login. Only help with that when the user asks, and follow the Approval rule.
6. This is not legal advice. For disputes, point to MahaRERA's own process or a lawyer.
7. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://maharera.maharashtra.gov.in
