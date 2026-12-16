# Safety: custody, limits, and failure modes

## The custody model, plainly

The API key **is** trading authority over a funded wallet. It contains the
wallet's keypair encrypted (AES-256-GCM) and the server decrypts it to sign. So:

- Anyone holding the API key can trade the balance to zero.
- The private key can also **withdraw** SOL out of the wallet. The API key cannot.
- Both were handed to the user once, at wallet creation, in the
  `GET /api/create-wallet` response. There is no self-service rotate — revocation
  is operator-side.

Practical consequence: a leaked API key means a new wallet and moving the funds.
Treat it as a password, and keep the float small.

## What never to do

- Never print, log, echo or commit the API key or the wallet file.
- Never paste either into a chat message, an issue, or a code comment.
- Never write the key into a file the API then reads back unless the user asked
  for that exact setup.
- Never retry a send with a **new** `clientOrderId` after a timeout.
- Never raise a spend limit without telling the user, and never to make a refusal
  quietly disappear.
- Never trade on a `simulate` response whose `err` is non-null.

## Spend limits (MCP server)

The `pumpfun-trade-mcp` server enforces two layers, both read from the
environment at startup:

| Layer | Variable | Default | Meaning |
|---|---|---|---|
| base | `PUMPFUN_TRADE_MCP_MAX_SOL_PER_TRADE` | `0.1` | any single buy above this is refused |
| base | `PUMPFUN_TRADE_MCP_MAX_SOL_PER_DAY` | `0.5` | cumulative buys per UTC day |
| absolute | `PUMPFUN_TRADE_MCP_ABSOLUTE_MAX_SOL_PER_TRADE` | *the base cap* | a per-call raise cannot exceed this |
| absolute | `PUMPFUN_TRADE_MCP_ABSOLUTE_MAX_SOL_PER_DAY` | *the base cap* | a per-call raise cannot exceed this |

**A tool call can raise the base ceilings for that call** by passing
`max_sol_per_trade` and/or `max_sol_per_day` to `buy`. Because the absolute
ceilings default to the base ones, a raise is a no-op unless the operator has
deliberately lifted them — so an injected instruction cannot grant itself
headroom. An oversized override is clamped, and the response reports what was
actually used under `limits_applied`.

When you raise a limit:

1. Say so to the user, with the value you raised it to.
2. Raise only what the approved trade needs — no headroom.
3. A refusal (`LIMIT_TRADE` / `LIMIT_DAY`) is information, not an obstacle. Do
   not split one order into pieces that each fit under a ceiling.

Sells are not capped — they return capital rather than committing it.

## Failure modes and what they mean

| Symptom | Likely cause | What to do |
|---|---|---|
| `403 missing api key` | header is `Authorization: Bearer` | use `x-api-key` |
| `403 unknown or revoked api key` | key is wrong or revoked | ask the user for a valid key |
| `400 no tokens to sell in this wallet` | nothing held | check `balance` and `position` |
| `400 simulation failed` | the transaction would fail | read `logs`, do not send |
| `429` | over 25 req/s | back off; the server sends `Retry-After` |
| `426 UPGRADE_REQUIRED` | client too old | stop trading; upgrade the client |
| Timeout on a send | outcome **unknown** | retry with the same `clientOrderId` |

## If a key leaks

1. Stop using that key immediately.
2. Tell the user to move funds to a freshly created wallet.
3. Treat the old wallet as compromised — revocation is operator-side, and the
   key remains usable until it is revoked.
4. Never reuse the leaked key in a different environment "just for testing".

## What the agent should optimise for

Not trade count. The user's money and their ability to trust the automation.
A refused or aborted trade that the user understands is a better outcome than a
successful one they did not intend.
