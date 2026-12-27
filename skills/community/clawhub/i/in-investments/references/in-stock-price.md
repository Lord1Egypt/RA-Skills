---
name: in-stock-price
description: Explain a listed Indian stock's price, PE ratio and 52-week range in plain words from public quote pages (share price, NSE, BSE, PE, 52 week high low)
homepage: https://www.nseindia.com/
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "investments",
        "access": "guide",
        "languages": ["hi", "en"],
        "users": ["investors", "students"],
        "evidence": "https://www.nseindia.com/",
        "checked": "2026-12-19",
      },
  }
---

# Stock price and basic fundamentals

## When to use

- "Reliance ka share price"
- "TCS kharidna chahiye?"
- "What is the PE and 52-week range of Infosys?"
- The user sends a screenshot of a quote page or a broker app and asks what it means.

## What you need

The company name or NSE symbol.
If the user sends a screenshot, read the numbers from it.

## Steps

1. There is no free official NSE or BSE data API for individuals: a data licence is needed, and unofficial endpoints break.
   Do not claim to fetch live prices from one.
2. Send the user to the official quote page on https://www.nseindia.com/ (search the symbol in the site's search box).
   If the user pastes the numbers or a screenshot, work from those.
3. Read these fields: last price, day change, 52-week high and low, and PE if shown.
   If a field is missing, say it is missing; do not guess.
4. Explain each in plain words with an example.
   For instance, "PE 25 means you pay Rs 25 for every Rs 1 of yearly profit".
   Say where the price sits in the 52-week range, for example "near the high" or "near the low".
5. For "should I buy", do not give a buy or sell call.
   Explain what to look at (business, debt, your goal and time horizon) and suggest a SEBI-registered adviser.
6. If the page shows a captcha, is down, or has changed, tell the user and ask them to paste the numbers.

## Privacy

Do not keep the user's holdings, demat number or broker login in memory or files.

## Reply

Reply in the user's language, short.
First line: price as given, with the time or date the user's source shows.
Then PE and 52-week range in one line each, then one line of plain meaning.
Add that this is information, not advice, and prices may be delayed.

## Sources

https://www.nseindia.com/
