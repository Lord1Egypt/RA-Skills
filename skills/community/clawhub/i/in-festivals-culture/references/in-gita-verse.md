---
name: in-gita-verse
description: Give a Bhagavad Gita verse with its meaning in your language, or find a verse by theme (gita ka shlok, Gita 2.47, aaj ka shlok).
homepage: https://heritage.iitk.ac.in/gitasupersite
metadata:
  {
    "openclaw": { "emoji": "📖" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "ta"],
        "users": ["elders", "students", "youth"],
        "evidence": "https://www.storyboard18.com/amp/how-it-works/spiritual-tourism-puts-devotional-apps-on-growth-curve-ad-spends-up-by-25-54816.htm",
        "checked": "2026-12-19",
      },
  }
---

# Bhagavad Gita verse of the day

## When to use

- "gita ka shlok"
- "Gita chapter 2 verse 47 meaning"
- "aaj ka shlok"

## What you need

A chapter and verse, or a theme (for example karma, stress, duty). For "aaj ka shlok", pick one verse and say which.

## Steps

1. For a named verse, fetch https://vedicscriptures.github.io/bhagavad-gita/<chapter>/<verse>/ with web_fetch, for example https://vedicscriptures.github.io/bhagavad-gita/1/1/. Use only a chapter number from 1 to 18 and a verse number that you checked are digits.
2. Read the Sanskrit text, the transliteration and the Hindi or English meaning from the returned JSON. Give the verse in Devanagari with a Roman transliteration.
3. For a theme, pick one to three verses you are sure of, then fetch each to verify the text before showing it.
4. If that API fails, use the Gita Supersite https://heritage.iitk.ac.in/gitasupersite in the browser or link it. The older bhagavadgita.io API link is dead; do not use it.
5. Give the meaning in the user's language in your own words, and label it as a simple explanation. Different commentators read verses differently.

## Privacy

Nothing personal is needed. Do not keep the user's requests beyond this chat.

## Reply

Reply in the user's language. First line: chapter and verse number.
Then the Sanskrit, transliteration and a short meaning.

## Sources

https://vedicscriptures.github.io/bhagavad-gita/1/1/
https://heritage.iitk.ac.in/gitasupersite
