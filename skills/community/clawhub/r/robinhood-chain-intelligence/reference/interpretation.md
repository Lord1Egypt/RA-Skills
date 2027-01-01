# Reading Robinhood Chain answers

One rule covers most of this: unknown stays unknown. A failed or missing input is reported as `null`, `unknown` or a named status. Pass it on to the user as unknown.

## Contents

- [Token risk](#token-risk)
- [Who controls the liquidity](#who-controls-the-liquidity)
- [Price and liquidity](#price-and-liquidity)
- [Sell quotes](#sell-quotes)
- [Holders and top traders](#holders-and-top-traders)
- [Wallets](#wallets)
- [Locks and liquidity events](#locks-and-liquidity-events)
- [Deployers, KOLs and rules](#deployers-kols-and-rules)

## Token risk

`GET /api/v1/rhc/tokens/{address}/risk`

- `score` runs from 0 to 100 and higher is safer. The Solana score runs the other way. Never compare the two.
- `band` is `low`, `medium`, `high`, `critical` or `unknown`. An incomplete assessment gives `unknown`. `assessment.unknown_inputs` says what is missing.
- `sellability.sellable: yes` means a simulated sale worked for the tested route, amount and block, with a fresh test wallet. It does not prove that an existing holder can sell.
- `sellability.sellable: unknown` means the route could not be tested. `reason_code` says why. It is not a honeypot verdict.
- `buy_tax_bps` and `sell_tax_bps` are in units of 0.01 percent. `null` or a missing field means not measured, not zero tax.
- An owner or mint function that was not found does not prove that there is no special control.

## Who controls the liquidity

Read `liquidity.lp_custody` together with `custody_coverage`, which says what was checked.

| Value | Meaning |
|---|---|
| `burned` | The checked position is at a burn address: at least 99 percent of the shares of a v2 pool, or the launch position of a v3 or v4 pool |
| `locked` | The checked position or shares are in a proven lock. This says nothing about how much value they hold |
| `curve_locked` | The token is on an active bonding curve that holds the reserve. The reserve moves when the token graduates |
| `at_risk` | It is shown that much of the liquidity can be removed, for example because one ordinary wallet holds more than half of it |
| `no_liquidity` | The checked pool is empty. Other pools of the token were not checked |
| `unknown` | None of these could be proven. It is not evidence of a lock and not evidence of a plan to remove liquidity |

The result describes the checked pool and position only. Name them from `custody_coverage`, together with its `reason`. If the answer has `custody_detail`, it gives the burned and locked shares.

## Price and liquidity

- `liquidity_status` is `available`, `verified_zero` or `unavailable`. Only `verified_zero` means an empty pool.
- With `liquidity_basis: v4_virtual_ceiling` the liquidity figure is an upper limit and not a measured balance.
- `price_age_seconds` and `price_is_stale` say how old the price is.
- `GET /api/v1/rhc/tokens/{address}/peak-history` starts at 2026-07-15. If `observed_covers_full_history` is `false`, an earlier peak is possible.
- `GET /api/v1/rhc/tokens/{address}/candles` gives the full available history on PRO.

## Sell quotes

`GET /api/v1/rhc/tokens/{address}/sell-quote?amount=`

- `amount` is a whole number in raw token units, so multiply by 10 to the power of the token's decimals.
- The sale is simulated on each known venue at one block, `as_of_block`. `amount_out_raw` is in raw units of `quote_address`. The zero address means ETH.
- A quote is a snapshot (`price_semantics: snapshot_not_guaranteed`). The sale itself can return a different amount.
- A refusal has a `reason` and all amounts are `null`. Report the reason. Retry only if `retryable` is `true`.
- Up to 5 venues are quoted separately. They are not combined into one route.

## Holders and top traders

- `GET /api/v1/rhc/tokens/{address}/holders` lists pools and burn addresses too, marked with `is_pool` and `is_burn`. The concentration figures leave them out. A page has up to 50 holders on PRO and 200 on ULTRA. Pass `next_after` back as `after` for the next page.
- If `verified` is `false`, read `unverified_reason` and do not present the shares as facts.
- `GET /api/v1/rhc/tokens/{address}/top-traders` ranks by net ETH, which is not profit. Realized profit is in the separate `fifo` part. It can be computed in the background: poll `GET /api/v1/rhc/fifo-jobs/{job_key}`.
- `GET /api/v1/rhc/tokens/{address}/early-buyers` is computed periodically. See `computed_at`. An empty list for a new token means "not computed yet".

## Wallets

- Profit and loss matches sales to the oldest purchases in a 90-day window. Trades can be linked to a wallet from 2026-07-18.
- Open positions in `GET /api/v1/rhc/wallet/{address}/pnl` come from trades and are not checked balances. `GET /api/v1/rhc/wallet/{address}/positions` checks them on chain.

| `holding_status` | Meaning |
|---|---|
| `HELD` | The balance is confirmed |
| `PARTIALLY_REDUCED` | Part of the tokens left without a recorded sale |
| `TRANSFERRED_OR_DISPOSED` | The tokens are gone without a recorded sale. This is not a realized loss |
| `EXTERNAL_INFLOW` | The wallet holds more than it bought. The cost of the extra part is unknown |
| `BALANCE_UNVERIFIED` | The balance could not be read, so the value is unknown |

- For the value of the holdings, use `summary.holdings.verified_value_eth`.
- Some wallets are smart contract accounts. An address is not always one person.
- `GET /api/v1/rhc/wallet/{address}/funding` starts from the day monitoring began. ETH moved inside a contract call is not seen. A shared funder is evidence of a link, not proof of one owner. The `relationships` counts need ULTRA.

## Locks and liquidity events

- Lock data shows when a lock was created and when tokens unlock. Withdrawals are not tracked, so `withdrawn` is `null`. A lock in the list does not prove that the tokens are still there.
- A lock on liquidity shares is something different from a lock on the token. The answer counts them separately as `lp_lock_count` and `token_lock_count`.
- `GET /api/v1/rhc/lp-events` shows removals unless you pass `action=add`, `action=pool_created` or `action=all`. The data starts at 2026-08-05.
- Not every removal is a rug pull. Look at the size and at `provider_is_token_deployer`. The `provider` is often a router contract and not a person.

## Deployers, KOLs and rules

- Deployer tiers are `elite`, `good`, `neutral` and `spammer`. They describe the past and do not predict the next token. They differ from the Solana tiers.
- `net_eth` in KOL lists is ETH spent on purchases minus ETH from sales, so positive means net buying. It is not profit. In `flow`, `top-traders` and `alpha-wallets` the sign is the other way: positive means more ETH came from sales.
- Copy-trade rules send signals. They do not place trades. `operational_state` says whether a rule can fire.
