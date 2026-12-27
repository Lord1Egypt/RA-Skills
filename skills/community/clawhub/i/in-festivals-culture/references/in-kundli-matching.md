---
name: in-kundli-matching
description: Compute Ashtakoota guna milan (36 points), manglik status and nadi or bhakoot dosha for two people (kundli milan, shaadi, guna).
homepage: https://api.prokerala.com
metadata:
  {
    "openclaw": { "emoji": "💍" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "ta", "te", "mr"],
        "users": ["matrimony users", "parents", "women"],
        "evidence": "https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry",
        "checked": "2026-12-19",
      },
  }
---

# Kundli milan (Ashtakoota matching)

## When to use

- "shaadi ke liye kundli milan"
- "guna milan score"
- "match horoscope boy girl"

## What you need

For both people: Date of birth, exact time of birth and place of birth (city and state). If the time is unknown, say the result may change and give the range. If the user only has a kundli photo, use `in-matching-from-photo` first.

## Steps

1. Collect both sets of birth details and convert the birth time and place to the local time zone and to latitude and longitude.
2. Compute each person's Moon sign (rashi) and nakshatra with a local ephemeris such as Swiss Ephemeris.
3. Score the eight kootas with the public Ashtakoota tables: Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8, total 36.
4. Flag Nadi dosha (same nadi) and Bhakoot dosha, and check manglik status for both; say whether the doshas are cancelled under the common exceptions, and mention that traditions differ.
5. Optional cross-check: Prokerala's API at https://api.prokerala.com needs a signup and key from the user; do not use it without the user's own key. If it is unreachable, skip the cross-check.
6. Say clearly that the result is computed from tradition and is not a prediction or advice; for any life decision point to a family priest or astrologer the user trusts. Treat 18 of 36 as the commonly quoted minimum, and say that families decide for themselves.

## Privacy

Do not keep birth details, names or photos after the answer unless the user asks you to save them. Never ask for or keep a caste certificate or ID.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
First line: total guna out of 36. Then each koota score in a short list, then doshas and whether they are cancelled, then one line on what the family can do next.

## Sources

https://api.prokerala.com
https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry
