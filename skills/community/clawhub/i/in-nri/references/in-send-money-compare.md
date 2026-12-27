---
name: in-send-money-compare
description: Compare fee and exchange rate for sending money to India across Wise, Remitly, banks and UPI options (remittance, send money to India, cheapest transfer).
homepage: https://docs.wise.com
metadata:
  {
    "openclaw": { "emoji": "💸" },
    "india":
      {
        "area": "nri",
        "access": "public_page",
        "languages": ["en", "hi", "ml", "bn", "ta"],
        "users": ["workers", "nris"],
        "evidence": "https://www.newsonair.gov.in/remittances-by-indians-working-abroad-scale-record-high-of-135-billion-in-fy25/",
        "checked": "2026-12-19",
      },
  }
---

# Remittance cost comparison for India

## When to use

- "Cheapest way to send 1000 USD to India?"
- "Dubai se India paise bhejne ka sabse sasta tarika?"
- "Gulf se ghar paisa bhejna hai, kaunsa tareeka acha hai?"

## What you need

The country sending from, the amount and currency, and whether the money goes to a bank account or UPI ID. The user's preferred speed.

## Steps

1. Open https://remittanceprices.worldbank.org with web_fetch and look for the corridor from the user's country to India. The site may block automated fetch; if so, say so and give the link for the user to open.
2. If Wise is considered, read the public pages at https://docs.wise.com for its price comparison data. Do not call it if it needs partner onboarding; say so instead.
3. Compare by total cost: fee plus the gap between the offered rate and the mid-market rate. Show the amount that arrives in rupees.
4. Say that the rates change by the minute and are not guaranteed. Tell the user to check the final quote on the provider's app before sending.
5. Mention that UPI-linked and bank options exist, but do not give limits or fees that are not on a page you read.
6. Never open an app or send money. The user sends the transfer.

## Privacy

Do not keep account or card numbers. Nothing needs saving.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

The cheapest option and what arrives in rupees first, then two alternatives. Say the data date.

## Sources

https://remittanceprices.worldbank.org
https://docs.wise.com
