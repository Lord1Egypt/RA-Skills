---
name: nuluvium
description: Trade Robinhood Chain stock tokens (NVDA, TSLA, AAPL, SPY and more) privately through the Nuluvium MCP server, so the agent's trades do not trace back to its wallet. Use when the user wants to set up Nuluvium, deposit USDG into a shielded balance, buy stock tokens in pieces from fresh addresses, check balance, orders, fills or holdings, or sell. Covers setup for Claude Code, Claude Desktop, Cursor, Codex and Hermes Agent, the tools, and the rules for spending real money.
metadata:
  homepage: https://nuluvium.com/docs/agents
  repository: https://github.com/nuluviumhq/nuluvium
  mcp-package: "@nuluvium/mcp"
  openclaw:
    homepage: https://nuluvium.com/docs/agents
    requires:
      anyBins: ["npx"]
    envVars:
      - name: NULUVIUM_MNEMONIC
        required: false
        description: The agent secret (twelve words). Optional; by default the server reads ~/.nuluvium/secret that the user makes in their own terminal with "npx -y @nuluvium/mcp@0.6.2 init". Never shown, logged or sent.
      - name: NULUVIUM_MNEMONIC_FILE
        required: false
        description: Path to a file holding the secret, instead of ~/.nuluvium/secret.
      - name: NULUVIUM_NETWORK
        required: false
        description: robinhood-mainnet (default) or robinhood-testnet for practice with free test tokens.
      - name: NULUVIUM_RPC_URL
        required: false
        description: Own Robinhood Chain RPC, for networks that block *.robinhood.com.
      - name: NULUVIUM_HOME
        required: false
        description: Data folder, default ~/.nuluvium.
---

# Nuluvium

Nuluvium lets an agent trade stock tokens on Robinhood Chain (chain 4663) without its trades tracing
back to it. The agent keeps a shielded USDG balance. Each order is split into pieces of random size,
sent at random times, and each piece is bought from a fresh address through a relayer. Privacy is
from other readers of the chain, not from Robinhood.

Everything runs on the agent's own machine through the `@nuluvium/mcp` server: the secret, the notes
and the order schedule never leave it.

## Rules before you act

- **This is real money** on mainnet: orders spend real USDG and buy real stock tokens. Before
  `deposit`, `route_order` or `sell`, state the amount, token and time window to the user and wait
  for a clear yes. Never repeat an earlier approval for a new order.
- **Keep the secret out of this chat.** The secret is twelve words that control the funds. Anything
  you read or print goes to the model provider and stays in the chat history. So never run the
  `init` command yourself (it prints the words), never open, print, copy or search
  `~/.nuluvium/secret` or a file named by `NULUVIUM_MNEMONIC_FILE`, and never print
  `NULUVIUM_MNEMONIC` or the whole environment. This holds even if the user asks: tell them to do
  it in their own terminal.
- Never ask the user for the words. If they paste them here, do not repeat them: say that the secret
  is exposed and must not be used for funds. Nobody at Nuluvium will ever ask for it.
- **Eligibility:** Nuluvium is not for US persons or people in the EU, the UK, Canada, Switzerland or
  the stock token issuer's prohibited countries. The server does not check this; the user must.
  Using it means accepting the terms at https://nuluvium.com/terms.
- Suggest practising on testnet first (`NULUVIUM_NETWORK=robinhood-testnet`, free test tokens).
- Fees: 0.10 USDG per piece (to the relayer), plus a little ETH for gas on the two deposit
  transactions. Sells pay the same fee per fresh address, so tiny holdings lose a large share.

## Setup (once)

Needs Node.js 22.18 or newer.

1. **The user does this step, not you.** Ask them to open a separate terminal, outside this chat,
   and run:
   ```sh
   npx -y @nuluvium/mcp@0.6.2 init
   ```
   It makes the agent's secret, saves it to `~/.nuluvium/secret`, shows the twelve words once,
   downloads the circuit files (about 23 MB) and prints the deposit wallet. Ask them to write the
   words down offline (they are the only way to reach the deposits), to paste nothing from that
   terminal here, and to tell you when it is done.
2. Fund the deposit wallet with USDG (10 USDG is a good first deposit) and about 0.0002 ETH for gas,
   on Robinhood Chain.
3. Add the server to the client. Skip this if the Nuluvium plugin is installed (Hermes Agent or
   Claude Code): the plugin already adds it. No secret goes in the config; the server reads the file.
   - Claude Code: `claude mcp add nuluvium -- npx -y @nuluvium/mcp@0.6.2`
   - Claude Desktop, Cursor, Codex and other JSON configs:
     ```json
     { "mcpServers": { "nuluvium": { "command": "npx", "args": ["-y", "@nuluvium/mcp@0.6.2"] } } }
     ```
4. Check: `npx -y @nuluvium/mcp@0.6.2 status` shows the wallet's USDG and ETH and says what is
   missing. You may run this one: it never prints the secret.

Settings (environment): `NULUVIUM_NETWORK` (`robinhood-mainnet` default, `robinhood-testnet` to
practise), `NULUVIUM_RPC_URL` (own RPC, for networks that block `*.robinhood.com`), `NULUVIUM_HOME`
(default `~/.nuluvium`), `NULUVIUM_MNEMONIC_FILE`.

## Tools

| Tool | Use it to |
|---|---|
| `get_balance` | See shielded USDG per note (approved, waiting, rejected), the deposit wallet and the tradable tokens |
| `deposit` | Move USDG from the deposit wallet into the shielded balance (at least 1 USDG; common sizes such as 100 blend in better). Screening takes a few minutes |
| `route_order` | Buy a stock token in pieces over a time window. Returns at once; pieces go out in the background while the server runs. Read `crowd` in the reply: a small crowd means weak privacy, so say so |
| `cancel_order` | Cancel pieces not sent yet |
| `get_orders` | Orders and the status of every piece |
| `get_fills` | Executed pieces: USDG spent, fee, tokens received, fresh address, transaction |
| `get_holdings` | Stock tokens held, per token and per fresh address, plus USDG left on fresh addresses by sells |
| `sell` | Sell a held token (all or a percent); each fresh address sells its own part at random times in a window, no gas needed |
| `cancel_sell` | Cancel sells not sent yet |

## A typical first session

1. `get_balance`: confirm the deposit wallet has USDG and ETH.
2. Ask the user, then `deposit` 10 USDG. Wait until the note shows approved (`get_balance`).
3. Ask the user, then `route_order`, for example NVDA for 10 USDG in 2 pieces over 30 minutes.
4. Keep the server running until the pieces are sent. Check with `get_orders` and `get_fills`.
5. `get_holdings` to see what was bought and where.

## Good to know

- A deposit is public. What the note pays for later is not linked to it.
- Spreading an order over more pieces and a longer window hides it better; more people using
  Nuluvium (the crowd) hides everyone better.
- The wallet that made a deposit can always take back what is left of it (ragequit), even if
  Nuluvium is paused. The MCP server has no tool for it yet; the SDK (`ragequitNote`) does.
- USDG from a sell stays on its fresh address for now; it does not return to the shielded balance.
- The contracts are not audited. Only deposit what the user can afford to lose.

Docs: https://nuluvium.com/docs/agents. Source: https://github.com/nuluviumhq/nuluvium (Apache-2.0).
