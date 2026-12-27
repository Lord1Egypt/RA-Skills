---
name: in-seller-rto-return-analysis
description: Explain which products and pincodes cause high return-to-origin losses from a Shiprocket or marketplace export (RTO, return rate, COD, pincode).
metadata:
  {
    "openclaw": { "emoji": "📦" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["small-sellers"],
        "evidence": "https://www.ibef.org/industry/ecommerce",
        "checked": "2026-12-19",
      },
  }
---

# RTO and return analysis for sellers

## When to use

- "RTO kyun zyada hai"
- "Which pincode returns the most?"
- "Meri COD orders ka RTO check karo"

## What you need

An export of orders from the user's Shiprocket or marketplace panel (CSV or Excel) with at least: product, pincode or city, payment type (COD or prepaid), status and the RTO or return reason.
Ask the user to download it; you cannot log in for them.

## Steps

1. Open the file and list the column headers. Map them by meaning: product, pincode, payment mode, order status, return reason, shipping cost.
2. Count total shipped orders and total RTO or returned orders. Report the RTO rate as a percentage of shipped.
3. Group by product, then by pincode, then by payment mode (COD against prepaid). Show the top five of each by RTO count, with the rate and the number of orders so small samples are not over-read.
4. Group by the return reason if present: customer not available, refused, wrong address, damaged, size or quality.
5. Give only what the data shows. If a pincode has fewer than ten orders, say the sample is too small to judge.
6. Suggest actions that follow from the numbers, such as confirming COD orders by phone, stopping COD for the worst pincodes, or fixing a product listing. Say these are options, not guarantees.
7. If the export lacks pincode or reason columns, say what is missing and ask for a fuller export.

## Privacy

Do not keep buyer names, phone numbers or addresses. Keep only counts per product and pincode for the current analysis.

## Reply

Answer in the user's language.
First line: overall RTO rate and the biggest cause.
Then a short table of worst products and pincodes.
End with the next action.

## Sources

https://www.ibef.org/industry/ecommerce
