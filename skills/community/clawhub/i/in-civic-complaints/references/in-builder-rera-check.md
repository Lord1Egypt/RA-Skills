---
name: in-builder-rera-check
description: Check if a builder's project is RERA registered and see its promised possession date (RERA number check, project registration, MahaRERA)
homepage: https://maharera.maharashtra.gov.in/projects-search-result
metadata:
  {
    "openclaw": { "emoji": "🏢", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["homebuyers"],
        "evidence": "https://maharera.maharashtra.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check builder and project RERA registration

## When to use

- "Is this project RERA registered?"
- "Is project ka RERA number check karo"
- "Possession date kya likhi hai RERA me"

## What you need

State, project name, builder name or RERA registration number.
If the number is missing, ask for it or for the project name and city.

## Steps

1. Choose the state RERA site. For Maharashtra open https://maharera.maharashtra.gov.in/projects-search-result in the browser. For other states there is no open API; ask the user for the state and the official RERA site, and say you could not confirm it.
2. Search by RERA number first, then by project name.
3. Read: registration number, promoter, status (registered, lapsed, revoked), proposed completion date, and any extension shown.
4. If the project is not found, say so and suggest checking the spelling and the number; do not say it is fake.
5. Many search pages ask for a captcha. Ask the user to type it. If the page is down or has changed, give the link and ask the user to check it themselves.
6. If the user then wants to complain, offer `in-builder-rera`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://maharera.maharashtra.gov.in/
https://maharera.maharashtra.gov.in/projects-search-result
