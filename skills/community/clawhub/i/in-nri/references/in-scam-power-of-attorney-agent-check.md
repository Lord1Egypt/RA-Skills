---
name: in-scam-power-of-attorney-agent-check
description: Check if a CA, lawyer or property agent is registered with ICAI, the state bar or RERA before giving them power (verify CA, RERA agent, advocate check).
homepage: https://www.icai.org
metadata:
  {
    "openclaw": { "emoji": "🕵️" },
    "india":
      {
        "area": "nri",
        "access": "document",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://gulfnews.com/going-out/society/property-grab-nightmare-for-indian-expats-1.1133525",
        "checked": "2026-12-19",
      },
  }
---

# Verify local agent, CA or lawyer credentials

## When to use

- "Is this lawyer registered?"
- "Yeh agent RERA registered hai?"
- "Mera CA asli hai ya nahi, kaise check karun?"

## What you need

The professional's full name, membership or registration number, the city or state, and where they claim to be registered (ICAI, state bar council, RERA). A visiting card or letterhead can be sent.

## Steps

1. Read the card or letter and pull out the name, number, firm and claimed registration.
2. For a chartered accountant, point the user to the ICAI member search on https://www.icai.org and tell them to enter the membership number or name.
3. For a property agent or builder, point to the state RERA site, for example https://www.maharera.maharashtra.gov.in for Maharashtra. Other states have their own RERA site; ask the user to find it from the state page.
4. For a lawyer, tell the user to check the enrolment number with the State Bar Council of that state. Do not name a link you have not confirmed.
5. These lookups use captchas and have no API. Ask the user to do the lookup in their browser, or type the captcha if you are using the browser. Compare what the register shows with the card.
6. Warn about red flags: no registration number, pressure for advance cash, asking for signed blank papers or a wide POA. Suggest not giving a POA until verified.

## Privacy

Do not keep ID numbers or the card image. Show only the last four digits back.

## Reply

Verified, not found, or mismatch, first. Then what to do next. Say that being registered does not mean the person is trustworthy.

## Sources

https://www.icai.org
https://www.maharera.maharashtra.gov.in
