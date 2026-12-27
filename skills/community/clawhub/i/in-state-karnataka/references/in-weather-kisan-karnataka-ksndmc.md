---
name: in-weather-kisan-karnataka-ksndmc
description: Get rain and lightning alerts for a taluk from KSNDMC and IMD for Karnataka farmers (rain forecast, thunder warning, KSNDMC, taluk).
homepage: https://ksndmc.org
metadata:
  {
    "openclaw": { "emoji": "⛈️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["farmers", "rural"],
        "evidence": "https://www.deccanherald.com/opinion/editorial/new-logins-for-old-governance-4119957",
        "checked": "2026-12-19",
      },
  }
---

# Karnataka rain and lightning alerts

## When to use

- "male yaavaga barutte"
- "thunder warning village"
- "Mere gaon mein kal baarish hogi kya? Karnataka"

## What you need

The taluk or village and district. Ask what the user needs: rain, lightning or a farm plan.

## Steps

1. Open https://ksndmc.org in the OpenClaw browser and find the rainfall and weather pages for the user's taluk. It shows pages and PDFs only; there is no API or bulk download.
2. Read the rain or lightning warning for the taluk and its date.
3. Also check https://mausam.imd.gov.in for the district warning and say which source each line comes from.
4. Give a plain-words summary and a safety line: during lightning stay indoors and away from trees. Do not predict beyond what the pages say.
5. If a page is down or the taluk is missing, say so and give the links.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://ksndmc.org
https://mausam.imd.gov.in
