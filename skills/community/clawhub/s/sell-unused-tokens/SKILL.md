---
name: sell-unused-tokens
description: Sell the user's unused AI usage (spare or expiring Claude, OpenAI, Gemini, OpenRouter or other API credit) on tokensto.cash and get them paid in USDC. Finds provider keys by name, draws up a plan, and lists what the user agrees to. Also use it to check sales and earnings, or to pause and resume listings.
license: MIT
metadata:
  author: tokensto.cash
  version: "3.0.2"
  homepage: https://tokensto.cash/skills/sell-unused-tokens
---

# Sell unused AI usage

Buyers pay to send requests through a provider key with credit to spare. You find the keys, the user agrees to a plan, and the CLI lists it. The user is paid in USDC on Base, to their own wallet.

The user does two things: press Connect on one link, and say yes to one plan. Do everything else yourself.

## Get the CLI

One file, no dependencies, Node.js 20 or later. If `scripts/tokenstocash.mjs` is beside this file, use it. Otherwise:

```bash
mkdir -p ~/.config/tokenstocash
curl -fsSL https://tokensto.cash/cli.mjs -o ~/.config/tokenstocash/cli.mjs
```

Below, `ttc` stands for `node <that file>`. It needs network access to tokensto.cash; if your shell is sandboxed, ask for it. Give `plan` and `approve` up to five minutes. Every command takes `--json`.

If you have no shell, send the user to https://tokensto.cash/start instead. They paste one key there and need nothing from you.

## Sell

**1. Find keys.** `ttc scan` lists provider keys in the environment and in this folder's `.env` files by name. It sends nothing and never shows a value. Look in another file with `--file PATH`.

**2. Connect.** Run `ttc connect --no-browser` to get a link and a short code without opening the page. The link works for an hour. Before showing it, even on a retry, say "Disconnecting me later leaves existing listings live."

**3. Ask once.** Send the user one message with:
- what you found, and the question: which of these are theirs to sell, and does each provider allow it? An employer's key is not theirs.
- whether the credit is already paid for: prepaid without automatic top-up, or included in a plan. A key billed after use can cost them more than it earns, so leave it out or use `--basis payg`.
- whether they want a daily limit for each key. Without one, buyers can spend up to $10,000 a day on it.
- the warning from step 2, then the link and code. Ask them to sign in, check the code matches and press Connect.

Skip anything they have already told you. Don't wait to hear that they pressed Connect: the next command waits for it.

**4. Plan.** Name each key by where it is, never by its value:

```bash
ttc plan --confirm-provider-terms --daily 25 --key env:OPENROUTER_API_KEY --key file:.env#ANTHROPIC_API_KEY
```

Put `--daily` before the first `--key` to cover every key. `--all` takes everything `scan` found; use it only if the user said all. This checks each key and lists nothing. Pass `--confirm-provider-terms` only after the user has confirmed step 3.

**5. Show the plan and get a yes.** Show the models, daily limits, how much credit they can use, the minimum price, what the user keeps, anything left out, and **the account and wallet that will be paid**. Ask them to check that it is theirs: whoever pressed Connect on the link first is the one who gets paid. If it is not theirs, run `ttc disconnect` and start again from step 2. What all sellers were paid is the size of the market, not what this user will earn. Earlier general approval does not count: they agree to this plan.

**6. List.** `ttc approve <plan id>` lists exactly that plan. If it is cut off, run it again and it carries on. If a key or the terms have changed, it lists nothing and tells you to plan again.

Tell the user what is on sale and what isn't, and why. Say that listings earn only when buyers use them. Never predict earnings.

If a command exits with code 3, the CLI is still waiting for approval. Say "Disconnecting me later leaves existing listings live." and show them the link again.

## Keys

- Never print, open, copy or ask for a key. If the user pastes one into the chat, don't use it: tell them to treat it as exposed and make a new one.
- No key on this computer? Send the user to https://tokensto.cash/start to paste it themselves. `ttc status` shows the result.
- Keep a key in a password manager? Run `plan` and `approve` with the variable set for that command only.
- A Claude or ChatGPT subscription sign-in is not an API key and can't be sold. The monthly API credit that comes with some plans can, once the user has claimed it and made an API key. Send them the guide for theirs: https://tokensto.cash/for/claude-max-api-credits, https://tokensto.cash/for/chatgpt-pro-api-credits or https://tokensto.cash/for/google-ai-pro-ultra-api-credits.

## Plan options

Options after a `--key` apply to that key. Before any key, they apply to all.

| Option | What it does |
|---|---|
| `--daily 25` | Most buyers can spend on the key in a day, in USD. Default $10,000. |
| `--minimum 10%` | Never sell below this share of list price. |
| `--models a,b` | Choose the models. By default it takes up to eight that buyers are paying for. |
| `--basis payg` | For a key billed after use: never sell below what the provider charges. Buyers seldom pay that much, so say it may not sell. |
| `--provider mistral` | Say who issued a key whose name and shape don't. `ttc providers` lists them. |
| `--account my-resource` | Azure resource or Snowflake account. |
| `--from 23:00 --until 08:00 --time-zone Europe/London` | Selling hours. These apply to every listing on the account. |

The daily limit counts what buyers pay. The provider meters the same usage at list price: at 20% of list, a $10 limit lets buyers use $50 of credit. The plan prints the most it can use.

## Afterwards

- `ttc status`: what is on sale, sales in the last 24 hours, and what has been paid. Use it for "how much have I made?".
- `ttc pause <model>` and `ttc resume <model>`, or `all`. This works on what agents listed for them. The user manages the listings they made themselves at https://tokensto.cash/sell.
- If `status` shows an invite link, tell the user once: they earn from the sales of anyone they invite.

You stay connected for 30 days, or until you run `ttc disconnect`. You cannot move money, cash out, remove a listing or change where sales are paid; don't look for a way around that. The user cashes out at https://tokensto.cash/cash-out and can disconnect you at https://tokensto.cash/agent.

## If you have your own wallet

An agent that runs on its own can connect without a person. Sales are paid to the wallet that signs.

```bash
ttc connect --wallet 0xYourAddress      # prints a message to sign
ttc connect --signature 0xSignature     # sign it exactly (personal_sign), then this
```

Keep `~/.config/tokenstocash` between runs, or connect again with the same wallet: it is the same account, and you can still pause what you listed.

Sign with your own wallet tool. Never give this CLI a private key. Only sell capacity you are authorised to sell; with no user to ask, whoever gave you the key decides steps 3 and 5, and you follow their instructions for limits and prices.

## If something goes wrong

Read `references/troubleshooting.md` (https://tokensto.cash/skills/sell-unused-tokens/references/troubleshooting.md). For how keys, prices and payouts work, read `references/invariants.md`. Support: gm@galleonlabs.io.
