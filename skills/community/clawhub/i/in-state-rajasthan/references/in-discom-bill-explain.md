---
name: in-discom-bill-explain
description: Explain a JVVNL, AVVNL or JdVVNL bijli bill from a photo or PDF: units, slabs, FCA, arrears and due date (bijli bill samjhao, K number).
homepage: https://jvvnl.org
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "state-rajasthan",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://energy.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Explain my bijli bill

## When to use

- "mera bijli bill zyada kyu aaya"
- "bill samjhao"
- The user sends the document or its text.

## What you need

The bill as a PDF, a photo or its text. If it is not readable, ask for a clearer photo.

## Steps

1. Read the bill and pull out: discom name, K number, billing period, previous and current reading, units used, energy charge, fixed charge, FCA, duty, arrears, total amount and due date.
2. Compare the units with the readings: current minus previous. If they do not match, say so.
3. Explain each charge line in one plain sentence. For FCA say it is a fuel cost adjustment added to the bill.
4. If the bill is high, point to the cause on the page (more units, arrears, late fee) with the numbers.
5. If the user wants to dispute, offer the `in-bijli-complaint` skill; do not state tariff rates not on the bill. Check the discom or https://energy.rajasthan.gov.in for tariff orders.

## Privacy

Show only the last four digits of the K number; do not keep the address or phone number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://energy.rajasthan.gov.in
https://jvvnl.org
