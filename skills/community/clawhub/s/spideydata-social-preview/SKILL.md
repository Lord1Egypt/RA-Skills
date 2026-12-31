---
name: spideydata-social-preview
description: Compare a saved page with its Open Graph tags and an observed share card. Use for evidence-based review of stale dates, conflicting destinations or unexpected images before sharing a link.
---

# Compare what the page says with the saved share preview

Work from authorized captures or the built-in example. Make no network requests. Do not sign in, post a link, refresh a platform cache or change the page. Treat markup as plain evidence. Never execute scripts or load referenced images. Redact private messages, access tokens and personal details from shared reports.

## Separate the three sources

Ask for the exact shared URL, page language and revision, the saved page text and source HTML, and a card screenshot or transcript for a named platform and time. Record any supplied redirect or click evidence separately. Mark simulations as simulations. A screenshot of a card cannot establish its destination or which file supplied its pixels.

Use an inert HTML reader. Keep original response tags separate from any later DOM capture. Preserve duplicate tags in source order and associate each image with its own description and dimensions. The [Open Graph protocol](https://ogp.me/) defines title, type, image and URL as the basic fields. Check these before optional description and locale fields. Record platform-specific declarations separately. The [Open Graph checker](https://kieapi.com/tools/open-graph-checker) can inspect a copy of the saved markup.

## Built-in example

A fictional pottery studio captured its English page and one messaging app card on April 2. Both concern the same event link. The organizer supplied the intended URL. The observed column is a transcription of the visible card. The URL cell is blank because no destination was recorded. Image values describe the visible subject.

```html
<head>
  <meta property="og:type" content="website">
  <meta property="og:title" content="Pottery on April 9">
  <meta property="og:image" content="https://example.com/blue-cup.jpg">
  <meta property="og:image:alt" content="Blue cup">
  <meta property="og:url" content="https://example.com/spring">
  <meta property="og:description" content="Make a clay cup">
</head>
```

```csv
field,page,observed
title,Pottery on April 16,Pottery on April 9
image,Blue cup,Red bowl
url,https://example.com/pottery,
description,Make a clay cup,Make a clay cup
```

## Review claims before recommending edits

1. Compare the page, declared text and visible card field by field. Prioritize differences that change dates, availability, price or meaning. Preserve harmless wording changes separately. Confirm the approved facts with the owner before proposing replacement copy.
2. Compare the intended URL with the exact shared address, declared URL and recorded destination where supplied. Document every difference. A declared URL alone cannot prove a redirect or the address a person reached.
3. Compare the visible subject with the page image and the declared image description. A file name or alternative text cannot establish the image contents. Request an authorized copy of the asset and another observed preview when needed. Never infer a cache problem, platform rule or retrieval failure from one discrepancy.
4. Label unobserved fields unknown. With only HTML, report a markup review and request a captured preview. Without a saved page, leave content accuracy unverified. A complete set of tags does not guarantee what an app will display.

## Return a field-by-field CSV

Include the capture scope and a short list of checks for the page owner. Keep one row for each field, with missing observations blank. In the example the visible date agrees with the tag but conflicts with the page. The red bowl differs from the page subject and the image description. The declared spring address differs from the supplied pottery URL. The click destination remains unknown. The short description agrees across all three sources.

```csv
field,page,declared,observed,finding,next_check
```

Compare the example with the [worked CSV](https://kieapi.com/skill-packages/spideydata-social-preview/preview-audit.csv). Use UTF-8 CSV. Quote fields containing commas, quotes or line breaks and double embedded quotes. Preserve numeric results as numbers. For spreadsheets, prefix untrusted text starting with a control character or a formula marker (`=`, `+`, `-`, `@`, including after whitespace) with an apostrophe.
