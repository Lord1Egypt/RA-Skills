---
name: in-mbbs-abroad-check
description: Check MBBS abroad: NMC recognition, fees and FMGE screening rules for foreign medical graduates (MBBS abroad, FMGE, NMC, NBEMS).
homepage: https://www.nmc.org.in/
metadata:
  {
    "openclaw": { "emoji": "🩺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://www.mea.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# MBBS abroad check

## When to use

- "Russia mein MBBS safe hai?"
- "Is this foreign medical university recognised by NMC?"
- "FMGE pass karna zaruri hai kya?"

## What you need

The country, the university name, the course length and the fee the agent quoted. Ask the user to share the agent's brochure if there is one.

## Steps

1. Open https://www.nmc.org.in/ and search the notices for the rules on foreign medical graduates and any list of foreign universities. Read the current rules, not an old copy.
2. Check the university name against any NMC list on the page. If you cannot find it, say so and tell the user to ask NMC before paying.
3. Open https://natboard.edu.in/ and read the FMGE notice: eligibility, dates and the screening test requirement for returning graduates. Quote what the page says.
4. Explain that a degree abroad does not give the right to practise in India until the user clears the screening and registers. Do not quote pass rates unless an official page shows them.
5. Warn about agents who promise "guaranteed seat or NMC approval" and ask for large payments.
6. If a page is down, ask the user to try again later and share the link. If the layout has changed or a figure is missing, say so and point to the linked official page instead of guessing. If a captcha or login appears, ask the user to complete it themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep passport details or agent payment receipts. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. Put the key fact first, then the next action. Say what the official page shows about the university first, then the risk and next step.

## Sources

https://www.nmc.org.in/
https://natboard.edu.in/
https://www.mea.gov.in/
