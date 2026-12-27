---
name: in-electricity-tariff-calculator
description: Estimate a Mahavitaran bill from units using the MERC tariff order (bill kiti yeil, tariff, slab, MSEDCL, MERC)
homepage: https://wss.mahadiscom.in/wss
metadata:
  {
    "openclaw": { "emoji": "🧮" },
    "india":
      {
        "area": "state-maharashtra",
        "access": "document",
        "languages": ["mr", "hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://www.mahadiscom.in/msedcl_mobile_app/",
        "checked": "2026-12-19",
      },
  }
---

# Tariff and bill estimate from MERC tariff order

## When to use

- "300 unit cha bill kiti yeil"
- The user sends a related document, photo or SMS and asks what to do next.

## What you need

Units used, the consumer category (residential, commercial and so on) and the billing month. A bill photo helps.

## Steps

1. Ask for units and category. Read the category and sanctioned load from a bill if sent.
2. Ask the user for the current MERC tariff order or Mahavitaran tariff booklet (both are public PDFs), or work from one the user sends. Read the rates for that category.
3. Work out energy charge by slab, add fixed charge, then the fuel adjustment and electricity duty as the order states. Show the arithmetic.
4. Say this is an estimate; the real bill can differ with FAC, arrears and taxes. Compare with a past bill if the user has one.
5. If no tariff order is available, say so and do not guess rates.

## Privacy

Do not keep ID numbers, mobile numbers or consumer details beyond this task unless the user agrees.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Marathi, Hindi or English).
First line: the key fact (status, amount, due date or what is needed). Then the next action in short steps.

## Sources

https://wss.mahadiscom.in/wss
https://www.mahadiscom.in/msedcl_mobile_app/
