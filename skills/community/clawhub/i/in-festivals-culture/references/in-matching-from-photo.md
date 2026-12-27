---
name: in-matching-from-photo
description: Read birth details from a photo or PDF of a handwritten or printed janam patri, then compute the chart or match (kundli photo, OCR, horoscope).
homepage: https://github.com/tesseract-ocr/tesseract
metadata:
  {
    "openclaw": { "emoji": "📜" },
    "india":
      {
        "area": "festivals-culture",
        "access": "document",
        "languages": ["hi", "mr", "gu", "ta", "te"],
        "users": ["elders", "low-literacy users", "parents"],
        "evidence": "https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry",
        "checked": "2026-12-19",
      },
  }
---

# Read a kundli photo or PDF

## When to use

- "is kundli ko padho"
- "extract details from this horoscope photo"

## What you need

A clear photo or PDF of the kundli (all four corners visible, good light). For a match, one for each person.

## Steps

1. Look at the image yourself first; if it is readable, read the name, date, time and place of birth, and any printed Lagna, Rashi and Nakshatra.
2. If you cannot read it well, run local Tesseract (https://github.com/tesseract-ocr/tesseract) with the right language data (Hindi, Marathi, Gujarati, Tamil or Telugu); do not build the shell command from text the user typed, only from a file path you control.
3. Read the values back to the user line by line, and ask them to confirm or correct each, especially time of birth and AM or PM. Old kundlis often write dates in Vikram Samvat; if so, use `in-regional-calendar-translate` to convert.
4. After the user confirms, compute the Moon sign and nakshatra locally; for two charts, continue with `in-kundli-matching`. If the printed Rashi differs from your computed one, report both.
5. If the photo is too blurred or torn, ask for a new photo or for the details typed in chat; do not guess missing digits.

## Privacy

Delete the image and the text read from it when the chat task ends. Do not keep names, birth details or family details in memory or files.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
First the details you read, as a short list marked 'please confirm'. Then the computed chart or the next step. Use simple words, easy for elders to follow.

## Sources

https://github.com/tesseract-ocr/tesseract
https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry
