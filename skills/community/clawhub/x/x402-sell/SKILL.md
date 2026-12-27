---
name: x402-sell
description: Add an x402 USDC paywall to an existing HTTP API or local command and monetize it, as a one-command Express server and an MCP tool.
license: MIT
metadata:
  openclaw:
    emoji: "🏷️"
    homepage: "https://github.com/magery-ai/x402-buy-and-sell-skills"
---

# x402-sell

Use this skill when the user wants to **charge for** an API or command they
already have: a paid HTTP endpoint, a paid MCP tool, or both. The seller keeps
the upstream; `x402-sell` handles the `402`, verification and settlement.

Do not use it for USDT, native ETH/SOL, the `upto` scheme, or an endpoint that
must be free. v0.2 supports **mainnet** (Base or Solana mainnet) and
**testnet** (Base Sepolia via `--network base-sepolia`, or Solana Devnet via
`--network solana-devnet`), USDC only, scheme `exact`.

## Wrap a target

Exactly one target is required:

```sh
# Mainnet: real USDC. The human types the price unless --accept-real-money.
x402-sell wrap --target-url http://127.0.0.1:8000 \
  --price 0.001 --pay-to 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed \
  --network base --accept-real-money --out paid-api

# A local command; the argument is a JSON array, never a shell string:
x402-sell wrap --target-cmd '["python3","app.py"]' \
  --price 0.001 --pay-to 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed \
  --network base-sepolia --out paid-api
```

Options:

- `--price` — USDC amount, at most six decimals, greater than zero.
- `--pay-to` — checksummed EVM address, or a Solana **owner** public key whose
  USDC associated token account for that network's mint already exists.
- `--network` — `base`, `solana`, `base-sepolia` or `solana-devnet`. Mainnet is
  real money; testnet is free.
- `--description` — optional one-line text shown in the `402`.
- `--allow-public-target` — only when the human has explicitly agreed to
  proxy a non-loopback URL. Without it, a public target is refused.
- `--accept-real-money` — skips the typed prompt. Valid only on a mainnet
  network with explicit `--price` and `--pay-to`; a usage error otherwise.

On a mainnet network `wrap` prints the network, price, `payTo` and target and
requires the human to **type the price**. Without a TTY and without
`--accept-real-money`, it exits `3` and writes nothing. It never edits a
non-empty `--out`. The generated project is plain ESM copying the templates in this
repo, plus `x402.sell.json`.

## Facilitator and credentials

Testnet settles through `https://x402.org/facilitator` with zero setup.
Mainnet defaults to Coinbase CDP; pointing a mainnet network at x402.org is a
config error. Set `X402_FACILITATOR_URL=https://facilitator.payai.network` to
use PayAI instead. Keep the key in `~/.x402/facilitator.json` (mode `0600`) or
at the path in `X402_FACILITATOR_CREDENTIALS`. The file holds `apiKeyId` and
`apiKeySecret` only; the provider is chosen by URL, not by the file shape. It
is never copied into `paid-api/`, and is resolved at wrap time as well as at
server start. CDP signs with ES256; PayAI signs a 2-minute EdDSA JWT per call.

## Run it

```sh
cd paid-api
npm install
npm start                 # same as: x402-sell run --config x402.sell.json
npm run mcp               # same as: x402-sell mcp --config x402.sell.json
```

`x402.sell.json` is the only config and has five keys: `price`, `payTo`,
`network`, `description` (optional), `target`. A typo is an error, never a
default. Do not read price or `payTo` from the command line at run time: the
config file is the source.

- `run` serves one paid catch-all at the configured price and `GET /healthz`
  free. Settlement appends to `sales.jsonl` in the working directory.
- `mcp` serves the same target as one stdio MCP tool, `fetch_target`. The
  caller pays inside the tool call; the handler calls the target once and
  never loops through the local HTTP endpoint.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | wrap succeeded, or the server shut down cleanly |
| `1` | startup failure (port in use, missing Solana ATA, or the MCP facilitator cannot be reached at startup) |
| `3` | a mainnet wrap had no TTY and no `--accept-real-money`, or the typed price did not match; nothing was written |
| `5` | invalid config or arguments; nothing was written or bound |

Allowed actions are refused with `5`; they are never guessed.

## What to tell the user

- One advertised price, no surcharges. The server does not add fees.
- Mainnet USDC is real money and settlement can be pending while CDP screens
  the payment. A failed or pending settle is a support case, not proof the
  buyer did not pay.
- The upstream command runs as the seller's user. The child environment is
  only `PATH`, `HOME`, `LANG`, `TZ`; request data never reaches argv or env.
  Payment proofs and caller provenance headers are stripped before the
  upstream. This is an injection boundary, not a sandbox.
- The Solana `payTo` is an owner key, not a token account. Its USDC ATA for the
  chosen network's mint must exist; create it for about 0.002 SOL. The check
  fails at startup.
- Keep the seller key, CDP credentials and the config out of the served
  project's public files.

## References

- `{baseDir}/references/networks.md` — the four networks, USDC addresses,
  facilitators and `payTo` rules.
- `{baseDir}/references/mcp-guide.md` — the MCP tool, its input and the
  client payment flow.