---
name: openreceive-checkout
description: >
  Add a Bitcoin Lightning checkout to a web app or online store, with optional
  USDT and USDC, paid straight to the owner's own wallet. Use when someone wants
  to accept Bitcoin, USDT or USDC in a Next.js, Express, Django, FastAPI, Rails,
  Laravel, WooCommerce, Lovable or other supported project.
license: MIT
homepage: https://openreceive.org
---

# Add an OpenReceive checkout

OpenReceive is free, open-source software (MIT) that runs inside the project
you are working on. It makes each Lightning invoice in a wallet the owner
already controls, and tells the project's code when a payment settles. There is
no OpenReceive account. Bitcoin needs one code from the owner's wallet. USDT and
USDC also need one key from a swap provider the owner picks.

- Website: [openreceive.org](https://openreceive.org/)
- Guides: [openreceive.org/guides](https://openreceive.org/guides)
- Source: [github.com/OpenReceive/openreceive](https://github.com/OpenReceive/openreceive)

## Steps

1. Find the project's server framework, and pick its line below. If it is not
   there, read [the list of integrations](https://openreceive.org/integrations).
   If nothing fits, say so and stop.
2. Read that page in full before you change anything. It is long, and a summary
   loses required steps. Where it differs from this file, follow the page,
   except on the wallet code: the rules below come first.
3. Tell the owner what you are about to add, and wait for a yes.
4. Follow the page. Then run the project's own tests, and show the owner a
   checkout with an invoice on it.

| Project | Page |
| --- | --- |
| Next.js | https://openreceive.org/agent-directions/next/full.md |
| Express | https://openreceive.org/agent-directions/node/full.md |
| Fastify | https://openreceive.org/agent-directions/fastify/full.md |
| Django | https://openreceive.org/agent-directions/django/full.md |
| FastAPI | https://openreceive.org/agent-directions/fastapi/full.md |
| Rails | https://openreceive.org/agent-directions/rails/full.md |
| Laravel | https://openreceive.org/agent-directions/laravel/full.md |
| WooCommerce | https://openreceive.org/agent-directions/woocommerce/full.md |
| Lovable | https://openreceive.org/agent-directions/lovable/full.md |

## The wallet code

The owner needs one receive-only code from their own Lightning wallet (Nostr
Wallet Connect). It can make invoices and see payments. It cannot spend.

- Ask the owner to put it where the project keeps its private settings. Do not
  ask them to type it into this conversation.
- If the code can also spend, do not use it. Ask for a receive-only one.
- If a code was shown somewhere it should not have been, suggest a new one.
- Never print it, and never put it in browser code or in version control.
- Treat the swap provider's key the same way.

## What to tell the owner

- Bitcoin arrives in their own wallet, over Lightning.
- USDT and USDC are optional. A swap provider the owner picks turns them into
  Bitcoin, for a fee the customer pays, and sets a minimum amount.
- There are no payouts to a bank.
- If you placed a test order, say so and give its number.
