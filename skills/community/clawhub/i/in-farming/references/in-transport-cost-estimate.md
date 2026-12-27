---
name: in-transport-cost-estimate
description: Estimate net price after transport, mandi fee and commission to compare selling in a nearer or farther mandi (door ki mandi, freight, commission, bhav)
homepage: https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/
metadata:
  {
    "openclaw": { "emoji": "🚛" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/",
        "checked": "2026-12-19",
      },
  }
---

# Transport and net price estimate

## When to use

- "Door ki mandi mein bechna fayde ka hoga?"
- "Kya 80 km door mandi mein bechna theek rahega?"
- "Is it worth taking my onions to a mandi 100 km away?"
- The user sends a related document, photo or screenshot.

## What you need

The crop, quantity in quintals, two or more mandis, the freight quote for each, and the mandi fee and commission if the user knows them.
Ask for the freight quote; do not guess it.

## Steps

1. Get the mandi prices per quintal for each mandi from the user or from the Agmarknet price data via `web_fetch`; if the data is not available, ask the user for the rates they were told.
2. Ask the user for the freight, loading and unloading costs. Mandi fee and commission differ by state: ask the user or tell them to check the state mandi board's page.
3. For each mandi: net price = (price x quintals) minus freight, loading, mandi fee, commission and any other cost. Show each line.
4. Say which mandi gives more, and by how much per quintal and in total.
5. Mention the risk: prices can change by the time the produce arrives, and weight loss in transit is not counted unless the user gives it.
6. If any number is missing, show the result as an estimate and name the missing number.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/
