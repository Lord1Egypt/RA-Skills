---
name: vardera-collectibles-check
version: 1.0.0
description: Check a trading card or coin listing before buying it. Send the listing's photo URLs and get the item's identity, its grade and (for cards) its price. Pay per call by card, $0.99 to $1.99, no account or API key.
metadata:
  openclaw:
    homepage: https://www.vardera.com/agents
    requires:
      bins:
        - link-cli
---

# Vardera collectibles check

Use this when your owner asks you to buy, bid on or judge a trading card or a coin from a listing. Vardera looks at the listing's photos and tells you what the item is, what condition it is in and, for cards, what it is worth, so you can compare that with the seller's title and asking price.

## What it costs

| You send | You get | Price |
| --- | --- | --- |
| Front and back of one card | Identity, grade, price, and price at that grade | $1.99 |
| One photo of up to 24 cards, or front and back photos that give a price but no grade | Identity and price of each card | $0.99 |
| One coin in one or two photos | Identity and grade (no price yet) | $0.99 |
| An item we can't identify with enough confidence | A note to try a clearer photo or another item | Free |
| Photos we can't identify an item from | The reasons | Free |

The price is quoted after we look at the photos and before you pay. Tell your owner the quoted price and get their approval before paying.

## How to call it

Cards: `POST https://api.vardera.com/cards/assessments/agents`
Coins: `POST https://api.vardera.com/coins/assessments/agents`

```json
{"images": [{"url": "https://.../front.jpg"}, {"url": "https://.../back.jpg"}]}
```

Send one or two public image URLs. No API key and no account.

If a URL can't be downloaded (some sites refuse downloads from servers), the response is `400` within about 10 seconds and nothing is charged. Send the request again with the image itself: `{"images": [{"filename": "front.jpg", "data": "<base64>"}]}`. Images must be JPEG, PNG, WebP or HEIC. A request with images inside it can be at most 4 MB (a larger one gets `413`), so resize each photo to about 1,500 pixels on its long side first. Photos sent as URLs don't count toward the 4 MB.

1. Send the request with no credential. If there is something to sell, the response is `402 Payment Required` with the price in `quote` and a payment challenge in the `WWW-Authenticate: Payment` header. `quote.tier` is `pre_grade` for a graded card ($1.99), `identity` for identity and price ($0.99) or `coin` ($0.99). If there is nothing to sell, the response is `200` with `status` `rejected` and the reasons in `issues`, and nothing is charged. Sending the same photos again gets the same answer: if `issues` asks for a different photo, send one new request with it, and stop if that is rejected too.
2. Pay the challenge and send the same request again, byte for byte, with the credential in `Authorization: Payment ...`. The response is `200` with the result and a `Payment-Receipt` header.

Pay with Stripe Link, using the Link CLI:

```
link-cli mpp pay https://api.vardera.com/cards/assessments/agents --method POST \
  --header "Content-Type: application/json" \
  --data '{"images": [{"url": "https://.../front.jpg"}, {"url": "https://.../back.jpg"}]}' \
  --context "<what you are buying and why, at least 100 characters; your owner reads it when approving>"
```

It reads the challenge and prints a link where your owner approves the amount in Link, and the command to run once they have; run that command within the quote's 10 minutes. If your owner keeps a Link balance with an approval threshold, amounts below the threshold need no approval. Send photos as URLs with the Link CLI: it fails on requests with large images inside them. Link lists the countries where agent payments work at https://docs.link.com.

Underneath, this is the Machine Payments Protocol (https://mpp.dev) with the `stripe` method: a card through a Stripe Shared Payment Token. Only pay a challenge whose method is `stripe`.

## Rules

- A quote lasts 10 minutes. After that, send the request again for a new one.
- The paid request must have exactly the body that was quoted.
- If the paid request fails or times out, send the same credential again. You are not charged twice, and a paid result can be fetched again for 24 hours.
- If a response says the payment outcome is unknown, do not pay again. Write to support@vardera.com with the quote id.
- A `429` means you are sending requests too fast or the daily limit on free quotes is reached. Wait for the time in `Retry-After`.
- For a card grade, send a straight-on front and back that fill the frame. For a raw coin, send the obverse and the reverse as two photos. For a slabbed coin, one photo with the label in view.

## Reading the result

`assessment.items[]` has one entry per item, each with `identity` and, when sold, `grade` and `valuation`. `confidence` is between 0 and 1. Empty fields are omitted.

Full reference: https://docs.vardera.com/api/cards/agents.md and https://docs.vardera.com/api/coins/agents.md
