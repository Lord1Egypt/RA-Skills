# Solana endpoints

Taken from the MadeOnSol API contract, version 1.20.0. The live contract is https://madeonsol.com/api/v1/openapi.json. If this file and the live contract disagree, the live contract wins.

"Minimum plan" is the `x-madeonsol-tier` of the operation. A higher plan always passes. FREE means any key, including a free one. Parameters and response fields are in the contract.

Placeholders: `{mint}` is a Solana token mint, `{wallet}` and `{address}` a base58 wallet address, `{name}` a signal name from `GET /api/v1/signals`, `{id}` a rule, webhook or session id. Robinhood Chain routes are in the `robinhood-chain-intelligence` skill.

## Contents

- [Requests that only read](#requests-that-only-read)
- [Requests that change something](#requests-that-change-something)

## Requests that only read

The `POST` requests in this part are batch reads or read-only research actions. They change nothing on the account, but each one uses quota.

### agent-gateway

| Request | Minimum plan | What it does |
|---|---|---|
| `POST /api/v1/agent-gateway/actions` | PRO | Six read-only, source-backed research actions |

### alpha

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/alpha/leaderboard` | FREE | Profitable non-KOL alpha wallets |
| `GET /api/v1/alpha/{wallet}` | ULTRA | Single alpha-wallet drilldown |
| `GET /api/v1/alpha/{wallet}/linked` | ULTRA | Co-trading wallets for one alpha wallet |

### copytrade

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/copytrade/subscriptions` | PRO | List copy-trade subscriptions |
| `GET /api/v1/copytrade/signals` | PRO | List matched copy-trade signals |
| `GET /api/v1/copytrade/subscriptions/{id}` | PRO | Fetch one copy-trade subscription |

### deployer-hunter

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/deployer-hunter/alerts` | FREE | Pump.fun deployer alerts |
| `GET /api/v1/deployer-hunter/{wallet}` | FREE | Single deployer profile |
| `GET /api/v1/deployer-hunter/{wallet}/tokens` | FREE | Tokens launched by one deployer |
| `GET /api/v1/deployer-hunter/{wallet}/trajectory` | FREE | Skill curve for one deployer |
| `GET /api/v1/deployer-hunter/{wallet}/as-of` | PRO | Deployer reputation as it stood on a date (point-in-time) |
| `GET /api/v1/deployer-hunter/{wallet}/rewards` | PRO | Creator-fee rewards of one deployer: collected and attributed |
| `GET /api/v1/deployer-hunter/{wallet}/activity` | PRO | Deployer activity timeline (launches, dev buys/sells/transfers, creator transfers, fees, funding) |
| `GET /api/v1/deployer-hunter/{wallet}/history` | PRO | Deployer daily reputation time-series |
| `GET /api/v1/deployer-hunter/recent-bonds` | FREE | Recently bonded pump.fun tokens |
| `GET /api/v1/deployer-hunter/leaderboard` | FREE | Deployer reputation leaderboard |
| `GET /api/v1/deployer-hunter/stats` | FREE | Deployer ecosystem stats |
| `GET /api/v1/deployer-hunter/alert-stats` | FREE | Deployer alert volume stats |
| `GET /api/v1/deployer-hunter/best-tokens` | FREE | Top tokens from graded deployers |

### exports

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/exports` | ULTRA | List monthly Parquet exports of closed months |
| `GET /api/v1/exports/file` | ULTRA | Download one archived Parquet part |

### kol

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/kol/feed` | FREE | KOL trade feed (real-time on PRO+; 5-min delay on free) |
| `GET /api/v1/kol/wallets` | FREE | Tracked KOL roster (all tiers) |
| `GET /api/v1/kol/leaderboard` | FREE | KOL PnL leaderboard |
| `GET /api/v1/kol/{wallet}` | FREE | Single KOL profile |
| `GET /api/v1/kol/{wallet}/pnl` | FREE | Per-token PnL breakdown for one KOL |
| `GET /api/v1/kol/{wallet}/timing` | FREE | Behavioral timing fingerprint for one KOL |
| `GET /api/v1/kol/alerts/recent` | PRO | Recently fired KOL alerts |
| `GET /api/v1/kol/pairs` | FREE | KOLs who frequently trade together |
| `GET /api/v1/kol/tokens/{mint}` | FREE | KOL activity on one token |
| `GET /api/v1/kol/tokens/{mint}/trades` | FREE | Every KOL trade on one token |
| `GET /api/v1/kol/tokens/{mint}/entry-order` | FREE | KOL entry order on one token |
| `GET /api/v1/kol/tokens/trending` | FREE | Trending tokens by KOL acceleration |
| `GET /api/v1/kol/coordination` | PRO | Multi-KOL coordination signals |
| `GET /api/v1/kol/coordination/alerts` | PRO | List your coordination alert rules |
| `GET /api/v1/kol/coordination/alerts/{id}` | PRO | Fetch one coordination alert rule |
| `GET /api/v1/kol/first-touches` | FREE | Recent first-KOL-touch events |
| `GET /api/v1/kol/first-touches/subscriptions` | ULTRA | List your first-touch webhook subscriptions |
| `GET /api/v1/kol/first-touches/subscriptions/{id}` | ULTRA | Fetch one first-touch subscription |
| `GET /api/v1/kol/tokens/hot` | FREE | Hot tokens by KOL attention |
| `GET /api/v1/kol/compare` | FREE | Compare 2-4 KOL wallets (5 on ULTRA) |
| `GET /api/v1/kol/scouts/leaderboard` | PRO | Scout KOL leaderboard |
| `GET /api/v1/kol/coordination/history` | PRO | Historical coordination clusters |

### manifests

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/manifests` | FREE | As-of dataset manifests (any key) |

### me

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/me` | FREE | Self-inspect quota and feature usage |

### network

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/network/landing-costs` | PRO | What landed Solana DEX transactions paid |

### price-alerts

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/price-alerts` | PRO | List your price alerts |
| `GET /api/v1/price-alerts/{id}` | PRO | Get a single price alert |
| `GET /api/v1/price-alerts/events` | PRO | Price alert event history |

### signals

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/signals/inbox` | PRO | Signal inbox: your rule signals in one ordered, resumable feed |
| `GET /api/v1/signals` | FREE | Signal Scorecard catalog |
| `GET /api/v1/signals/{name}/performance` | FREE | Out-of-sample results of one signal |

### sniper

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/sniper/recent` | ULTRA | Early deploy observations; not proof that the deploy executed |
| `GET /api/v1/sniper/by-deployer/{wallet}` | ULTRA | Recent deploys for a specific deployer |
| `GET /api/v1/sniper/watchlist` | ULTRA | List custom sniper deployer watchlist |

### status

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/status` | FREE | Public service + data-quality status |

### stream

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/stream/sessions` | PRO | List your live WebSocket sessions |

### token

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/token/trending` | FREE | Alias of /kol/tokens/trending |
| `GET /api/v1/token/hot` | FREE | Alias of /kol/tokens/hot |
| `GET /api/v1/token/{mint}` | FREE | Comprehensive per-mint snapshot |
| `POST /api/v1/token/batch` | FREE | Batch per-mint snapshot (up to 50 mints) |

### tokens

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/tokens` | PRO | Filtered token directory |
| `GET /api/v1/tokens/search` | FREE | Resolve a ticker or name to candidate mints |
| `GET /api/v1/tokens/almost-bonded` | PRO | Almost-bonded pump.fun tokens |
| `GET /api/v1/tokens/{mint}/buyer-quality` | FREE | Token buyer-quality score |
| `GET /api/v1/tokens/{mint}/flow` | PRO | Buyers, sellers, SOL flow and trades per wallet for one token |
| `GET /api/v1/tokens/{mint}/trades` | PRO | Mint-scoped trade tape (cursor-paginated raw trades) |
| `GET /api/v1/tokens/{mint}/candles` | PRO | OHLCV candles for a token |
| `POST /api/v1/tokens/batch/buyer-quality` | FREE | Batch buyer-quality scoring (up to 50 mints) |
| `GET /api/v1/tokens/{mint}/cap-table` | PRO | Token cap table |
| `GET /api/v1/tokens/{mint}/holders` | PRO | Live holders, holder count + concentration |
| `GET /api/v1/tokens/{mint}/top-traders` | PRO | Top traders on a token (by realized PnL) |
| `GET /api/v1/tokens/{mint}/risk` | PRO | Token risk / safety score |
| `GET /api/v1/tokens/{mint}/bundle-share` | PRO | Share of supply held now by all bundle wallets |
| `GET /api/v1/tokens/{mint}/insider-flow` | PRO | Net selling by creator, early buyers, bundlers and KOLs over 5 and 15 minutes |
| `GET /api/v1/tokens/{mint}/bundles` | PRO | Every coordinated buy cluster on a token, launch and later |
| `GET /api/v1/tokens/{mint}/bundle` | FREE | Token bundle intelligence |
| `GET /api/v1/tokens/{mint}/pools` | PRO | Token liquidity map (per-venue pools) |
| `GET /api/v1/tokens/{mint}/locks` | PRO | Token locks & vesting on a mint (Streamflow, Jupiter Lock, Bonfida, Smithii, Sablier) |
| `GET /api/v1/tokens/{mint}/liquidity-events` | PRO | Liquidity added to and removed from a token's pools |
| `GET /api/v1/tokens/graduations` | PRO | Tokens that graduated from their bonding curve in a past period |
| `GET /api/v1/tokens/surges` | PRO | New-token surges and revivals of dormant tokens |
| `GET /api/v1/tokens/locks` | PRO | Newest token locks & vesting contracts (all mints) |
| `GET /api/v1/tokens/unlocks` | PRO | Upcoming token unlocks (cliffs, periodic releases, final unlocks) |
| `GET /api/v1/tokens/{mint}/fee-shares` | PRO | pump.fun creator-fee sharing on a mint (who the fees are redirected to) |
| `GET /api/v1/tokens/fee-claims` | PRO | pump.fun fee-claim feed (distributions to shareholders, social-handle claims, config changes) |
| `GET /api/v1/tokens/{mint}/depth` | PRO | Token depth / price impact (per pool) |
| `POST /api/v1/tokens/batch/risk` | PRO | Batch token risk scoring (up to 50 mints) |
| `GET /api/v1/tokens/{mint}/kol-consensus` | PRO | KOL consensus snapshot for one token |
| `GET /api/v1/tokens/{mint}/as-of` | PRO | Token buyer and deployer quality as it stood at a past instant (point-in-time) |
| `GET /api/v1/tokens/{mint}/peak-history` | PRO | Peak market cap history for one token |
| `GET /api/v1/tokens/{mint}/intelligence` | PRO | Include-scoped token intelligence |
| `GET /api/v1/tokens/{mint}/buyer-cohorts` | PRO | New vs returning buyers per 5 minutes |
| `GET /api/v1/tokens/{mint}/sell-quote` | PRO | Exact sell quote per venue |

### tools

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/tools/search` | FREE | Search the public Solana & Robinhood Chain tools directory |

### wallet

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/wallet/{address}/funding` | PRO | Shared-funder evidence for a tracked wallet |
| `GET /api/v1/wallet/{address}/flags` | PRO | Point-in-time wallet flags |
| `POST /api/v1/wallet/batch/trades` | PRO | Recent trades for up to 50 wallets in one call |
| `POST /api/v1/wallet/batch/classify` | PRO | Batch wallet reputation flags (up to 100 addresses) |
| `GET /api/v1/wallet/{address}` | PRO | Wallet stats + flags + enrichments |
| `GET /api/v1/wallet/{address}/pnl` | PRO | FIFO cost-basis PnL with daily curve |
| `GET /api/v1/wallet/{address}/positions` | PRO | Open positions only (leaner /pnl slice) |
| `GET /api/v1/wallet/{address}/holdings` | ULTRA | Verified current on-chain holdings |
| `GET /api/v1/wallet/{address}/trades` | PRO | Paginated raw trades for any wallet |

### wallet-list

| Request | Minimum plan | What it does |
|---|---|---|
| `POST /api/v1/wallet-list/score` | ENTERPRISE | Custom wallet-list scoring (up to 200 addresses) |

### wallet-tracker

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/wallet-tracker/summary` | PRO | Your tracked-wallet summary |
| `GET /api/v1/wallet-tracker/trades` | PRO | Watchlist wallet trade/transfer events |
| `GET /api/v1/wallet-tracker/watchlist` | PRO | List your tracked wallets |

### webhooks

| Request | Minimum plan | What it does |
|---|---|---|
| `GET /api/v1/webhooks` | PRO | List your webhooks |
| `GET /api/v1/webhooks/{id}` | PRO | Fetch one webhook |

## Requests that change something

These create, change or delete something on the user's account, send a delivery, or replace a token. Ask the user first, every time. Never retry one automatically.

| Request | Minimum plan | What it does |
|---|---|---|
| `POST /api/v1/kol/coordination/alerts` | PRO | Create a coordination alert rule |
| `PATCH /api/v1/kol/coordination/alerts/{id}` | PRO | Update fields on a coordination alert rule |
| `DELETE /api/v1/kol/coordination/alerts/{id}` | PRO | Delete a coordination alert rule |
| `POST /api/v1/kol/first-touches/subscriptions` | ULTRA | Create a first-touch webhook subscription |
| `PATCH /api/v1/kol/first-touches/subscriptions/{id}` | ULTRA | Update fields on a first-touch subscription |
| `DELETE /api/v1/kol/first-touches/subscriptions/{id}` | ULTRA | Delete a first-touch subscription |
| `POST /api/v1/copytrade/subscriptions` | PRO | Create a copy-trade subscription |
| `POST /api/v1/price-alerts` | PRO | Create a price alert |
| `PATCH /api/v1/price-alerts/{id}` | PRO | Update a price alert |
| `DELETE /api/v1/price-alerts/{id}` | PRO | Delete a price alert |
| `POST /api/v1/sniper/watchlist` | ULTRA | Add deployer(s) to the sniper watchlist |
| `DELETE /api/v1/sniper/watchlist/{wallet}` | ULTRA | Remove a deployer from the sniper watchlist |
| `POST /api/v1/signals/inbox/ack` | PRO | Acknowledge signals up to a cursor |
| `PATCH /api/v1/copytrade/subscriptions/{id}` | PRO | Update a copy-trade subscription |
| `DELETE /api/v1/copytrade/subscriptions/{id}` | PRO | Delete a copy-trade subscription |
| `POST /api/v1/stream/token` | PRO | Get your WebSocket stream token (`{"rotate": true}` replaces it) |
| `DELETE /api/v1/stream/sessions/{id}` | PRO | Terminate a stream session |
| `POST /api/v1/wallet-tracker/watchlist` | PRO | Add a wallet to your watchlist |
| `PATCH /api/v1/wallet-tracker/watchlist/{address}` | PRO | Rename a watched wallet |
| `DELETE /api/v1/wallet-tracker/watchlist/{address}` | PRO | Remove a wallet from your watchlist |
| `POST /api/v1/webhooks` | PRO | Create a webhook |
| `PATCH /api/v1/webhooks/{id}` | PRO | Update a webhook |
| `DELETE /api/v1/webhooks/{id}` | PRO | Delete a webhook |
| `POST /api/v1/webhooks/test` | PRO | Send a test delivery |
