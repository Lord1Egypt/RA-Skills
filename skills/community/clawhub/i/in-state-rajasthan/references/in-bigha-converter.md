---
name: in-bigha-converter
description: Convert Rajasthan land units, bigha and biswa, to hectare, acre and square yard (bigha biswa to hectare, pucca bigha, kachcha bigha).
homepage: https://apnakhata.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📐" },
    "india":
      {
        "area": "state-rajasthan",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["farmers", "land buyers"],
        "evidence": "https://sarkariyojana.com/rajasthan-apna-khata-jamabandi-nakal-download-bhulekh-khasra-khatauni-map/",
        "checked": "2026-12-19",
      },
  }
---

# Convert bigha and biswa to hectare

## When to use

- "2 bigha 5 biswa kitne hectare"
- "2 bigha 5 biswa kitne hectare hote hain?"
- "Convert 3 pucca bigha to square yards."
- The user sends the document or its text.

## What you need

The area in bigha and biswa, which kind of bigha (pucca or kachcha, or the local measure on the jamabandi), and the district. Ask which kind if unsure.

## Steps

1. Ask which bigha the record uses. Local bigha sizes differ by region; if the jamabandi or the user states the conversion, use that figure.
2. If no figure is given, say the bigha size varies and ask the user to read the unit table on their jamabandi or ask the patwari. Do not guess a standard size.
3. With a stated size, change biswa to bigha first (use the biswa count per bigha the user's record gives), then multiply to get square yards, and divide for hectare or acre using standard unit constants.
4. Show the working line by line and round only at the end.
5. Add that the result is for estimation and the land record governs.

## Privacy

Nothing needs to be stored. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://sarkariyojana.com/rajasthan-apna-khata-jamabandi-nakal-download-bhulekh-khasra-khatauni-map/
https://apnakhata.rajasthan.gov.in
