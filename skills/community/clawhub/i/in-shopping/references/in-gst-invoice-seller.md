---
name: in-gst-invoice-seller
description: Make a GST tax invoice for a small shopkeeper from the user's details (GST bill, tax invoice, GSTIN, HSN, CGST SGST IGST)
homepage: https://einvoice1.gst.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["shopkeepers"],
        "evidence": "https://www.gst.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Generate GST invoice for sale

## When to use

- "GST bill banao"
- "Customer ke liye invoice chahiye, 5 items"
- "Make a GST invoice for a sale in my own state"

## What you need

The seller's name, address and GSTIN; the buyer's name, address, and GSTIN if any; invoice number and date; each item with description, HSN or SAC, quantity, rate, discount, and GST rate; and the place of supply. Ask for what is missing.

## Steps

1. Collect the details above. Ask whether the seller is registered under GST; an unregistered seller cannot charge GST and should issue a bill of supply.
2. Decide the tax type from the places: same state means CGST and SGST halves; different state means IGST. Use the GST rate the user gives or the one printed on the product bill; if unsure, ask the user to check the rate on https://www.gst.gov.in/ or with their accountant.
3. Build the invoice in plain text or a table: invoice number, date, seller and buyer details, items, taxable value, tax by type, round-off, and total in figures and words.
4. Check the arithmetic and that the invoice number is unique and in sequence. Show the draft and let the user correct it.
5. E-invoicing on the IRP at https://einvoice1.gst.gov.in applies only above a turnover limit; tell the user to check the limit on the GST portal. Do not upload or generate an IRN yourself.
6. Give the final invoice text for the user to print or send. Do not file returns.

## Privacy

Keep the seller's and buyer's GSTIN and phone only in this chat. Do not save customer lists.

## Reply

Reply in the user's language, short. Give the invoice total and tax split first, then the full invoice, then anything the user must still confirm.

## Sources

https://www.gst.gov.in/
https://einvoice1.gst.gov.in
