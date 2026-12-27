---
name: in-services-police-mumbai-fir
description: Guide an online complaint or FIR on the Maharashtra Police citizen portal and track it (FIR online, e-complaint, CCTNS)
homepage: https://citizen.mahapolice.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["everyone"],
        "evidence": "https://citizen.mahapolice.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Online FIR / complaint

## When to use

- "FIR online dakhal"
- "Online FIR kaise darj karte hain"
- "How do I track my police complaint in Maharashtra?"

## What you need

What happened, when and where, names or descriptions of people involved, any evidence, and the user's login. In an emergency, tell the user to contact the police at once.

## Steps

1. If anyone is in danger, say first to contact the police immediately and not wait for the portal.
2. Open https://citizen.mahapolice.gov.in in the OpenClaw browser. There is no open API. Ask the user to log in or register, typing OTP and captcha themselves.
3. Find the e-complaint or FIR option. Say honestly that the portal may accept only certain offences online; read what the page says before filing.
4. Collect the facts in order: date, time, place, what happened, people involved. Do not add anything the user did not say.
5. Show the full text, and after approval submit. Save the acknowledgement number.
6. To track, use the portal's status or tracking option with that number.
7. Do not give legal advice; for the legal effect of a complaint, point to a lawyer or the police station.
8. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep accounts of the incident or names of people after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://citizen.mahapolice.gov.in
