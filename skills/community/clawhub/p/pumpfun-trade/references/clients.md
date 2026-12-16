# Clients: Python, Node and Rust

Three official clients, one contract. Same field names in JSON output, same
`{code, message, fix_hint}` errors, same dry-run-by-default behaviour.

| | Python | Node | Rust |
|---|---|---|---|
| Install | `pip install Pumpfun-Trade` | `npm i -g pumpfun-trade` | `cargo install pumpfun-trade` |
| Min version | Python 3.9 | Node 18 | Rust 1.70 |
| Library | `from pumpfun_trade import Client` | `import { Client } from "pumpfun-trade"` | `use pumpfun_trade::Client;` |
| Unsigned builder | `build_local()` | `build()` | `build()` |
| Errors | `PumpfunTradeError` | `PumpfunTradeError` | `Error { code, message, fix_hint }` |

Each package ships its own `SKILL.md` and `references/api.md`, so the guidance
travels with the install.

## Python

```python
from pumpfun_trade import Client

c = Client()                      # key from PUMPFUN_TRADE_API_KEY
c.status()                        # fees, wallet, flags
c.balance()                       # SOL on chain
c.buy("MINT", 0.01)               # simulate (default)
c.buy("MINT", 0.01, send=True)    # send - needs explicit approval
c.sell("MINT", 100, send=True)    # sell 100% of the position
c.build_local("MINT", 0.01)       # unsigned bytes + route
c.position()
```

CLI:

```bash
pumpfun-trade status --json
pumpfun-trade buy --mint <MINT> --amount 0.01 --json          # simulate
pumpfun-trade buy --mint <MINT> --amount 0.01 --send --json   # send
pumpfun-trade sell --mint <MINT> --percent 100 --send
pumpfun-trade build --mint <MINT> --amount 0.01 --out tx.bin
```

## Node (ESM + CJS + types)

```js
import { Client } from "pumpfun-trade";

const c = new Client();           // key from PUMPFUN_TRADE_API_KEY
await c.status();
await c.balance();
await c.quote("MINT", "buy", 0.01);
await c.simulate("MINT", "buy", 0.01);
await c.buy("MINT", 0.01);              // simulate (default)
await c.buy("MINT", 0.01, true);        // send
await c.sell("MINT", 100, true);        // sell 100%
const tx = await c.build("MINT", 0.01); // unsigned bytes
```

CLI is identical to Python: `pumpfun-trade buy --mint <MINT> --amount 0.01 --send`.

## Rust

```rust
use pumpfun_trade::Client;

let c = Client::new();            // key from PUMPFUN_TRADE_API_KEY
c.status()?;
c.balance()?;
c.quote("MINT", "buy", 0.01)?;
c.simulate("MINT", "buy", 0.01)?;
c.buy("MINT", 0.01, false)?;      // simulate (default)
c.buy("MINT", 0.01, true)?;       // send
c.sell("MINT", 100.0, true)?;     // sell 100%
c.build("MINT", "0.01", "buy")?;  // unsigned bytes
```

Rust also exposes `buy_with_id()` / `sell_with_id()` when you want to control the
idempotency key yourself.

## Which should you pick?

- **Python** if the bot, the backtest or the notebook is already Python. Most
  examples online are Python.
- **Node** if it is a web app, a dashboard, or you want the TypeScript types.
- **Rust** if latency or a single static binary matters — the binary is ~0.9 MB
  and starts with no runtime to warm up.

All three speak to the same API and produce the same results; the choice is
about the surrounding project, not the trading.

## Everything else is the same

```bash
export PUMPFUN_TRADE_API_KEY=pp_...          # all three read this
export PUMPFUN_TRADE_API_URL=...             # optional override
export PUMPFUN_TRADE_STATE_DIR=...           # local ledger location
export PUMPFUN_TRADE_STRICT_VERSION=1        # make an upgrade requirement blocking
```

Dry run by default, `--send` / `send=True` / `confirm: true` to trade,
`clientOrderId` for idempotency, and fees always read from `/api/status`.
