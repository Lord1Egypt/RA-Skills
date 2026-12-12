---
name: lockout-mcp
description: Trade through a lockout account with its agent key. Read the sealed rules, preview an order against the account's own checks, and send buys and sells whose receipts come back as executed, halt-latched, or reverted.
metadata:
  openclaw:
    homepage: https://github.com/lockoutgate/lockout
    envVars:
      - name: LOCKOUT_FACTORY
        required: true
        description: LockoutFactory address on Robinhood Chain, set on the lockout-mcp server.
      - name: LOCKOUT_LENS
        required: true
        description: LockoutLens address on Robinhood Chain, set on the lockout-mcp server.
      - name: LOCKOUT_ACCOUNT
        required: true
        description: The lockout account this agent trades through, set on the lockout-mcp server.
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

**Local signing.** Only local `lockout-mcp` with `LOCKOUT_AGENT_KEY_FILE` configured can sign and send real `buy` and `sell` transactions on Robinhood Chain mainnet. Each submitted transaction spends ETH on gas. The account contract applies the same sealed rules to the owner and the agent.

What the account enforces on this key:
- Buys run only while the session is sealed and before the bell (`unlockAt`). Once the account is halted, buys stay closed until the bell, whatever the price does next.
- The first buy that meets the loss limit does not trade. Its transaction succeeds with zero fill and records the halt (`LockoutTriggered`).
- Agent buys and sells need a live feed for the asset: no older than `maxFeedAgeSec` (90,000 s when the rule is zero or larger), oracle not paused, and `maxSlippageBps` above zero. The fill must land within `maxSlippageBps` of the feed price. This key cannot trade an asset that has no feed.
- If a held asset's feed could not be read when the session was sealed, agent trades wait until that feed reads again.
- Agent sells run only in a sealed session, including the time between the bell and `release()`. They continue after a halt, inside the band.
- These tools cannot seal, tighten, halt, deposit, withdraw, sweep, or release.

Setup:
- Register the stdio server `lockout-mcp` and set `LOCKOUT_FACTORY`, `LOCKOUT_LENS` and `LOCKOUT_ACCOUNT`. On every call the server checks chain 4663, that the factory created the account, and that the Lens reads the same factory.
- `LOCKOUT_RPC_URL` replaces the public endpoint and `LOCKOUT_RPC_FALLBACK` adds a read fallback. Sell previews read the exact quantity sold with `eth_simulateV1`, so both endpoints must support it.
- For trading, set `LOCKOUT_AGENT_KEY_FILE` to a file holding the agent key as one `0x`-prefixed hex line, readable only by you. The server refuses to send when that key is not the account's current agent.
- `LOCKOUT_TX_JOURNAL` appends each sent transaction hash and its outcome to a local JSONL file. A reverted transaction has no logs, so this file is where its hash is kept.

Order of calls:
1. `account_status`: session, bell, rules, positions, and the loss headroom left before the limit.
2. `markets`: listed assets and pools, feed age and pause flags, and the next mint window change.
3. `quote`: the same order simulated on every listed pool, best output first, with its deviation from the feed.
4. `preview_buy` or `preview_sell`: the account's verdict on one order, with no transaction. Without `poolRef`, the passing pool with the highest output is used (listed order breaks ties; if none passes, the first listed pool). Without a minimum, it comes from the preview and the session band, at least one raw unit. Integer amounts are raw units; add a decimal point for display units, so `"200.0"` is 200 USDG.
5. Before calling `buy` or `sell`, check the preview. If it returns `REJECTED_REVERT` or `REJECTED_HALT_LATCHED`, report the first gate, error, or latch reason the preview provides and end the attempt without sending. If the preview fails, report the failure without sending. Send an order that is predicted to revert or latch only if the user explicitly requests a mined rejection receipt or an onchain `LockoutTriggered` record and accepts the ETH gas cost. The local `buy` and `sell` tools can submit the transaction when called.

Reading results:
- `EXECUTED`: the trade event is in the receipt. For a sell, check `executed`, because a zero fill is possible. `halted: true` means this trade closed buys until the bell.
- `REJECTED_HALT_LATCHED`: the transaction succeeded, nothing traded, and the account is now halted. Buys sent later in this session revert at gate 03 (`AccountHalted`), so do not resend them.
- `REJECTED_REVERT`: the account rejected the order. A mined rejection has `txStatus: 0`. Its gate and error come from replaying the order one block earlier, and they are left empty when that replay gives a different answer.
- `prediction` is the preview taken before sending, and `predictionMatched` says whether the receipt agrees with it.
