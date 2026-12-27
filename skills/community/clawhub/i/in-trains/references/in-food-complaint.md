---
name: in-food-complaint
description: Report overcharging or bad food on a train on Rail Madad and compare with the menu rate list (food complaint, overcharging, chai rate, catering)
homepage: https://railmadad.indianrailways.gov.in
metadata:
  {
    "openclaw": { "emoji": "🍛", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.deccanherald.com/amp/story/india%2Frailways-received-over-40-lakh-calls-on-its-helpline-numbers-in-5-years-govt-963954.html",
        "checked": "2026-12-19",
      },
  }
---

# Train food overcharging or quality complaint

## When to use

- "chai 20 ki di, rate kya hai?"
- "Train me khana kharab tha, complaint karni hai"
- "Pantry car overcharged me, what is the official rate?"

## What you need

The PNR, train number, date, what was bought and the price paid, a bill or photo if there is one, and the user's mobile number for the OTP.

## Steps

1. Open the IRCTC catering page from https://www.irctc.co.in and find the menu rate list for the train type. If the page layout has changed, read the menu labels and pick the one for catering or tariff.
2. Compare the item and price the user paid with the list. Say whether it was above the list price. If the item is not on the list, say so.
3. Ask the user if they want to file a complaint. Open https://railmadad.indianrailways.gov.in in the OpenClaw browser and ask the user to sign in or give the mobile number for an OTP.
4. Choose the complaint type for food or catering. Fill PNR, train, date, the item, price paid, and a short factual description. Attach the bill photo only if the user sends it.
5. Stop at the review page and show the text. If a captcha or OTP appears, ask the user. If the site is down, tell the user to try later or use the helpline on the page.
6. After filing, read the complaint reference and give it to the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: whether the price was over the list. Then the complaint draft or the filed reference.

## Sources

https://railmadad.indianrailways.gov.in
https://www.irctc.co.in
https://www.deccanherald.com/amp/story/india%2Frailways-received-over-40-lakh-calls-on-its-helpline-numbers-in-5-years-govt-963954.html
