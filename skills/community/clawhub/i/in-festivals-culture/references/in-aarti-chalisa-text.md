---
name: in-aarti-chalisa-text
description: Show aarti, chalisa or mantra text in Devanagari or your script with transliteration (Hanuman chalisa, Ganpati aarti, Gayatri mantra, shlok).
homepage: https://www.sanskritdocuments.org
metadata:
  {
    "openclaw": { "emoji": "🕉️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["hi", "mr", "ta", "bn"],
        "users": ["elders", "students", "women"],
        "evidence": "https://www.storyboard18.com/amp/how-it-works/spiritual-tourism-puts-devotional-apps-on-growth-curve-ad-spends-up-by-25-54816.htm",
        "checked": "2026-12-19",
      },
  }
---

# Aarti, chalisa and mantra text

## When to use

- "Hanuman chalisa bhejo"
- "Ganpati aarti lyrics Marathi"
- "gayatri mantra meaning"

## What you need

The name of the text (for example Hanuman Chalisa, Ganpati aarti, Gayatri mantra) and the script the user wants: Devanagari, Marathi, Tamil, Bengali or Roman.
If the name is unclear, ask which deity or occasion.

## Steps

1. Open https://www.sanskritdocuments.org in the OpenClaw browser and search for the text by its Sanskrit or Hindi name. The site refused a plain fetch with HTTP 406, so use the browser, not web_fetch.
2. Open the matching text page and copy the text in the script the user asked for. Pick a transliteration or the Devanagari version if the page offers several.
3. For a Gita verse, use https://heritage.iitk.ac.in/gitasupersite instead, or the `in-gita-verse` skill.
4. Write the text in the user's script, then a Roman transliteration line by line, then a short pronunciation note (long vowels, aspirated sounds). Add a one-line meaning only if asked or if the user said "meaning".
5. If the site is down, shows a captcha or the page layout has changed, do not guess the text from memory for long works. Give the link and tell the user to open it, or offer a short well-known verse only if you are sure of it.
6. Regional aarti (for example Ganpati aarti in Marathi) may be missing from the site. Say so and ask the user to send their own copy or a photo to transcribe.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing personal is needed. Do not keep the user's requests beyond this chat.

## Reply

Reply in the user's script, with the text first, then transliteration, then pronunciation and meaning.
Name the page you used. Keep messages short enough to read aloud.

## Sources

https://www.sanskritdocuments.org
https://heritage.iitk.ac.in/gitasupersite
