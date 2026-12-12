# Ads and boosts

Read [SKILL.md](../SKILL.md) first: its rules apply here, and never send a
CLI boost request without explicit budget, dates, targeting, and confirmation
from the user in the current conversation.

A boost promotes a post the workspace already published through Peal as an
ad on an ad account connected to the workspace. The ad network charges the
ad account. Peal never handles the money. On directory MCP profiles (Claude,
ChatGPT, Codex, Cursor), ad tools are hidden entirely; on extended MCP
profiles (`?provider=full`), MCP tools only read ads and pause or stop a
boost (`ads_PauseBoost_send`, `ads_StopBoost_send`) — they never start or
increase spend. The HTTP API has no ads yet; developer CLI commands follow.

## What is in place before a boost

```sh
peal ads networks
peal ads accounts
peal ads spending get --key <ad-account-id>
```

- `networks` says what this server offers of each ad network: `off`,
  `read` (accounts connect and their numbers are read) or `spend` (boosts
  too).
- Every amount is an integer in the currency's minor units, as the network
  counts them: 5000 is 50.00 EUR.
- `spending` says whether an owner allowed the account to spend through
  Peal, its monthly ceiling and what each boost commits against it.

Three things are an owner's, in person, in the web app: connecting the ad
network and its accounts, allowing an account to spend, and setting its
monthly ceiling. When one is missing, stop and tell the user. Never look
for another way.

Reading takes `ads:read`; requesting a boost `ads:spend`; stopping one
`ads:spend` or `ads:manage`. A person's sign-in also needs the scope
`workspace:ads`, beside `workspace:publish`, which they grant on purpose
when they sign in.

## Request a boost

Only with what the user said, in this conversation, for this post: the ad
account, the budget (`Daily`, an amount for each day, or `Lifetime`, one
for the whole run), the currency, the dates, the countries and ages (18 to
65), the special ad category (`none` unless the ad is about housing,
employment, financial products or politics) and, where the network asks,
who benefits and who pays. Say back what it will cost at most before
sending it.

```sh
peal ads request-boost --command-id "$IDEMPOTENCY" --boost-id <boost-id> \
  --ad-account-id <ad-account-id> --post-id <post-id> --target-id <target-id> \
  --budget '{"_tag":"Lifetime","amount":5000}' --currency EUR \
  --starts-at null --ends-at '"2026-11-20T09:00:00Z"' \
  --targeting '{"countries":["FR","BE"],"ageMin":18,"ageMax":65}' \
  --special-ad-category none --beneficiary '"Studio"' --payer '"Studio"'
```

The reply says what the boost commits, in which months, and its status.
`--command-id` is the idempotency key: after a timeout, a dropped
connection or a 5xx, send the same command with the same `--command-id`
and `--boost-id`, or read `peal ads boosts` first. Never send it again
under new ones: that can spend twice.

A boost is refused, and nothing is reserved, when it breaks Peal's rules
(each violation names the field), when no owner allowed the account to
spend, when the network does not let the account run ads now, and when the
month's ceiling has no room.

## Follow and stop

```sh
peal ads boosts --post-id <post-id>
peal ads details get --key <boost-id>
peal ads stop-boost --command-id "$IDEMPOTENCY" --boost-id <boost-id>
```

Stopping spends nothing and is safe to do when the user asks: at once when
nothing of the boost runs yet, else once the network confirms its campaign
is paused. It cannot be resumed.

## Read what ads did

```sh
peal ads campaigns --ad-account-id <ad-account-id>
peal ads account-insights --ad-account-id <ad-account-id> --since 2026-11-01 --until 2026-11-30
peal ads campaign-insights --ad-account-id <ad-account-id> --since 2026-11-01 --until 2026-11-30
peal ads post-insights --post-id <post-id>
```

Days are the ad account's calendar's, both included. Numbers are as last
read from the network. Paid numbers are part of what a platform counts on
the post: report them beside its organic counts, never added to them.
Amounts of two ad accounts may be in two currencies: never add those
either.
