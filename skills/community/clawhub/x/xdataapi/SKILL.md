---
name: xdataapi
description: Read public X (Twitter) data with the xdataapi.io REST API and curl - profiles, posts, threads, replies, quotes, retweeters, followers and search with x.com operators. Use when a task needs what someone posted on X, who follows whom, how a post was received, or what X says about a topic. Read-only. Needs an xdataapi.io API key (paid service with free starter credits).
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - XDATAAPI_KEY
      bins:
        - curl
    primaryEnv: XDATAAPI_KEY
    envVars:
      - name: XDATAAPI_KEY
        required: true
        description: API key from https://xdataapi.io/dashboard/keys
    emoji: "📊"
    homepage: https://xdataapi.io/docs
---

# xdataapi: public X (Twitter) data

Read-only access to public X data through `https://api.xdataapi.io`. There is no posting, no liking,
no direct messages and no private data. Protected accounts are not readable.

## Account and cost

This skill calls a paid service. The user needs an account at https://xdataapi.io: sign-up is free
and gives 1,000 credits once; after that, prepaid packs start at $10 for 80,000 credits
(https://xdataapi.io/pricing). Credits do not expire.

One tweet or one profile returned costs 1 credit. A follower or following entry costs 0.1, a follower
id 0.02, a retweeter 0.5. Empty results and failed requests (any status other than 200) cost nothing.
Every response has `credits_charged` and `balance_remaining`. Before a read that can return thousands
of items, check the balance with `GET /v1/me` and tell the user what the plan will cost.

## Calling the API

Send the key in the `x-api-key` header. Never print the key or put it in a URL.

```bash
curl -sS "https://api.xdataapi.io/v1/users/nasa" -H "x-api-key: $XDATAAPI_KEY"
```

| Job | Request |
|---|---|
| Key, balance, rate limit | `GET /v1/me` |
| Profile by handle | `GET /v1/users/{handle}` |
| Profile by numeric id | `GET /v1/users/id/{id}` |
| Many profiles (up to 100) | `POST /v1/users/batch` with `{"handles": ["x", "github"]}` or `{"ids": [...]}` |
| Latest posts of a user | `GET /v1/users/{handle}/tweets?count=20` |
| Latest posts of many users (up to 50 ids) | `POST /v1/users/tweets/batch` with `{"ids": ["783214"], "count": 3}` |
| Posts that mention a user | `GET /v1/users/{handle}/mentions?count=20` |
| Followers / following | `GET /v1/users/{handle}/followers?count=100`, `.../following` |
| Follower ids only | `GET /v1/users/{handle}/followers/ids` |
| Handle lookup | `GET /v1/users/typeahead?q=open` |
| Search | `GET /v1/tweets/search?q=...&count=20` (`product=Latest` by default) |
| One post | `GET /v1/tweets/{id}` |
| Many posts (up to 100 ids) | `POST /v1/tweets/batch` with `{"ids": ["20", "21"]}` |
| Thread with replies | `GET /v1/tweets/{id}/thread` |
| Direct replies | `GET /v1/tweets/{id}/replies` |
| Quotes / retweeters | `GET /v1/tweets/{id}/quotes`, `GET /v1/tweets/{id}/retweeters` |

POST bodies need `-H "content-type: application/json" -d '{...}'`. URL-encode the search query
(`curl -G --data-urlencode "q=..."`).

## Keep reads cheap

- Batch: one `POST /v1/users/batch` with ten handles costs the same credits as ten single reads, in
  one request.
- `count` decides the bill. Start small. Lists return `next_cursor`; pass it back as `cursor` only
  while the answer is still missing. A page without `next_cursor` is the last one.
- `fresh=true` re-reads X and costs double. Leave it off unless the data must be seconds old.

## Search operators

`q` takes the operators of the x.com search box: `from:handle`, `to:handle`,
`since:YYYY-MM-DD`, `until:YYYY-MM-DD`, `min_faves:N`, `min_retweets:N`, `lang:en`,
`"exact phrase"`, `a OR b`, `-term`, `-filter:replies`, `filter:links`, `filter:media`.

```bash
curl -sS -G "https://api.xdataapi.io/v1/tweets/search" -H "x-api-key: $XDATAAPI_KEY" \
  --data-urlencode 'q="model context protocol" min_faves:50 lang:en since:2026-12-01' \
  --data-urlencode "count=10"
```

## Errors

| Status | Meaning | Do |
|---|---|---|
| 401 | missing or revoked key | check `XDATAAPI_KEY` |
| 402 | balance is zero | tell the user to buy a pack at the `top_up_url` in the error |
| 404 | no such user or tweet, or it is protected | stop |
| 429 | over a rate limit | wait the `retry-after` seconds |
| 502, 503 | short failure on X's side or ours | retry up to 3 times with 2, 4, 8 s waits |

Docs: https://xdataapi.io/docs. Status: https://xdataapi.io/status. Support: hello@xdataapi.io.
