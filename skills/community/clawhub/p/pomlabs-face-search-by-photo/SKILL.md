---
name: face-search-by-photo
description: "Finds social profiles and web pages where the face in a photo appears: sends one public photo link to several free search sources at once and keeps only hits whose face-match score passes a threshold. Use when the user wants to know where else a photo of a person appears online, check a profile photo for catfish or fraud, or find the source of a portrait."
license: MIT
---

# Face search by photo

One Apify Actor by Trawlyard searches several free sources for the face in a photo and returns the pages where it appears, each hit checked by a face-match model. This skill is written and maintained by Trawlyard, the author of the Actor.

## Quick reference

| | |
| --- | --- |
| Actor | `pomlabs~face-search-by-photo` |
| Price | $0.04 per search plus $0.008 per confirmed match |
| Auth | `Authorization: Bearer $APIFY_TOKEN` |
| Typical time | 8 to 20 seconds |

Prices are the ones on the Actor's page; check https://apify.com/pomlabs/face-search-by-photo if they matter to the user.

## Run it

If the Apify tools `call-actor` and `get-dataset-items` are available, call `call-actor` with `actor` set to `pomlabs/face-search-by-photo` and the input below. Otherwise use `curl` with the user's `APIFY_TOKEN` (never print it, never put it in a URL):

```bash
curl -s -X POST "https://api.apify.com/v2/acts/pomlabs~face-search-by-photo/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"imageUrl": "https://example.com/photo.jpg", "maxResults": 10}'
```

Input: `imageUrl` (public link to a photo with one clear face) or `imageBase64`; `maxResults` (default 20); `minScore` (default 0.363, the usual same-person threshold).

## Output

One row per confirmed match: `source`, `pageUrl`, `thumbnail`, `faceMatch` (0 to 1) and `siteScore`. No rows means no confirmed match, not proof that the face is not online.

## Rules

- Use it for the user's own photos, people who agreed, verification and fraud checks. Do not use it to find or harass a private person.
- Tell the user the score of each hit and that a high score is strong evidence, not proof.
- The photo is used only for the query and is not kept.
