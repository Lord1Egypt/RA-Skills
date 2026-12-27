---
name: in-medicine-mrp-check
description: Check if a pharmacy charged above MRP or the NPPA ceiling price for a medicine (dawai MRP, overcharge, NPPA, Pharma Sahi Daam)
homepage: https://www.nppa.gov.in/en
metadata:
  {
    "openclaw": { "emoji": "💊", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://www.nppaindia.nic.in/",
        "checked": "2026-12-19",
      },
  }
---

# Overcharge on medicine check

## When to use

- "Dawai MRP se zyada liya"
- "NPPA ceiling price kya hai is tablet ka"
- "Did the chemist overcharge me for this medicine?"

## What you need

The medicine name and strength, the pack size, the MRP printed on the strip, the price paid, and a photo of the bill. The OpenClaw browser opens the public NPPA pages.

## Steps

1. Read the bill and the strip: name, strength, batch, MRP printed, quantity, amount charged. Compare the amount charged with the printed MRP; charging above MRP is a violation to complain about.
2. Open https://www.nppa.gov.in/en in the browser and find the ceiling prices or price list for scheduled medicines. The older site nppaindia.nic.in did not respond on 2026-12-19. There is also the Pharma Sahi Daam app; there is no open API.
3. If the medicine is listed, compare the ceiling price for the unit with the price per unit charged. If you cannot find it, say so and ask the user to check in the app.
4. If the charge is above MRP or the ceiling, suggest asking the chemist to correct it, and then a complaint at https://consumerhelpline.gov.in with the bill and photo; offer `in-overcharge-mrp-complaint`.
5. Say you are not recommending any medicine; for medical questions the user must ask a doctor or pharmacist.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say charged versus MRP and ceiling price first, with the difference, then the next action.

## Sources

https://www.nppa.gov.in/en
https://consumerhelpline.gov.in
https://www.nppaindia.nic.in/
