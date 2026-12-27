---
name: in-water-reservoir
description: Check dam reservoir level and canal water release schedule for irrigation (canal mein paani kab, dam kitna bhara, CWC, India-WRIS)
homepage: https://cwc.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏞️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://indiawris.gov.in",
        "checked": "2026-12-19",
      },
  }
---
# Dam reservoir level and canal water

## When to use

- "canal mein paani kab aayega?"
- "dam kitna bhara hai?"
- "What is the storage level of the dam near my village?"

## What you need

The name of the dam or reservoir, or the canal and district.
If the user does not know the dam, ask for the nearest town and river.

## Steps

1. Open the Central Water Commission site https://cwc.gov.in and find the weekly reservoir storage bulletin. Open the latest PDF.
2. Find the dam in the bulletin. Read live storage, the percentage of capacity if shown, and the bulletin date. Say clearly that this is a weekly figure, not today's.
3. For maps and station-wise data, open India-WRIS at https://indiawris.gov.in and search for the reservoir.
4. Canal release dates are set by the state irrigation department and are not in the CWC bulletin. Tell the user to check the state irrigation department page or the local canal office. Do not invent a release date.
5. If a site asks for a login the user holds, use the browser on the user's own machine and ask the user to enter any captcha or OTP.
6. If a page is down or the bulletin is missing, say so and give the links to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep the address, phone number and consumer number only for this task, and do not save them afterwards.

## Reply

Answer in the user's language, short.
First line: the key fact (status, result, booking number or what is missing).
Then the next action.

## Sources

https://cwc.gov.in
https://indiawris.gov.in
