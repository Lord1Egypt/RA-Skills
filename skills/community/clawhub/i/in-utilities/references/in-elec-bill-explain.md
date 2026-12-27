---
name: in-elec-bill-explain
description: Read an electricity bill PDF or photo and explain units, slabs, fixed charge, surcharge, duty and due date (bijli bill samjhao, बिजली बिल, discom bill)
metadata:
  {
    "openclaw": { "emoji": "💡" },
    "india":
      {
        "area": "utilities",
        "access": "document",
        "languages": ["hi", "en", "mr", "ta", "bn"],
        "users": ["elders", "households", "shopkeepers"],
        "evidence": "https://www.freepressjournal.in/amp/pune/pune-residents-outraged-over-inflated-electricity-bills-demand-action-from-msedcl",
        "checked": "2026-12-19",
      },
  }
---

# Explain my electricity bill

## When to use

- "Bijli ka bill samjhao"
- "Why is my bill so high?"
- "बिजली बिल में ये चार्ज क्या है"

## What you need

The bill as a PDF, photo or the discom SMS or email text.
If the bill is cut off, ask for the other page.

## Steps

1. Read: consumer number (last four digits only), billing period, previous and current meter reading, units used, sanctioned load, tariff category.
2. List each charge line: energy charge by slab, fixed or demand charge, fuel or power purchase adjustment surcharge, electricity duty or tax, arrears, rebates and the total.
3. Explain each line in one plain sentence. Slab rates come from the state commission order; if the bill does not show them, say to check the discom's tariff page.
4. Find the due date, the late-payment charge if printed, and the amount payable. Flag arrears, estimated readings or a meter change if the bill shows them.
5. If the bill looks wrong, suggest `in-elec-meter-fault` or `in-elec-smart-meter-dispute`.

## Privacy

Do not keep the consumer number, meter number, phone number or address from the document after the reply.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: amount due and due date. Then the charges in order, each in one line, then the next action.

## Sources

https://www.freepressjournal.in/amp/pune/pune-residents-outraged-over-inflated-electricity-bills-demand-action-from-msedcl
