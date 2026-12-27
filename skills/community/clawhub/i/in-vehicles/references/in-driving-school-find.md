---
name: in-driving-school-find
description: Find accredited driving schools near you from the state transport department's list and check their accreditation (driving school near me, Vahan, RTO).
homepage: https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
metadata:
  {
    "openclaw": { "emoji": "🏫", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "women"],
        "evidence": "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml",
        "checked": "2026-12-19",
      },
  }
---

# Find an accredited driving school

## When to use

- "driving school near me"
- "Pune me accredited driving school batao"
- "accha driving school kaise dhundhe"

## What you need

The city and state, and the vehicle class (two-wheeler, car).

## Steps

1. Open the state transport department's official site through https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml by selecting the state, or ask the user for the state transport link.
2. Look for a list of accredited or approved driving schools or training centres. There is no single national list. If none is found, say so and tell the user to ask the local RTO.
3. Filter by the user's city. Give name, address and contact exactly as listed.
4. Tell the user to ask any school for its accreditation certificate before paying.
5. Do not recommend a school from a map or review site as official; if you mention one, label it unofficial.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's address; use only the city.

## Reply

Answer in the user's language. First line: how many accredited schools were found in the city. Then the list, and the next action.

## Sources

https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
