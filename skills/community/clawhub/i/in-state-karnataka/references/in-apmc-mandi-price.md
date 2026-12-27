---
name: in-apmc-mandi-price
description: Look up daily commodity prices at Karnataka APMC mandis from Agmarknet and RAITA Mitra (mandi bhav, APMC, Raichur cotton, tomato price Kolar)
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "state-karnataka",
        "access": "public_page",
        "languages": ["kn", "en"],
        "users": ["farmers", "traders"],
        "evidence": "https://agmarknet.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Karnataka mandi prices

## When to use

- "Raichur cotton bele ivattu estu"
- "tomato price Kolar APMC"
- "Raichur mandi mein kapas ka bhav kya hai"

## What you need

The crop, the mandi or district, and the date (today by default).

## Steps

1. Open https://agmarknet.gov.in and use its price search by state (Karnataka), commodity and market. Read the minimum, maximum and modal price per quintal and the date.
2. For a second source, check https://krishimaratavahini.kar.nic.in (RAITA Mitra); the entry notes this URL did not respond on the 2026-12-19 check.
3. data.gov.in also lists the mandi price dataset at https://data.gov.in; it needs a public API key, so use it only if the user has one.
4. If the market has no price for today, show the latest date available and say so. If a captcha appears, ask the user to solve it. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.
5. State that prices are reported by the mandi and can differ from the price the user is offered.

## Privacy

Do not keep personal numbers from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://agmarknet.gov.in
https://data.gov.in
https://krishimaratavahini.kar.nic.in
