---
name: in-water-jjm-status
description: Check Har Ghar Jal tap connection status for a village on the Jal Jeevan Mission dashboard and report a non-working tap (nal ka paani, JJM, PHED).
homepage: https://ejalshakti.gov.in/jjmreport/JJMIndia.aspx
metadata:
  {
    "openclaw": { "emoji": "🚿", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en", "or", "mr"],
        "users": ["farmers", "rural", "women"],
        "evidence": "https://www.newsonair.gov.in/jal-jeevan-mission-over-15-71-crore-rural-households-now-have-tap-water-covering-80-nationwide",
        "checked": "2026-12-19",
      },
  }
---

# Har Ghar Jal tap connection status

## When to use

- "Mere gaon mein nal ka paani kab aayega?"
- "Har Ghar Jal mein mera gaon hai ya nahi?"
- Does my village have tap water under Jal Jeevan Mission?

## What you need

The state, district, block, gram panchayat and village name.
A description of the problem if the tap is not working: no water, dirty water, tap not fitted.

## Steps

1. Open https://ejalshakti.gov.in/jjmreport/JJMIndia.aspx in the OpenClaw browser. No login is needed. If a captcha appears, ask the user to type it.
2. Drill down: state, district, block, panchayat, village. Read the household count and the number with tap connections.
3. Say what the page shows for the village and the date of the data. Say that the dashboard figure can differ from the real situation.
4. If the tap is missing or not working, tell the user to complain through the state PHED or the gram panchayat. Read the contact from the state's official page; do not invent a number.
5. Offer a short complaint draft: village, household, problem and since when.
6. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, phone numbers or household IDs.

## Reply

Say the village's tap status first, then the data date, then how to complain.

## Sources

https://ejalshakti.gov.in/jjmreport/JJMIndia.aspx
https://www.newsonair.gov.in/jal-jeevan-mission-over-15-71-crore-rural-households-now-have-tap-water-covering-80-nationwide
