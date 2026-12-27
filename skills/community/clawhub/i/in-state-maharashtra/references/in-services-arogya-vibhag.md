---
name: in-services-arogya-vibhag
description: Find Maharashtra government hospitals and the 102/108 ambulance via the Public Health Department site (sarkari davakhana, ambulance, 108)
homepage: https://arogya.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households"],
        "evidence": "https://arogya.maharashtra.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Government hospital finder

## When to use

- "jawalcha sarkari davakhana"
- "Mere paas sarkari hospital kahan hai"
- "Which government hospital is near me in Pune?"

## What you need

The district, taluka or town, and the kind of care needed. In an emergency, tell the user to call 108 or 102 now and not wait for this skill.

## Steps

1. If the user describes an emergency, say first: call 108 (emergency ambulance) or 102 (mother and child ambulance) right away, then continue.
2. Open https://arogya.maharashtra.gov.in in the OpenClaw browser. Look for the hospital or facility list, directory or ambulance pages and find the user's district.
3. Read out the nearest hospitals with name, type and any contact the page shows. Quote contacts only as printed on the page.
4. If no list is found or the page is down or changed, say so and give the home page link for the user to check.
5. Do not give medical advice. For symptoms, tell the user to see a doctor.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Put the nearest hospital first, then others. Remind about 108/102 for emergencies. Put the key fact first, then the next action, and the link to check.

## Sources

https://arogya.maharashtra.gov.in
