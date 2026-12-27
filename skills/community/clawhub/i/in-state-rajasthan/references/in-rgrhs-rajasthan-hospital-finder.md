---
name: in-rgrhs-rajasthan-hospital-finder
description: Find government and private hospitals empanelled under Rajasthan health schemes in a district (cashless hospital, RGHS, Chiranjeevi, empanelled hospital)
homepage: https://health.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families"],
        "evidence": "https://health.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Empanelled hospital finder

## When to use

- "mere sheher me cashless hospital kaun sa hai?"
- "Jaipur me empanelled hospitals ki list do"
- "Which hospitals take the state health scheme card in Kota?"

## What you need

The district or town, the scheme the user holds (state health scheme card or insurance), and the treatment needed if any.
If the user describes an emergency, tell them to go to the nearest hospital or call emergency services first.

## Steps

1. Open https://health.rajasthan.gov.in in the OpenClaw browser and find the hospital lists or empanelment pages.
2. Pick the list for the user's scheme. If the page lists several, ask which card the user holds.
3. Filter by the district and read hospital names, addresses and specialities as shown.
4. Give up to five matches and say the user should call the hospital first to confirm the scheme and the treatment are covered today.
5. If the list is a PDF, read the district section only.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the number of matches in the district. Then the names, area and what to confirm by phone.

## Sources

https://health.rajasthan.gov.in
