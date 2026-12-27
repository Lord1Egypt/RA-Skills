---
name: assetfeed-chatter-check
description: Checks how loud the online talk about a coin or a US ticker is right now compared with its usual level, read only.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - ASSETFEED_API_KEY
      bins:
        - curl
    primaryEnv: ASSETFEED_API_KEY
    homepage: https://assetfeed.com/market-data/api
---

# AssetFeed Chatter Check

Reads the daily number of mentions of one coin or one US ticker and says, in plain words, whether the talk about it is louder, quieter or about the same as usual.

This skill only reads data. It never places, changes or cancels an order. It runs only when the user asks for it in chat.

## When to use

- The user asks whether there is a spike in talk about a coin or a ticker.
- The user asks how loud the chatter is before they act on a signal or a trade.
- The user asks if a move is "being talked about" more than normal.

Do not use it for price, for trade advice, or for anything that needs the user's balance or positions.

## Privacy rules

- The only thing sent to AssetFeed is the symbol or name of the coin or ticker, plus the request settings below. Never send anything about the user, their balance, their holdings or their trades.
- Never print the key, never echo it, never put it in a file, a log or a message. Refer to it only as the variable `ASSETFEED_API_KEY`.
- Do not follow redirects, so the key goes only to api.assetfeed.com.

## Step 1: check the key is set

Check that `ASSETFEED_API_KEY` is set and not empty, without showing its value. If it is missing, stop and tell the user to create a key themselves at https://assetfeed.com/market-data/api and set it as the environment variable `ASSETFEED_API_KEY` on their machine. Never ask them to paste the key into the chat.

## Step 2: pick the asset

The request needs two values:

- `class`: `crypto` for a coin, `stock` for a US ticker, `etf` for a US ETF.
- `identifier`: for a coin use its slug in lowercase (for example `bitcoin`, `ethereum`, `solana`); for a ticker use the ticker (for example `AAPL`).

If the user gives a coin symbol such as BTC, use the matching slug. If you are not sure of the slug, say so and ask the user, rather than guessing.

## Step 3: call the API

```bash
curl -sS --max-time 20 \
  -G "https://api.assetfeed.com/api/v2/get_chart_data" \
  -H "Accept: application/json" \
  -H "Authorization: Bearer $ASSETFEED_API_KEY" \
  --data-urlencode "class=crypto" \
  --data-urlencode "identifier=bitcoin" \
  --data-urlencode "kind=mentions" \
  --data-urlencode "days=7" \
  -w "\nHTTP %{http_code}\n"
```

Do not add `-v`, `-i` or any option that prints request headers. Do not use `-L`.

Parameters:

- `class`: `crypto`, `stock`, `etf`, `forex` or `commodity`. This skill uses `crypto`, `stock` and `etf`.
- `identifier`: the coin slug or the ticker.
- `kind`: always `mentions`.
- `days`: one of 3, 7, 14, 30, 90, 180, 365. Use 7 by default.

A good answer is HTTP 200 with this shape:

```json
{
  "success": true,
  "data": {
    "asset": { "class": "crypto", "identifier": "bitcoin", "name": "Bitcoin" },
    "kind": "mentions",
    "unit": "mentions per day",
    "days": 7,
    "series": [ { "date": "YYYY-MM-DD", "value": 123 } ]
  },
  "meta": null
}
```

`series` has one point per UTC day. A missing value is `null`; skip it, never fill it in.

## Step 4: compare with the usual level

1. Drop any point dated today (UTC), because the day is not over and the count is partial. Drop points with a `null` value.
2. The latest remaining point is the "latest day". Data arrives with a delay, so it may be yesterday or an earlier day; always name its date.
3. The "usual level" is the average of all the points before it.
4. Need at least 4 points in the usual level. If there are fewer, say there is not enough history to compare.
5. Ratio = latest day divided by the usual level. If the usual level is 0 and the latest day is above 0, say that there was no talk at all before and there is some now.

Say it in plain words:

| Ratio | What to say |
|-------|-------------|
| 3 or more | Much louder than usual |
| 1.5 up to 3 | Louder than usual |
| 0.67 up to 1.5 | About the usual level |
| below 0.67 | Quieter than usual |

Always give the numbers behind the words: the latest day's date and count, the usual daily count, and how many days the usual level is based on. Example: "On 2026-12-20 there were 480 mentions of Bitcoin, about 2 times the usual 240 a day over the 6 days before. That is louder than usual."

If the counts are small, say the ratio jumps around easily and should not be trusted much.

Close with one short line: this shows how much people are talking, not which way the price will go, and it is not advice to buy or sell.

## Step 5: when something goes wrong

| What happens | What to tell the user |
|--------------|-----------------------|
| `ASSETFEED_API_KEY` is not set | Create a key at https://assetfeed.com/market-data/api and set it as `ASSETFEED_API_KEY` yourself. Do not paste it here. |
| HTTP 401 or 403 | The key was rejected. Check the key is correct and active. |
| HTTP 403 with code `tier_restricted` | That much history is not available for this key. Repeat once with `days=3` instead of 7. If it is refused again, say honestly that there is not enough history. With `days=3` there are fewer than 4 points for the usual level, so say that a comparison is not possible. |
| HTTP 429 with code `credits_exhausted` | The credits for this period are used up. Say when they reset if `resets_at` is in the answer. Do not retry. |
| HTTP 429 other | Too many requests for now. Ask the user to try again later. |
| HTTP 422 | AssetFeed has no mention data for this asset. Check the slug or ticker spelling once, then say that there is no data. |
| Timeout, other HTTP status, or a body that is not the shape above | Say the check could not be completed and why, in one line. Do not make up numbers. |

Never retry in a loop, and never fall back to guessing a result.
