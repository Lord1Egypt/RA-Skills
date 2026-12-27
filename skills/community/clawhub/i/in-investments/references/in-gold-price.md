---
name: in-gold-price
description: Give today's city-wise gold and silver price, 22K and 24K, and sense-check making charges (aaj sone ka bhav, gold rate, silver rate, IBJA, MCX).
homepage: https://www.mcxindia.com/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "te", "ml"],
        "users": ["households", "shopkeepers", "women"],
        "evidence": "https://ibjarates.com/",
        "checked": "2026-12-19",
      },
  }
---

# Today's gold and silver price

## When to use

- "aaj sone ka bhav"
- "gold rate in Chennai"
- "Aaj 22 carat ka rate kya hai aur making charge kitna jodna chahiye?"

## What you need

The city, the purity (22K or 24K), and the weight if the user wants a price for jewellery.
If no city is given, ask for it.

## Steps

1. Open https://ibjarates.com/ in the OpenClaw browser and read the displayed rates and the date and time shown. There is no open API.
2. Read the 24K, 22K and silver rates. IBJA rates are a national benchmark and do not include GST or making charges; say this. If the user needs city-wise rates, say that the retail rate in their city can differ and ask the jeweller for the live rate.
3. For exchange prices, https://www.mcxindia.com/ has the gold and silver futures prices; read them only if the user asks about futures or the exchange price.
4. If the page shows a captcha, is down or looks changed, say so and give the link instead of quoting an old number.
5. If the user gives a jeweller's quote, compare: price per gram against the benchmark, then the making charge and GST as they appear in the quote. Do not name a standard making charge percentage; it varies by jeweller.
6. Ask for a HUID-hallmarked piece before buying; the check is in the `in-hallmark-verify` skill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's city or purchase amounts after the chat.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the 24K and 22K rate per gram or per 10 grams as the page states it, with its date and time. Then silver, then a note on what the rate excludes.

## Sources

https://ibjarates.com/
https://www.mcxindia.com/
