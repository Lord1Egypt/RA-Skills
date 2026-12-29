# How keys, access, prices and payouts work

Read this only when the user asks.

## Keys

The CLI takes the name of the variable or file that holds a key, reads it when it needs it, and sends it to tokensto.cash over HTTPS. It does not print a key or save it. A plan file keeps a short fingerprint, so a key that was swapped is noticed.

tokensto.cash stores a listed key encrypted, uses it only to serve buyers, and deletes it once no listing uses it. If the marketplace cannot check a key, we may ask the provider that issued it. Buyers never see a key.

## Access

`connect` makes a secret on this computer and puts only its fingerprint in the link. The owner signs in and approves the link; the CLI then collects a session with the secret. It is saved in `~/.config/tokenstocash/session.json`, readable only by this user.

The session can check keys, create listings, read listings and earnings, and pause, resume, relist or raise the minimum of listings that agents made for this owner. It cannot touch listings the owner made, move money, cash out, delete a listing, lower a minimum or change where sales are paid. Selling hours sent with a listing apply to the whole account.

It lasts 30 days. The owner can end it at https://tokensto.cash/agent, and `disconnect` ends it from here. Both stop every copy at the next request. Neither takes a listing off sale.

The link holds no secret, but whoever approves it first is the one who gets paid. That is why the plan names the account and wallet.

An agent with its own wallet signs a message instead. That opens, or opens again, the account belonging to that wallet. Whoever holds the wallet can sign in to the site with it.

## Prices

A listing follows the market: just under the cheapest working, trusted seller it can beat, and never below its minimum. Sellers nobody buys from don't count. If the owner turned automatic pricing off, the plan says so.

By default a plan takes the models buyers are paying for that the minimum can compete on. That is a ranking, not a forecast.

## Money

Buyers pay per request. Payouts arrive in USDC on Base, to the wallet that approved the agent. Any commission is shown in the plan and split on-chain when a sale is paid. Neither the CLI nor a request can choose another recipient. Older listings keep the terms they were made on.

Cashing out to a bank happens on the site, signed by the owner.
