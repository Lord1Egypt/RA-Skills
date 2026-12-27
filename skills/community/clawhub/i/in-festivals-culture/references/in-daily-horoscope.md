---
name: in-daily-horoscope
description: Give a horoscope for your moon sign for a day, week, month or year, for entertainment only (aaj ka rashifal, rashi, zodiac).
homepage: https://api.prokerala.com
metadata:
  {
    "openclaw": { "emoji": "⭐" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "mr", "bn", "ta", "te", "gu"],
        "users": ["everyone", "women", "youth"],
        "evidence": "https://india.entrepreneur.com/business-news/astro-economy-a-usd-165-mn-market-intense-competition-and-jios-arrival",
        "checked": "2026-12-19",
      },
  }
---

# Daily, weekly and monthly horoscope (rashifal)

## When to use

- "aaj ka rashifal mesh"
- "daily horoscope Scorpio"
- "आज का राशिफल कर्क"

## What you need

The user's moon sign (rashi) and the period: day, week, month or year.
If the user gives only a birth date, say the sun sign differs from the Vedic moon sign and ask for the rashi or the birth time and place.

## Steps

1. There is no free open horoscope feed. Write the reading yourself from the sign's general traits and, if an open ephemeris tool is set up (Swiss Ephemeris via pyswisseph), from the current transits. Pass only validated sign and date values to any command.
2. Keep it general and kind: mood, work, family, a lucky colour or number. Do not predict death, illness, court cases or money gains.
3. Do not tell the user to buy a stone, yantra or pooja. Do not recommend any paid astrologer.
4. Hosted horoscope APIs need a signup and a key; use one only if the user already has a key and tells you to.
5. End with the line: "This is for entertainment only, not advice."

## Privacy

Do not keep the user's birth details beyond this chat unless they ask you to.

## Reply

Reply in the user's language, in four or five short lines: the sign, the period, the reading, then the entertainment-only line.

## Sources

https://api.prokerala.com
