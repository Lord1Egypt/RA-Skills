---
name: in-warranty-register
description: Save invoice and warranty details from a photo or PDF and set expiry reminders (warranty kab khatam hoga, bill, invoice, guarantee card).
homepage: https://consumerhelpline.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🗂️" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "salaried", "urban-shoppers"],
        "evidence": "https://consumerhelpline.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Save warranty and invoice

## When to use

- "Fridge ka warranty save karo"
- "Warranty kab khatam hoga?"
- "Save this invoice and remind me before the warranty ends"

## What you need

A photo or PDF of the invoice and, if there is one, the warranty card.
Ask for a clearer photo if text is cut off.

## Steps

1. Read the document with the assistant's own OCR and pull out: product, brand, model, serial, seller, invoice number, purchase date, price and the warranty period.
2. Work out the expiry date from the purchase date and the period. If the period is not on the document, ask the user; do not assume.
3. Show the details back and ask the user to correct them. Save only after a yes.
4. Save one record per product: product, brand, model, purchase date, warranty end date, seller. Keep the original image or PDF with the record only if the user agrees.
5. Offer reminders 30 days and 7 days before expiry. Create them only after the user says yes.
6. When asked "kab khatam hoga", look up the record and give the date and the days left.
7. If the user later has a fault, point to `in-warranty-claim-guide`. For consumer rights, the National Consumer Helpline is https://consumerhelpline.gov.in/.

## Privacy

Do not save the full invoice number, the user's phone or address. For the serial, keep only the last four characters unless the user asks for the full one. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: product and warranty end date.
Then the days left and what is saved.
End with the next action, for example "Set reminders?".

## Sources

https://consumerhelpline.gov.in/
