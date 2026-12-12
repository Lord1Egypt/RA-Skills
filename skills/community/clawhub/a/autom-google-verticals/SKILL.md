---
name: autom-google-verticals
description: Search Google News, Maps, Images, Videos, Shopping and Jobs, and get Google autocomplete suggestions, with the Autom SERP API. Use when the user wants recent headlines, local businesses, images, videos, product offers or job listings from Google rather than general web results.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - AUTOM_API_KEY
      bins:
        - curl
    primaryEnv: AUTOM_API_KEY
    envVars:
      - name: AUTOM_API_KEY
        required: true
        description: Autom API key, created at https://app.autom.dev. Autom is a paid API and each search spends credits.
    homepage: https://autom.dev
---

# Google verticals with Autom

Autom returns Google's vertical result pages (News, Maps, Images, Videos, Shopping, Jobs, Autocomplete) as JSON. For general web results, use the agent's `web_search` tool instead.

## Calling the API

Every endpoint is a GET on `https://api.autom.dev` with the key in the `x-api-key` header. Pass parameters with `--data-urlencode` so queries with spaces or accents are encoded:

```bash
curl -sS -G "https://api.autom.dev/v1/google/news" \
  -H "x-api-key: $AUTOM_API_KEY" \
  --data-urlencode "query=electric vehicles" \
  --data-urlencode "gl=us" \
  --data-urlencode "hl=en"
```

| The user wants | Endpoint | Useful parameters |
| --- | --- | --- |
| Recent headlines on a topic or company | `/v1/google/news` | `query`, `page`, `num`, `gl`, `hl` |
| Local businesses, addresses, opening hours | `/v1/google/maps` | `query`, `page`, `ll` (map center such as `@48.8566,2.3522,60m`), `gl`, `hl` |
| Images | `/v1/google/images` | `query`, `page`, `safe` |
| Videos | `/v1/google/videos` | `query`, `page` (required, start at `1`) |
| Product offers and prices from merchants | `/v1/google/shopping` | `query`, `page`, `location` |
| Job listings | `/v1/google/jobs` | `query`, `location`, `next_page_token` from the previous page |
| Autocomplete suggestions, keyword ideas | `/v1/google/search/autocomplete` | `query`, `cp` (cursor position) |
| A valid `location` value | `/v1/finder/google-locations` | `query` |
| Country or language codes for `gl` and `hl` | `/v1/finder/google-countries`, `/v1/finder/google-languages` | `query` |
| Remaining credits | `/v1/usage` | none |

`gl` is a two-letter country code (`us`, `fr`, `de`) and `hl` a language code (`en`, `fr`). Set them from the user's country or language when they give one; results differ a lot between countries. `location` takes a readable place such as `Paris, France`; look it up with the locations finder when unsure.

## Rules

- Each search costs 1 credit; the finder endpoints are free. Fetch the first page, then ask before paging further or running many searches in a row.
- Read the key only from `AUTOM_API_KEY`. Never print it, write it to a file, or put it in a URL.
- Report only what the response contains. Do not invent prices, opening hours, salaries or dates, and give the source link of each result you cite.
- Maps results are public business listings. Do not use them to look up private individuals.
- On `401`, ask the user to check `AUTOM_API_KEY`. On a credits error, say the account is out of credits and point to https://app.autom.dev. On `429`, wait a few seconds and retry once.
