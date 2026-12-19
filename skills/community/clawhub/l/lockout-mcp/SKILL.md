---
name: lockout-mcp
description: Read a lockout account's sealed rules and preview orders with its address alone. With the agent key, send buys and sells whose receipts come back as executed, halt-latched, or reverted.
metadata:
  openclaw:
    homepage: https://github.com/lockoutgate/lockout
    envVars:
      - name: LOCKOUT_ACCOUNT
        required: true
        description: The v1 or v2 account address to read or trade through on the local server.
      - name: LOCKOUT_FACTORY
        required: false
        description: Set only with the matching LOCKOUT_LENS to pin a deployment.
      - name: LOCKOUT_LENS
        required: false
        description: Set only with the matching LOCKOUT_FACTORY to pin a deployment.
      - name: LOCKOUT_AGENT_KEY_FILE
        required: false
        description: Path to the agent key file. Needed only for buy and sell.
      - name: LOCKOUT_RPC_URL
        required: false
        description: Replaces the public Robinhood Chain RPC endpoint.
      - name: LOCKOUT_RPC_FALLBACK
        required: false
        description: Adds a read fallback RPC endpoint.
      - name: LOCKOUT_TX_JOURNAL
        required: false
        description: Local JSONL file that records each sent transaction hash and its outcome.
---

**Hosted read-only MCP.** Connect to `https://lockout.exchange/mcp` without an install, key, or gas. Use its read tools and `preview_buy` or `preview_sell` to inspect a proposed order. The hosted endpoint has no signing or sending tools.

**Local reads.** Set only `LOCKOUT_ACCOUNT` on `lockout-mcp@0.4.5` to read a v1 or v2 account and preview orders. The server finds the factory and Lens automatically.

**Local signing.** Only local `lockout-mcp` with `LOCKOUT_AGENT_KEY_FILE` configured can sign and send real `buy` and `sell` transactions on Robinhood Chain mainnet. Each submitted transaction spends ETH on gas. Both keys face the same buy halt. Owners can still preview a sale to reduce exposure. [Check first-seal funding](https://lockout.exchange/#lock) separately.

What the account enforces on this key:
- Buys run only while the session is sealed and before the bell (`unlockAt`). Once the account is halted, buys stay closed until the bell, whatever the price does next.
- When gate 05 finds the loss limit already reached, the buy succeeds with zero fill and records the halt (`LockoutTriggered`).
- No registered session feed means no agent buy or sell. The position uses open cost. Its open loss is excluded from daily loss. Selling realizes a gain or loss. Gains on cost carried into the seal do not offset session losses. On a v1 account the owner can still buy such a stock with a positive minimum if the other gates pass, even with `requireLiveFeed` on. On a v2 account that owner buy needs `requireLiveFeed` off; with it on, gate 18 refuses it (`FeedRequiredOrStale`).
- A registered feed that cannot price a holding can cause a gate 05 revert. Loss already at the limit latches first. A stale positive price still counts. An unresolved rebase can block agent trades.
- On a v2 account with `requireLiveFeed` on, any holding without a session feed makes every new buy, the agent's and the owner's, revert at gate 05 with `UnpricedHolding`, after the loss latch and `MarkUnavailable` checks. Do not retry the buy. Only the owner selling every such holding to zero lifts this, and it never lifts a halt.
- Agent trades need an unpaused oracle, a live session feed and positive `maxSlippageBps`. Feed age is capped at `maxFeedAgeSec` or 90,000 seconds, whichever is lower. Zero age limit uses 90,000.
- Agent sells can pass after a halt and between the bell and release. The floor is (10,000 − `maxSlippageBps`) / 10,000 of feed value, 98% at 200 bps. A v2 account seals at most 1,000 bps, so its floor is never below 90%. A v1 account accepts up to 10,000 bps, where the floor is 0%. A live feed and the order minimum still apply. Zero bps disables agent trades, and a band sealed at 0 stays 0 until the bell. Owner sells have no feed floor.
- These tools cannot seal, tighten, halt, deposit, withdraw, sweep, or release.

Setup:
- Register the stdio server `lockout-mcp` and set `LOCKOUT_ACCOUNT`. On every call the server checks chain 4663, that the factory created the account, and that the Lens reads the same factory.
- To pin a deployment, set `LOCKOUT_FACTORY` and `LOCKOUT_LENS` together using a matching v1 or v2 pair. For automatic detection, omit both settings. Empty addresses are rejected.
- `LOCKOUT_RPC_URL` replaces the public endpoint and `LOCKOUT_RPC_FALLBACK` adds a read fallback. Sell previews read the exact quantity sold with `eth_simulateV1`, so both endpoints must support it.
- For trading, set `LOCKOUT_AGENT_KEY_FILE` to a file holding the agent key as one `0x`-prefixed hex line, readable only by you. The server refuses to send when that key is not the account's current agent.
- `LOCKOUT_TX_JOURNAL` appends each sent transaction hash and its outcome to a local JSONL file. A reverted transaction has no logs, so this file is where its hash is kept.

Order of calls:
1. Read `account_status` and note its block. `lossHeadroomUsdg` is separate from `openCostHeadroomUsdg`, which uses stored cost. Compare `costUsdg` with `markCostUsdg` when `pending`. Check `buyRestrictions`. A null `buyAmountCeilingUsdg` gives no size to rely on. A number only covers tracked cash, the single-buy cap and open cost. `version` is `v1` or `v2`. On v2, `UNPRICED_HOLDING` in `buyRestrictions` means buys are held; `gate05.stock` and `unpricedHoldings` name the holdings without a session feed.
2. Read `markets` for tickers, token addresses, pools, session feeds, pause flags and the next mint window change.
3. Use `quote` to compare listed pools. Quotes and previews accept an address or a unique listed ticker. Verify the returned `stock` against `markets`. Only use that verified address for `buy` and `sell`.
4. `preview_buy` or `preview_sell`: the account's verdict on one order, with no transaction. Without `poolRef`, the passing pool with the highest output is used (listed order breaks ties; if none passes, the first listed pool). Without a minimum, it comes from the preview and the session band, at least one raw unit. `"25"` means 25 raw units. Both `"25.0"` and `"25000000"` mean 25 USDG. Never resize or retry an order automatically.
5. Before calling `buy` or `sell`, check the preview. If it returns `REJECTED_REVERT` or `REJECTED_HALT_LATCHED`, report the first gate, error, or latch reason the preview provides and end the attempt without sending. If the preview fails, report the failure without sending. Send an order that is predicted to revert or latch only if the user explicitly requests a mined rejection receipt or an onchain `LockoutTriggered` record and accepts the ETH gas cost. The local `buy` and `sell` tools can submit the transaction when called.

Reading results:
- `EXECUTED`: the trade event is in the receipt. For a sell, check `executed`, because a zero fill is possible. `halted: true` means this trade closed buys until the bell.
- `REJECTED_HALT_LATCHED`: the transaction succeeded, nothing traded, and the account is now halted. Buys sent later in this session revert at gate 03 (`AccountHalted`), so do not resend them.
- `REJECTED_REVERT`: the account rejected the order. A mined rejection has `txStatus: 0`. Its gate and error come from replaying the order one block earlier, and they are left empty when that replay gives a different answer. A gate 05 `UnpricedHolding` stays until the owner sells every holding in `unpricedHoldings`; report it and send no more buys.
- `prediction` is the preview taken before sending, and `predictionMatched` says whether the receipt agrees with it.
