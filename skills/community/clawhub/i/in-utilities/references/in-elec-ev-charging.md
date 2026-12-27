---
name: in-elec-ev-charging
description: Explain the EV tariff, home charger load and meter options for charging an electric vehicle at home (EV charger ghar par, EV tariff, charger connection)
homepage: https://powermin.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔌" },
    "india":
      {
        "area": "utilities",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["households", "salaried"],
        "evidence": "https://powermin.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# EV home charger connection and tariff

## When to use

- "EV charger ghar par lagwana hai"
- "Is there a separate tariff for EV charging at home?"

## What you need

The state, discom, the charger's rating in kW, and the present sanctioned load from the bill.

## Steps

1. Read the sanctioned load and tariff on the bill if sent.
2. Tell the user that EV tariffs are set by state commission orders (PDFs on the commission's site) and central guidelines are at https://powermin.gov.in. Check the exact page for the user's state; do not quote a rate unless you read it.
3. Explain the options: charge on the home meter, or take a separate EV connection or meter if the state offers one; confirm with the discom.
4. Compare charger kW with sanctioned load; if it is higher, suggest `in-elec-load-change`.
5. For a new connection, suggest `in-elec-new-connection`.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: whether a separate EV tariff is offered, or that it must be checked. Then the options and next step.

## Sources

https://powermin.gov.in
