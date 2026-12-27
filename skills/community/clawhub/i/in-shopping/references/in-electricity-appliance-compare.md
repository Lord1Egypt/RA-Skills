---
name: in-electricity-appliance-compare
description: Compare star rating, yearly power cost and warranty of a fan, AC or fridge using the BEE label (kaun sa AC kam bijli khata hai, 5 star vs 3 star)
homepage: https://www.beestarlabel.com/
metadata:
  {
    "openclaw": { "emoji": "⚡", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "urban shoppers"],
        "evidence": "https://beestarlabel.com/",
        "checked": "2026-12-19",
      },
  }
---

# Choose an appliance by star rating

## When to use

- "kaun sa AC kam bijli khata hai"
- "5 star vs 3 star"
- "Which 1.5 ton AC is cheapest to run?"

## What you need

The appliance type and size, the models to compare, the daily hours of use, and the user's electricity rate per unit from their bill.
Ask for the rate if missing.

## Steps

1. Open https://www.beestarlabel.com/ in the browser and look up each model by brand and model number. The site has no API; read the star rating and the yearly energy figure on the label.
2. If a model is not found, ask the user for a photo of the label on the product page and use that.
3. Compute the yearly cost: yearly units shown on the label, adjusted for the user's hours if the label assumes different ones, times the rate. State the assumption.
4. Add the price and warranty from the shop page. Show the extra purchase price against the saving per year and the years to break even.
5. On captcha or a changed layout, give the link and ask the user to read the figures from the label.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the electricity bill's consumer number. Keep only the unit rate while comparing.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: the cheaper model over the product's life.
Then yearly cost, price and warranty for each model.

## Sources

https://www.beestarlabel.com/
