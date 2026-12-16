---
name: mixbook-fpx
description: >-
  Read a Mixbook account (photo book prices and designs, projects and their pages, photos, orders and the cart) from a
  shell with curl, without the mixbook-mcp server. The sign-in is read once from the signed-in browser with the fpx CLI.
  Use for a script, or on a machine where the MCP is not installed. Read-only: making a book needs mixbook-mcp.
---

# Mixbook from a shell (no MCP)

Mixbook has no public API, but its own two APIs answer a plain `curl` that carries the browser's "Remember me" sign-in. `fpx` reads that sign-in once. After that no browser is needed.

## One-time setup

Install `fpx` and the ContextMint Bridge extension as described in [`references/fpx-setup.md`](references/fpx-setup.md). You also need `jq`. Then:

```sh
fpx profile add mixbook --domain mixbook.com
fpx profile declare mixbook --capture-header 'cookie@www.mixbook.com/api/*'
```

Sign in at mixbook.com with **Remember me** ticked, then:

```sh
fpx session -p mixbook | scripts/mb.sh login
```

It prints a pair code the first time: approve it in the extension. Then **reload the Mixbook page while the command is waiting**, because the sign-in is read from the page's own requests. If more codes appear after that, they are for another browser with the extension: do not approve them.

`login` keeps only the two cookies that make up the sign-in, in `~/.mixbook-fpx/cookie-header` (readable only by you). They are as good as the account's password. Never print, share or commit them. Delete the file when you are done with it.

## Reading

```sh
scripts/mb.sh books      # products, prices in cents, page limits
scripts/mb.sh themes     # designs and categories
scripts/mb.sh projects   # archived ones too
scripts/mb.sh pages 123  # every page of one project
scripts/mb.sh photos     # the newest 100
scripts/mb.sh orders
scripts/mb.sh cart
```

Each prints JSON. Exit codes: 2 not signed in or wrong use, 3 no connection, 4 Mixbook refused. On a 401 or 403, run `login` again.

```sh
# Books that can be bought, cheapest first
scripts/mb.sh books | jq -r '.products.books | map(select(.isAvailable and (.isOutOfStock | not))) | sort_by(.basePriceCents)[]
  | "\(.id)\t\(.size.width)x\(.size.height)\t\(.cover.name)\t$\(.basePriceCents / 100)"'

# The ten best-selling designs for square books (productGroupId 2; 3 is portrait, 4 is landscape)
scripts/mb.sh themes | jq -r '[.themes[] | .name as $n | .templates[] | select(.productGroupId == "2") | {id, $n, r: .bestSellersRank}]
  | sort_by(.r)[:10][] | "\(.id)\t\(.n)"'
```

Do not write to Mixbook by hand. Many of its `GET` requests change or delete things, a project delete cannot be undone, and a page save that leaves out a page deletes that page.
