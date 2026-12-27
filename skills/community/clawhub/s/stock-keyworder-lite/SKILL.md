---
name: stock-keyworder-lite
description: Free stock photo keywording for one image at a time — get a search-optimized title (under 200 characters) and exactly 15 ranked keywords for Adobe Stock, Pond5, Shutterstock, or similar agencies. Use when a stock contributor wants a title and keywords for a single photo before uploading.
version: 1.0.3
permissions:
  filesystem: readOnly
---

# Stock Keyworder Lite

Keywording one stock photo shouldn't take longer than shooting it. Point your agent at a photo and get back a title buyers can find, plus 15 keywords ranked from most specific to most general. Free, read-only, one image per run.

## Try it in 30 seconds

Install:

```
clawhub install stock-keyworder-lite
```

Then ask your agent:

```
Use stock-keyworder-lite on ./photo.jpg — give me the title and 15 ranked keywords.
```

## What you get back

Example output (illustrative):

**Title:** Barista Pouring Latte Art Into Ceramic Cup on Wooden Cafe Counter, Warm Morning Light

**Keywords (15, ranked):** latte art, barista pouring milk, coffee cup, cafe counter, espresso drink, ceramic mug, wooden table, morning light, coffee shop, barista hands, milk pitcher, cafe interior, hot beverage, coffee culture, hospitality

That is the whole output: one title, 15 keywords, ready to paste into your agency upload form.

## How it works

- Reads the image and lists what is literally in the frame: subject, setting, lighting, mood, colors.
- Writes one clear title under 200 characters, front-loading the primary subject. No filler words.
- Generates exactly 15 keywords, ordered most specific to most general. The first 5 are the most precise terms; the last 3 to 4 may be conceptual.

## Honest limits

- One image per run. No batch or folder processing.
- No descriptions, category suggestions, or CSV export.
- No rejection-risk scan. Check logos, faces, and trademarks yourself before submitting anywhere.
- Photos only. No video support.

## Keywording a whole shoot?

Stock Keyworder Pro is the full pipeline this Lite version samples: batch folder processing, full descriptions, 25 to 35 keyword sets, rejection-risk flags with fix guidance, per-agency tuning for Adobe Stock and Pond5, and bulk-upload CSV export. $19, one time: https://sigrix.io/skill/stock-keyworder-pro

Start with Lite on one photo. If the title and keywords are better than what you'd type yourself, Pro does the same thing for the whole folder.

## Permissions

- This skill reads a single image file and returns text. It writes nothing, uploads nothing, and submits nothing.
