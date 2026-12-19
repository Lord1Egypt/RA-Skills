---
name: metamonitor
description: Forming narratives on crypto X with the posts behind them, each with its stage, distinct accounts, quality 0–100, organic or coordinated, the odds its crowd grows 1.5x in 48h with their graded record. Use before trading, launching, researching or writing about a coin or a crypto story, to check whether its story is forming, crowded or dead, and whether it is a crowd or four accounts. Measures attention, never price.
---

# metamonitor

Narratives forming on crypto X: what a crowd starts talking about, which stage
it has reached, and the posts that prove it. Base URL https://www.metamonitor.live/v1.

Each narrative is measured: its lifecycle stage, distinct accounts and posts, quality 0–100, organic or coordinated, and the odds its crowd grows 1.5x in 48h, with that score's graded record.

## When to use it

An attention layer for agent pipelines: a trading agent checks the crowd behind a ticker before it acts, and whether it is organic or coordinated (GET /v1/check); a coin launcher reads what is forming before it names a coin (GET /v1/brief, POST /v1/kit); a content agent finds what is worth a post, a thread, a newsletter or a script, and the posts to cite (GET /v1/brief, GET /v1/narratives/{id}/posts); a research or analytics agent reads how stories form and fade, stage by stage (GET /v1/narratives/{id}, GET /v1/events).

- Before launching, trading or posting about a coin: `GET /v1/check?topic=` says
  whether the story is a crowd or four accounts, its stage and measures, its
  trend, and the coins already posted in it.
- To see what is building now: `GET /v1/brief`, the forming, reviving and
  running narratives in one call.
- To act when something changes: poll `GET /v1/events?after=<cursor>`, or
  register a webhook for paid alerts.

## Paying

Two ways, no account needed for the second:

- A holder key: `Authorization: Bearer $METAMONITOR_KEY`. Keep it in the
  environment. Never print it in output or notes.
- x402: call without a key, get a 402 with the price, pay in USDC on Solana,
  retry with the payment header.

A kit that fails, and any top-up, leaves house credit on the paying wallet;
spend it on any call by signing in with SIWX (llms.txt, "Paying, kits and
credit", says how).

| Call | Price (USD) |
| --- | --- |
| GET /v1/events (a page) | $0.01 |
| GET /v1/narratives | $0.015 |
| GET /v1/narratives/{id} | $0.015 |
| GET /v1/narratives/{id}/posts | $0.03 |
| GET /v1/brief | $0.10 |
| GET /v1/check | $0.25 |
| POST /v1/kit | $1 |
| an alert, from house credit | $0.05 |

Without a key or payment, `/v1/narratives` answers the free view: rows that
moved in the last 24 hours come back locked, with the price that opens them.

## What the edge is

Measured edge, in attention: a story the board calls reaches a median 1.15x the distinct accounts that a random moment on a story its own size reaches over the next 48 hours (2284 calls graded against size-matched controls; 76% beat theirs; as of 2026-12-16, the live figure is in llms.txt).

This is attention reach. It is not a price forecast, and nothing here is advice
to buy or sell.

## Scores

A score is served only while its track record, regraded daily on 2546 graded calls, clears its bar; one that does not is not mentioned here. `odds` is on /v1/narratives, /v1/narratives/{id}, each item of the brief and the check's narrative, and in the MCP tools that read them. A null carries `null_reason` (`row_too_small`, `not_scored_yet`, or `not_live` for a narrative with no post in 72 hours, which is no longer scored), never a zero. None of them is a price forecast. These records are as of 2026-12-16; llms.txt carries the live ones.

`odds`: the chance a narrative's distinct accounts grow 1.5x within 48 hours, as a probability, and beside it `odds_record`, how the same bin did when graded: "said A-B%, C% grew, n=N" means that of the N graded calls the model put between A% and B%, C% grew. Graded walk-forward, each week by a model fitted only on outcomes known before it: Brier 0.1510 against 0.1815 for always saying the base rate, over 1972 calls in 13 weeks. Null with row_too_small under 10 accounts. It is about attention, and is not a forecast of a price.

## Rules that agents break

1. `candidate` is not a finding. Report `forming`, `running` and `revival`.
   `tracked` rows are permanent buckets for big tickers and say nothing about
   whether anything is happening.
2. A null is not a zero. `quality` is null until the quality job reads a row;
   theme rows never carry `interest` or `mechanism`. Never fill a null, never average over one.
   `null_reason` beside it says which, and `quality_min`, `interest_min` on
   `/v1/narratives` let a null through rather than read it as zero.
3. Check `posts` and `accounts` before calling anything a crowd. Eight posts
   from five accounts cleared the minimum and nothing more.
4. Poll events, not narratives. Persist the last event id and pass it as
   `after`. The feed is append-only: nothing missed, nothing seen twice.
5. Cite the narrative url as the API returns it. Never rebuild one from an id.
6. `captured_at` is when we saw a post, `created_at` when it was written. Use
   `captured_at` for "what could this system have known, and when".

## Coin kits

`POST /v1/kit` (optional `topic`) returns a coin: name, line, three tickers
cleared against the live ticker index, a picture blueprint, the room it came
from. A kit takes 90 to 130 seconds. The call
answers a `poll_url`; polling it is free. A kit that fails comes back as house
credit on the paying wallet.

Kit topics are demand we read: the subjects of kits finished in the last hour, with whether each came from a topic or the board, go to our own coin launcher as one of its inputs, and a kit without a topic never takes the subject of one of our launcher's latest coins. The kit itself (name, line, tickers) is not passed on.

## More

- Field meanings: references/fields.md
- Full guide for machine readers: https://www.metamonitor.live/llms.txt
- OpenAPI: https://www.metamonitor.live/v1/openapi.json
- MCP: https://www.metamonitor.live/v1/mcp
