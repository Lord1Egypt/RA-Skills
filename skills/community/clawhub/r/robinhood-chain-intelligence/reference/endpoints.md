# Robinhood Chain endpoints

Taken from the MadeOnSol API contract, version 1.20.0. The live contract is https://madeonsol.com/api/v1/rhc/openapi.json. If this file and the live contract disagree, the live contract wins.

"Minimum plan" is the `x-madeonsol-tier` of the operation. A higher plan always passes. FREE means any key, including a free one. Parameters and response fields are in the contract.

Placeholders: `{address}` is a `0x` token or wallet address, `{wallet}` a `0x` KOL wallet, `{id}` a rule or webhook id, `{job_key}` a value returned by the top-traders route. Several routes are aliases of another route; prefer the one the alias names.

## Contents

- [Requests that only read](#requests-that-only-read)
- [Requests that change something](#requests-that-change-something)

## Requests that only read

The `POST` requests in this part are batch reads or read-only research actions. They change nothing on the account, but each one uses quota.

### alpha

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/alpha/leaderboard` | PRO | Alias of /rhc/alpha-wallets |

### alpha-wallets

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/alpha-wallets` | PRO | Smart-money wallet ranking on Robinhood Chain |

### copytrade

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/copytrade/subscriptions` | PRO | List RHC copy-trade rules |
| `GET /api/v1/rhc/copytrade/subscriptions/{id}` | PRO | Get one RHC copy-trade rule |
| `GET /api/v1/rhc/copytrade/signals` | PRO | RHC copy-trade fire history |

### deployer-hunter

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/deployer-hunter/leaderboard` | FREE | Deployer reputation leaderboard on Robinhood Chain |
| `GET /api/v1/rhc/deployer-hunter/alerts` | FREE | Deployer signal alert feed on Robinhood Chain |
| `GET /api/v1/rhc/deployer-hunter/recent-bonds` | FREE | Recent graduations on Robinhood Chain |
| `GET /api/v1/rhc/deployer-hunter/{address}/activity` | PRO | A Robinhood Chain developer's launches and own-token buys/sells as one timeline |
| `GET /api/v1/rhc/deployer-hunter/{address}` | FREE | Single deployer profile on Robinhood Chain |
| `GET /api/v1/rhc/deployer-hunter/{address}/history` | PRO | Deployer token-deploy history on Robinhood Chain |
| `GET /api/v1/rhc/deployer-hunter/{address}/trajectory` | FREE | Is this RHC deployer getting better or worse? |
| `GET /api/v1/rhc/deployer-hunter/{address}/tokens` | FREE | Full paginated launch history for one RHC deployer |
| `GET /api/v1/rhc/deployer-hunter/best-tokens` | FREE | Top launches from reputable RHC deployers |
| `GET /api/v1/rhc/deployer-hunter/stats` | FREE | Chain-wide RHC deployer reputation census |

### equities

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/equities` | FREE | Tokenized stocks & ETFs on Robinhood Chain |

### fifo-jobs

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/fifo-jobs/{job_key}` | PRO | Poll a queued top-traders FIFO computation on Robinhood Chain |

### kol

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/kol/feed` | FREE | KOL trade feed on Robinhood Chain |
| `GET /api/v1/rhc/kol/scouts/leaderboard` | PRO | Scout KOL leaderboard on Robinhood Chain |
| `GET /api/v1/rhc/kol/leaderboard` | FREE | KOL activity leaderboard on Robinhood Chain |
| `GET /api/v1/rhc/kol/hot-tokens` | FREE | Tokens bought by 2 or more KOLs |
| `GET /api/v1/rhc/kol/coordination` | FREE | KOL coordination / consensus clustering on Robinhood Chain |
| `GET /api/v1/rhc/kol/first-touches` | FREE | Earliest KOL entry per token on Robinhood Chain |
| `GET /api/v1/rhc/kol/{wallet}` | FREE | Single KOL profile on Robinhood Chain |
| `GET /api/v1/rhc/kol/tokens/hot` | FREE | Alias of /rhc/kol/hot-tokens |
| `GET /api/v1/rhc/kol/coordination/alerts` | PRO | List RHC coordination rules |
| `GET /api/v1/rhc/kol/coordination/alerts/{id}` | PRO | Get one RHC coordination rule |
| `GET /api/v1/rhc/kol/first-touches/subscriptions` | ULTRA | List RHC first-touch subscriptions |
| `GET /api/v1/rhc/kol/first-touches/subscriptions/{id}` | ULTRA | Get one RHC first-touch subscription |

### lp-events

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/lp-events` | PRO | Liquidity removals by default; `action=add`, `pool_created` or `all` for the rest |

### price-alerts

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/price-alerts` | PRO | List RHC price alerts |
| `GET /api/v1/rhc/price-alerts/{id}` | PRO | Get one RHC price alert |
| `GET /api/v1/rhc/price-alerts/events` | PRO | RHC price-alert fire history |

### token

| Request | Minimum plan | What it does |
|---|---|---|
| `POST /api/v1/rhc/token/batch` | FREE | Up to 50 Robinhood Chain tokens in one call |
| `GET /api/v1/rhc/token/{address}` | FREE | Alias of /rhc/tokens/{address} |

### tokens

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/tokens/hot` | FREE | Alias of /rhc/kol/hot-tokens |
| `GET /api/v1/rhc/tokens/trending` | FREE | Alias of /rhc/kol/hot-tokens |
| `GET /api/v1/rhc/tokens/new` | PRO | Alias of /rhc/tokens?sort=newest |
| `GET /api/v1/rhc/tokens/recent` | PRO | Alias of /rhc/tokens?sort=newest |
| `GET /api/v1/rhc/tokens` | PRO | Robinhood Chain token discovery |
| `GET /api/v1/rhc/tokens/{address}` | FREE | Robinhood Chain token bundle |
| `GET /api/v1/rhc/tokens/{address}/candles` | PRO | OHLC candles on Robinhood Chain |
| `GET /api/v1/rhc/tokens/{address}/kol-consensus` | PRO | KOL consensus on a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/buyer-quality` | FREE | Early-buyer quality on a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/bundle-share` | PRO | Share of supply held now by all bundle wallets on a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/bundles` | PRO | Every coordinated buy cluster on a Robinhood Chain token, launch and later |
| `GET /api/v1/rhc/tokens/{address}/bundle` | FREE | Launch-bundle detection on a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/top-traders` | PRO | Top traders of a Robinhood Chain token, ranked by observed net ETH flow |
| `GET /api/v1/rhc/tokens/{address}/flow` | PRO | Net buy/sell flow by trader cohort on a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/peak-history` | PRO | Peak market cap, drawdown and high-water curve for a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/risk` | PRO | EVM-native risk assessment for a Robinhood Chain token |
| `GET /api/v1/rhc/tokens/{address}/kol-trades` | FREE | Every KOL trade on one Robinhood Chain token, with optional current balances |
| `GET /api/v1/rhc/tokens/{address}/early-buyers` | PRO | First buyers of a Robinhood Chain token, and whether they still hold |
| `GET /api/v1/rhc/tokens/{address}/holders` | PRO | Holder set and concentration for a Robinhood Chain token |
| `POST /api/v1/rhc/tokens/batch/buyer-quality` | FREE | Early-buyer quality for up to 20 RHC tokens |
| `GET /api/v1/rhc/tokens/locks` | PRO | Newest token lock and vesting contracts, all tokens |
| `GET /api/v1/rhc/tokens/{address}/locks` | PRO | Locks and vesting on one token, with next unlock and 7 and 30 day schedule |
| `GET /api/v1/rhc/tokens/unlocks` | PRO | Upcoming unlock events across all active RHC lock / vesting contracts |
| `GET /api/v1/rhc/tokens/{address}/lp-events` | PRO | Alias of /rhc/lp-events?token= |
| `GET /api/v1/rhc/tokens/{address}/trades` | PRO | Alias of /rhc/trades?token= |
| `GET /api/v1/rhc/tokens/{address}/intelligence` | PRO | Include-scoped token intelligence |
| `GET /api/v1/rhc/tokens/{address}/sell-quote` | PRO | Exact Robinhood Chain sell quote per venue |

### trades

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/trades` | PRO | Robinhood Chain DEX trade tape |

### wallet

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/wallet/{address}` | PRO | Wallet profile on Robinhood Chain |
| `GET /api/v1/rhc/wallet/{address}/funding` | PRO | Robinhood Chain shared-funder evidence for a tracked wallet |
| `GET /api/v1/rhc/wallet/{address}/pnl` | PRO | Observed trading profit on Robinhood Chain |
| `GET /api/v1/rhc/wallet/{address}/positions` | PRO | Open positions on Robinhood Chain |
| `GET /api/v1/rhc/wallet/{address}/trades` | PRO | One wallet's Robinhood Chain trade tape |

### wallet-tracker

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/rhc/wallet-tracker/watchlist` | PRO | List tracked Robinhood Chain wallets |
| `GET /api/v1/rhc/wallet-tracker/summary` | PRO | Activity summary across your tracked Robinhood Chain wallets |
| `GET /api/v1/rhc/wallet-tracker/trades` | PRO | Merged trade feed across your tracked Robinhood Chain wallets |

### shared with Solana

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/me` | FREE | Self-inspect quota and feature usage |
| `GET /api/v1/signals/inbox` | PRO | Signal inbox: your rule signals in one ordered, resumable feed |
| `GET /api/v1/status` | FREE | Public service + data-quality status |
| `GET /api/v1/stream/sessions` | PRO | List your live WebSocket sessions |
| `GET /api/v1/webhooks` | PRO | List your webhooks |
| `GET /api/v1/webhooks/{id}` | PRO | Fetch one webhook |
| `POST /api/v1/agent-gateway/actions` | PRO | Six read-only, source-backed research actions |

## Requests that change something

These create, change or delete something on the user's account, send a delivery, or replace a token. Ask the user first, every time. Never retry one automatically.

| Request | Minimum plan | What it does |
|---|---|---|
| `POST /api/v1/rhc/wallet-tracker/watchlist` | PRO | Add a Robinhood Chain wallet to your watchlist |
| `PATCH /api/v1/rhc/wallet-tracker/watchlist/{address}` | PRO | Relabel a tracked Robinhood Chain wallet |
| `DELETE /api/v1/rhc/wallet-tracker/watchlist/{address}` | PRO | Remove a Robinhood Chain wallet from your watchlist |
| `POST /api/v1/rhc/copytrade/subscriptions` | PRO | Create an RHC copy-trade rule |
| `PATCH /api/v1/rhc/copytrade/subscriptions/{id}` | PRO | Update an RHC copy-trade rule |
| `DELETE /api/v1/rhc/copytrade/subscriptions/{id}` | PRO | Delete an RHC copy-trade rule |
| `POST /api/v1/rhc/price-alerts` | PRO | Create an RHC price alert |
| `PATCH /api/v1/rhc/price-alerts/{id}` | PRO | Update an RHC price alert |
| `DELETE /api/v1/rhc/price-alerts/{id}` | PRO | Delete an RHC price alert |
| `POST /api/v1/rhc/kol/coordination/alerts` | PRO | Create an RHC coordination rule |
| `PATCH /api/v1/rhc/kol/coordination/alerts/{id}` | PRO | Update an RHC coordination rule |
| `DELETE /api/v1/rhc/kol/coordination/alerts/{id}` | PRO | Delete an RHC coordination rule |
| `POST /api/v1/rhc/kol/first-touches/subscriptions` | ULTRA | Create an RHC first-touch subscription |
| `PATCH /api/v1/rhc/kol/first-touches/subscriptions/{id}` | ULTRA | Update an RHC first-touch subscription |
| `DELETE /api/v1/rhc/kol/first-touches/subscriptions/{id}` | ULTRA | Delete an RHC first-touch subscription |
| `POST /api/v1/signals/inbox/ack` | PRO | Acknowledge signals up to a cursor |
| `POST /api/v1/stream/token` | PRO | Get your WebSocket stream token (`{"rotate": true}` replaces it) |
| `DELETE /api/v1/stream/sessions/{id}` | PRO | Terminate a stream session |
| `POST /api/v1/webhooks` | PRO | Create a webhook |
| `PATCH /api/v1/webhooks/{id}` | PRO | Update a webhook |
| `DELETE /api/v1/webhooks/{id}` | PRO | Delete a webhook |
| `POST /api/v1/webhooks/test` | PRO | Send a test delivery |
