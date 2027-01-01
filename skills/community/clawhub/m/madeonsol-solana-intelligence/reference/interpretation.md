# Reading Solana answers

One rule covers most of this: unknown stays unknown. A failed or missing input is reported as `null`, `unknown` or a named status. Pass it on to the user as unknown.

## Contents

- [Every answer](#every-answer)
- [Token risk](#token-risk)
- [Holders and bundles](#holders-and-bundles)
- [Buyer quality](#buyer-quality)
- [Sell quotes](#sell-quotes)
- [Wallets](#wallets)
- [Trade history](#trade-history)
- [Signals and rules](#signals-and-rules)

## Every answer

- `data_status` on a single token and `degraded_fields` on a batch name the parts that could not be read.
- `as_of` on a token is the time of the answer. For the age of the price, read `price_observed_at`, `price_age_seconds` and `price_is_stale`. If `price_is_stale` is `null`, the age is unknown.
- `kol_activity.status: unavailable` means the figures could not be read. It does not mean that no KOL traded.
- Some lists cover a fixed top group and not every token. Look for `universe`, `scan` and `has_more`.

## Token risk

`GET /api/v1/tokens/{mint}/risk`

- `risk_score` runs from 0 to 100 and higher is riskier. The Robinhood Chain score runs the other way. Never compare the two.
- `band` is `safe`, `caution` or `danger`. It is never `safe` while `assessment.status` is `incomplete` or while a mint or freeze authority is active.
- `assessment.unknown_inputs` lists inputs that should exist but could not be read. `assessment.not_assessed` lists what is not measured for this token. Neither is good news.
- With an incomplete assessment the score can still go up or down when the missing inputs are known.
- `token_supply_burn_detected` means tokens were burned. It says nothing about the liquidity pool.
- For the liquidity pool, read `inputs.lp_burn_status` and `inputs.lp_shares`. `unknown` is not evidence of a burn or a lock.
- `dev.transfer_status: suspected` means the developer's balance is lower than the recorded trades explain. It can also be a sale that was not recorded.
- A 503 with `code: risk_inputs_unavailable` means no score was given. Retry later. It is not a verdict.

## Holders and bundles

- `GET /api/v1/tokens/{mint}/holders` leaves pools, bonding curves and burn addresses out of the concentration shares and lists them in `excluded`. PRO sees the first 10 holders, ULTRA 50, BUSINESS 100. The shares are the same on every plan.
- `holder_count` can be `null` for very large tokens. `source.census_fallback_reason` says why.
- `GET /api/v1/tokens/{mint}/bundle` looks at the first 20 buyers. `GET /api/v1/tokens/{mint}/bundles` lists every slot in the last 1, 6 or 24 hours in which at least 3 wallets bought. On busy tokens unrelated buyers share a slot, so a cluster is evidence and not proof.
- `bundled_pct_of_supply_now` in `GET /api/v1/tokens/{mint}/bundle-share` is `null` when the wallet set or the balances are incomplete.

## Buyer quality

`GET /api/v1/tokens/{mint}/buyer-quality`

- `confidence: insufficient_data` means no buyer had a usable record. The score then starts from a neutral 50, and other findings such as bundles, bots and KOLs still change it. `confidence_reason` gives the cause. Do not call the buyers good or bad.

## Sell quotes

`GET /api/v1/tokens/{mint}/sell-quote?amount=`

- `amount` is a whole number in raw token units, so multiply by 10 to the power of the token's decimals.
- `amount_out_raw` is what the seller receives after venue fees, in raw units of `quote_mint`. Use `quote_decimals` to convert it.
- A quote is a snapshot (`price_semantics: snapshot_not_guaranteed`). The sale itself can return a different amount.
- A refusal has a `reason` and all amounts are `null`. Report the reason. If `retryable` is `true`, the same request can work seconds later.
- Up to 5 venues are quoted separately. They are not combined into one route.

## Wallets

- `GET /api/v1/wallet/{address}/pnl` matches sales to the oldest purchases in a 90-day window. Tokens bought earlier have no known cost.
- `GET /api/v1/wallet/{address}/positions` is built from trades. Tokens that were sent in or out are not seen. For what the wallet really holds, use `GET /api/v1/wallet/{address}/holdings` (ULTRA).
- When `coverage.in_scope` is `false`, zero means "not recorded", not "no activity".
- `GET /api/v1/wallet/{address}/funding` starts from the day monitoring began and has no older history. A shared funder is evidence of a link, not proof of one owner. The `relationships` counts need ULTRA and are removed below it.

## Trade history

- Trades stored since 2026-10-22 19:53 UTC have no minimum size. Before that, buys below 0.05 SOL, or below $3.50 when paid in USDC or USDT, were not stored. `coverage.size_floor` repeats this in the answer.
- This older gap also affects results built on trades from before that date, such as PnL, flow, top traders and buyer quality.
- `net_sol` in `GET /api/v1/tokens/{mint}/flow` and `GET /api/v1/kol/tokens/{mint}` is SOL from sales minus SOL spent on purchases. Positive means net selling. It is not profit.
- KOL trades keep the minimum of 0.05 SOL or $3.50.
- `history.truncated: true` means older trades were requested but could not be read. Retry. It is not the end of the history.
- Candles go back 30 days on PRO. ULTRA has the full stored history. `history_clamped` and `history_outside_plan` say when this limit applied.

## Signals and rules

- Deployer tiers (`elite`, `good`, `moderate`, `rising`, `cold`) describe the past. They do not predict the next token.
- `GET /api/v1/sniper/recent` shows deploys that were seen early. A deploy counts as confirmed only when `confirmed_on_chain` is `true`.
- Copy-trade rules send signals. They do not place trades. `operational_state` says whether a rule can fire.
- Before you give weight to a signal, read `GET /api/v1/signals/{name}/performance`.
