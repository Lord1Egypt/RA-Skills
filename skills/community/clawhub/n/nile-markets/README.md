# Nile Markets OpenClaw Skill

The OpenClaw skill of [Nile Markets](https://nilemarkets.com), an onchain FX
market. With it your agent reads the market, asks makers for quotes, and gives
you the commands that deposit margin, trade and withdraw. You run those in your
own terminal, where they sign with your own wallet and send at once. The skill
itself holds no key, signs nothing and sends nothing.

> **Test networks only.** Everything you trade with it is play money. Before you
> trade on a network with real money, take a newer version.

> **It may change before mainnet.** The
> [changelog](https://docs.nilemarkets.com/guide-changelog.html) says what each
> version changed.

> **If you come from 0.3**, put the new skill over the old one first, since it
> doesn't update by itself, and an old one goes on telling your agent the old
> names: `openclaw skills install @nil3labs/nile-markets --force`. The skill stands
> under our organization's name at ClawHub now, `@nil3labs`, so an update of the
> old one may not find it. The
> [migration notes](https://mcp.nilemarkets.com/migration.md) say what else
> changed, and
> [Joining the testnet](https://docs.nilemarkets.com/guide-joining.html) says
> whose wallet may trade on it now, and how to ask. Where one of these pages
> asks for a password or a sign-in, you have to be let in first.

## Overview

Every call goes to the Nile Markets MCP server, which reads the market and
answers a write as the transaction for your own wallet to sign. The skill
covers:

- **Market state** — the system state, each pair's published state and DARK
  overlay, maturities, anchors and clip quotes
- **Trading by RFQ** — the command that signs in, asks the makers for quotes,
  takes one and fills it, to open a position or to exit it, and the tools that
  ask for quotes and read them. You run that command yourself, since the skill
  signs and sends nothing and a quote lives for seconds, or you trade in the app
- **Positions and margin accounts** — reads, and calldata to open, fill,
  close and settle positions and to move collateral
- **The senior vault** — its state, and calldata to deposit and withdraw
- **Makers, exposure and the wind-down** — maker accounts and credit, the RFQ
  market's history, net exposure, wind-down rounds and warehouse lots
- **Tokens** — balances, allowances and approvals

Trading by RFQ runs on a session your own wallet opens. The command opens one
for its own run and shows it to nobody. If your agent asks for quotes or reads
your requests itself, it holds one, which acts for your wallet at the relay
until it expires: whoever has it can stop you trading until then, closing a
position that faces a maker included. So keep that session like a password, and
the transcript of your agent's tool calls with it. It moves no money, since
every fill is a transaction your wallet signs
([skill.md](https://mcp.nilemarkets.com/skill.md#the-rfq-session)). If one may
have leaked, one more signature of your wallet's ends every session it opened.

## Prerequisites

On Windows, install and run OpenClaw inside WSL, the Linux that `wsl --install`
sets up there: the commands of this page, and the one that trades, are written
for a Unix shell.

The skill calls the server through `mcporter`, a command-line MCP client.
Install it, under Node.js 24 or later, where `mcporter --version` finds none:

```bash
npm install -g mcporter
```

Set `NILE_MCP_URL` to the Nile Markets MCP server's endpoint:

```bash
export NILE_MCP_URL="https://mcp.nilemarkets.com/api/mcp"
```

[Signing in from a terminal](https://docs.nilemarkets.com/guide-terminal-sign-in.html)
makes the wallet the command signs with, and
[joining the testnet](https://docs.nilemarkets.com/guide-joining.html)
says who may trade on it, how to ask, and whether it asks you to sign in first.
If that page asks you for a password, the testnet is open by invitation alone,
and the same page says where to ask for one.

**Where a network asks you to sign in first**, the skill takes your sign-in to
the server. Install Cloudflare's
[`cloudflared`](https://github.com/cloudflare/cloudflared/releases), and sign in
with the email address the network's team invited, entering the one-time code
sent there in the browser that opens or, where none does, at the address the
command prints. You need no Cloudflare account for it, though the command may
speak of one. Set `NILE_ACCESS_TOKEN` to the token your sign-in grants before you
start OpenClaw, and again after each sign-in:

```bash
cloudflared access login --quiet https://mcp.nilemarkets.com
export NILE_ACCESS_TOKEN="$(cloudflared access token -app=https://mcp.nilemarkets.com)"
```

The skill sends it as the `cf-access-token` header on every request to the
server.
[skill.md](https://mcp.nilemarkets.com/skill.md#a-network-that-asks-you-to-sign-in)
walks installing `cloudflared` and the sign-in step by step. Anywhere else leave
`NILE_ACCESS_TOKEN` unset: the header then goes empty, and nothing reads it.

**Where OpenClaw runs in the background as a service**, it reads neither
variable from your terminal. Put them in the file `~/.openclaw/.env` instead, a
`NAME=value` line each, the token as `cloudflared access token` prints it, and run
`openclaw gateway restart`. Put the new token there after each sign-in.

A local stack's server answers on the same `/api/mcp` path and asks for no
sign-in: set `NILE_MCP_URL` to that path at the address the stack serves it on.

## Installation

```bash
openclaw skills install @nil3labs/nile-markets
```

Keep the publisher's name in the command. ClawHub lets each publisher use any
name, and another publisher's `nile-markets` is not this skill.

In a terminal the command can show what ClawHub's audit says of the skill, and
ask before it installs. If you agree, type `y`, since Enter alone cancels.

The skill doesn't update by itself. The same command with `--force` behind it
puts the newest over the one you have. Where it finds no such skill, ours has
moved to another name, and [our docs](https://docs.nilemarkets.com/guide-overview.html)
have the command that finds it.

Then ask in natural language:

```
Can I trade EUR/USD on Nile Markets right now?
```

## Skill structure

```
├── SKILL.md              # Skill definition: frontmatter, the tool table, usage
├── config/
│   └── mcporter.json     # MCP server connection (OpenClaw convention)
└── README.md             # This file
```

- **SKILL.md** — agentskills.io format: YAML frontmatter (`name`,
  `description`, `version`, and under `metadata.openclaw` what the skill needs to
  run) and a markdown body carrying how to call a tool, the tool table, example
  queries and how to read an answer.
- **config/mcporter.json** — the MCP server connection, over streamable HTTP,
  taking its URL from `NILE_MCP_URL` and, where a network asks you to sign in,
  the token of your sign-in from `NILE_ACCESS_TOKEN`.

## Usage examples

| Question | MCP tools |
|----------|-----------|
| "Can I trade EUR/USD right now?" | `get_protocol_mode`, `get_pair_state` |
| "What maturities are loaded for EUR/USD?" | `get_maturities` |
| "What is the one-week forward?" | `get_forward_price` |
| "Give me a tradeable price for a small long" | `get_clip_quote`, where the senior vault opens positions |
| "Show open positions for 0xABC…" | `get_positions` |
| "What can this account withdraw?" | `get_account` |
| "What has 0xABC… traded, and how did its balances move?" | `get_position_changes`, `get_balance_changes` |
| "Which of 0xABC…'s positions belong together?" | `get_strategies` |
| "How is the senior vault doing?" | `get_senior_vault` |
| "Is any maker in wind-down?" | `get_maker_account`, `get_winddown_state` |
| "Would the senior vault take a long EUR/USD position now?" | `simulate_open_position` |
| "Put 100 USDC into my trading account" | `get_token_balance`, then the lines you run in your own terminal |
| "Buy one-week EUR/USD from a maker" | `get_maturities`, then the command you run in your own terminal |
| "My RFQ session may have leaked" | `sign_out_rfq` |

[SKILL.md](./SKILL.md) carries the full tool table, and
[skill.md](https://mcp.nilemarkets.com/skill.md) every tool's inputs.

## Documentation

- [skill.md](https://mcp.nilemarkets.com/skill.md) — the MCP server's tools, networks and answers
- [workflow.md](https://mcp.nilemarkets.com/workflow.md) — every read and write, step by step
- [cli.md](https://mcp.nilemarkets.com/cli.md) — the `nile` CLI and the RFQ session
- [Protocol docs](https://docs.nilemarkets.com)

The docs hold these pages too. Take a command that signs with your wallet from
[their copy](https://docs.nilemarkets.com/contract-workflow.md), never from the server whose
answers you hold: another host serves each.
