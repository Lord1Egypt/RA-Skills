---
name: polaris
description: Use the Polaris Money CLI (`polaris`) to check balances and transactions, send stablecoin payments, buy from businesses and manage subscriptions on the user's Polaris accounts. Use when the user asks about their Polaris money, balances or payments, or asks you to pay someone or buy something with Polaris.
---

# Polaris Money

Polaris Money accounts hold stablecoins (USD and EUR) on several networks. The `polaris` CLI acts on them as an AI agent the user connected: it can only see the accounts they chose, and payments are refused above the limits they set.

## Setup

1. Check the CLI is installed: `polaris --version`. If not, install it with `npm install -g @polarismoney/cli` (Node.js 20+), or prefix every command with `npx @polarismoney/cli`.
2. Check it is connected: `polaris accounts --json`. If it says the session expired or it isn't logged in, ask the user to run `polaris login` themselves. It opens their browser, where they pick the accounts and limits. Don't try to complete the login for them.

## Reading

Always pass `--json` and read the JSON; don't parse the tables.

| Command                                                                    | What it returns                                                   |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| `polaris accounts --json`                                                  | Accounts: `id`, `name`, `currency`, `balance`, `usdValue`         |
| `polaris balance <accountId> --json`                                       | Balance per `asset` and `network` (`assets`)                      |
| `polaris total [--currency USD] --json`                                    | Total across accounts                                             |
| `polaris transactions [--account <id>] [--limit 20] [--cursor <c>] --json` | Newest first; pass `nextCursor` back as `--cursor` for more       |
| `polaris payment <paymentId> --json`                                       | Status of one payment                                             |
| `polaris shop <handle or url> --json`                                      | A business's products and prices, or what a payment link asks for |
| `polaris subscriptions [--account <id>] --json`                            | Subscriptions paid from these accounts                            |

Amounts are decimal strings in the asset's units (e.g. `"12.50"`). Run `polaris --help` for the assets and networks the CLI accepts.

## Moving money

Payments are real and can't be undone. Before any command that pays, cancels or subscribes:

1. Work out the details with read commands: the account (`polaris accounts`), and which asset and network hold enough (`polaris balance <id>`).
2. Tell the user exactly what will happen: amount, asset, network, recipient or business, which account it comes from, and for subscriptions how often it renews.
3. Only after they clearly confirm, run the command with `--yes --json`. Never pass `--yes` on your own initiative.

```sh
# Send to an address
polaris pay --account <id> --to <address> --amount <n> --asset <asset> --network <network> --yes --json

# Buy a product or subscribe (find IDs with `polaris shop <handle>`)
polaris buy --account <id> --business <handle> --product <productId> [--price <priceId>] --yes --json

# Pay a payment link (--amount only when the link leaves it open)
polaris buy --account <id> --link <url> [--amount <n>] --yes --json

# Stop a subscription renewing (it stays usable until the paid period ends)
polaris unsubscribe <subscriptionId> --yes --json
```

A payment's `status` tells you what happened:

- `sent`: done; share `explorerUrl` with the user.
- `sending`: on its way; check again with `polaris payment <id> --json`.
- `pending_approval`: an account owner or teammate has to approve it in the Polaris app.
- `awaiting_signature`: the account owner must open the Polaris app to sign it.
- `rejected` or `failed`: tell the user, with `error` if present.

## When something is refused

The CLI prints `Error: …` and exits with code 1. Common causes:

- **Over a limit** (per payment or monthly): don't split the payment to get around it. Tell the user; they can raise the limit in the Polaris app under Settings › AI agents.
- **Insufficient funds:** that asset on that network doesn't hold enough. Check other networks with `polaris balance`, or tell the user.
- **Not found / not allowed:** the CLI wasn't given access to that account.
- **Session expired:** ask the user to run `polaris login` again.
