# Spot Orders Reference

Supported chains: `solana`, `bsc`, `robinhood`.

## Scopes and Safety

- OAuth trade scopes (`orders:buy`, `orders:sell`, `orders:cancel`) are unchecked by default on the consent page and require 2FA to enable. Operations outside your grant are absent from `ops` and report a missing-permission error if called.
- Inspect granted scopes first:
  ```bash
  npx -y @apm-fun/cli@0.1.0 status
  ```
- APM does not show a per-order web confirmation dialog. Always recap chain, wallet, token, side, amount, and slippage, and get explicit user confirmation before executing.
- **Always use `order buy` / `order sell` / `order cancel` — generic `call` refuses `placeCellOrder` and `cancelCellOrder`**, so the local order journal and unknown-outcome handling are never bypassed.
- **Never set `APM_MCP_URL` or read `~/.config/apm-fun/credentials.json`.**

## Buy and Sell

Inspect required body fields from the live server schema:
```bash
npx -y @apm-fun/cli@0.1.0 schema placeCellOrder
```

Place an order (the CLI generates a `request_id` and records `chain` + `request_id` + body params in `~/.config/apm-fun/order-journal.jsonl` before sending):
```bash
npx -y @apm-fun/cli@0.1.0 order buy --chain solana --json '{"wallet":"...","token":"...","amount":"0.1","kind":"market","slippage_bps":100}'
npx -y @apm-fun/cli@0.1.0 order sell --chain bsc --json '{"wallet":"...","token":"...","amount":"50","kind":"market","slippage_bps":100}'
```

Amounts: a buy `amount` is in the chain's native coin (SOL, BNB, ETH). A sell `amount` is a percentage of the wallet's current balance of that token, in (0, 100] — `"50"` sells half, `"100"` sells everything. It is never a token quantity.

## Unknown Outcomes (Exit Code 2)

An order is definitely rejected (`exit 1`) **only** on a pre-send error (not logged in, origin mismatch, refresh/connect failure, pre-send journal failure), missing permission, a server `-32602` input-validation rejection, or a `4xx` server envelope. Success (`exit 0`) requires a `2xx` server envelope.

**Every other outcome after `tools/call` is sent exits with code `2` (`outcome_unknown`)**:
- Any `5xx` server envelope (`500`, `502 cell_gateway_unavailable`, `502 DELIVERY_OUTCOME_UNKNOWN`, `502 EXECUTOR_UNAVAILABLE`, `503`, `504`, etc.)
- Any unparseable, empty, non-envelope, or `1xx`/`3xx` tool result
- Any thrown transport, timeout, disconnect, or HTTP error after `tools/call` is sent

When exit code `2` occurs:
- **Never generate a new `request_id`** to retry.
- If `request_id` was lost, recover it from `~/.config/apm-fun/order-journal.jsonl`.
- If an `order_id` was returned, check live status first:
  ```bash
  npx -y @apm-fun/cli@0.1.0 order status <order_id> --chain <chain>
  ```
- To retry safely within the idempotency window, run the exact `retry_command` printed by the CLI (same `--chain`, same `--request-id`, identical `--json`).

## Cancel and Status

Before cancelling (`cancelCellOrder`), inspect live status (`getCellOrderStatus`) and confirm with the user that it is **not** a TP/SL protection order they want to keep:
```bash
npx -y @apm-fun/cli@0.1.0 order status <order_id> --chain solana
npx -y @apm-fun/cli@0.1.0 order cancel <order_id> --chain solana
```

Any `5xx` response (including `502 EXECUTOR_UNAVAILABLE` or `502 cell_gateway_unavailable`) or thrown error during cancel exits with code `2` (`outcome_unknown`): check `order status` and retry cancel with the same `order_id` if still open.
