---
name: x402-buy
description: Pay an x402 (HTTP 402) API with USDC from a local wallet under a code-enforced spend policy, and return the response body.
license: MIT
metadata:
  openclaw:
    emoji: "💳"
    homepage: "https://github.com/magery-ai/x402-buy-and-sell-skills"
---

# x402-buy

Use this skill when the user asks you to call an API that answers `402 Payment
Required`, or asks you to buy a resource with USDC on **Base** or **Solana**,
mainnet or testnet. The command prints the purchased body on stdout and
diagnostics on stderr.

Do not use it for USDT, native ETH/SOL, the `upto` scheme, or as an MCP client.
v0.2 supports the `exact` scheme with USDC only.

## Two profiles

Every command runs against **mainnet** (the default) or **testnet**
(`--testnet`). `testnet` is the umbrella for Base Sepolia and Solana Devnet:
`--testnet` selects the profile, while `--networks`/`--network` names a chain.
The profiles have separate policy, ledger, cache and lock; they share the wallet
keys. A mainnet payment is real money — keep the balance small.

```sh
~/.x402/mainnet/policy.json
~/.x402/testnet/policy.json
```

A v0.1 layout at the root (`~/.x402/policy.json`, `ledger.jsonl`, `cache/`) is
refused with exit `5` and the paths are named. Never move, edit or delete it on
the user's behalf: ask them to move it into `testnet/`, or delete and re-init.

## First run

```sh
x402-buy init
```

This creates `~/.x402/` with a wallet key and a **closed** policy for each
profile: every cap is zero, no host is allowed, and mainnet starts with
`confirmAbove: 0`. The command prints the wallet address and the policy paths.
Fund the address only after the user has opened the policy they intend to use.

`init --networks base-sepolia,solana-devnet` also creates the Solana key;
`--import` reads an existing key from stdin or `--key-file`, never argv.

`init --profile mainnet|testnet` picks which profile a re-init targets (default
mainnet). `--force` rewrites that profile's policy, first copying the old file
to `policy.json.bak-<timestamp>`, and leaves an existing policy in the other
profile untouched; a testnet re-init never resets a mainnet budget. The wallet
keys are shared, so `--force` also replaces them and copies the old set to
`keys.backup-*`; confirm the new address before funding it.

## Never edit the policy yourself

The policy has five keys (`maxPerRequest`, `dailyBudget`, `dailyCount`,
`confirmAbove`, `allow`).
**Never edit either `policy.json` yourself — ask the user to do it.** The files
are mode `0444` as deterrence, not a boundary: a shell-capable agent can change
them. The real limits are the small wallet balance and code that refuses to
spend. See `{baseDir}/references/security.md`.

In the mainnet profile every `allow` entry must name `network` (`base` or
`solana`); an entry for a testnet network is rejected. In the testnet profile
`network` is optional; an entry without it may match either testnet network.

## Commands

```sh
x402-buy status
x402-buy pay <url> [--method GET] [--data -] [--header 'k: v']... [--idempotency-key k] [--testnet]
x402-buy receipts [--limit 20] [--testnet]
x402-buy resolve <requestId> <settled|failed> [--testnet]
```

- `pay` probes first. A response that is not `402` is printed and costs
  nothing. A `402` is paid only if the host, USDC asset, network, scheme,
  price and (optional) `payTo` pin all pass the policy.
- Without `--testnet`, `pay` uses the mainnet profile and will not touch a
  testnet network's USDC or facilitator.
- `--data -` reads the request body from stdin.
- A replay within 120 seconds, or a matching `--idempotency-key`, prints the
  cached body and sends nothing.
- `receipts` is the audit trail: `settled`, `unknown`, `denied`, `aborted`,
  `resolved-settled`, `resolved-failed`.
- `resolve` is only for an `unknown` outcome. It is a human decision; never
  guess `settled` or `failed` for the user.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| `0` | success (or a non-402 response) | use stdout |
| `2` | policy denied | do not retry a rewritten URL; tell the user which rule failed |
| `3` | approval required but no TTY, or the typed amount did not match | ask the human to run it in a real terminal; do not allocate a pty or answer the prompt |
| `4` | payment outcome **unknown** | money may have moved; do **not** retry; give the user the requestId and ask them to run `x402-buy resolve <requestId> settled\|failed` |
| `5` | local or pre-payment failure; nothing was signed | fix the cause and retry. This includes `another x402-buy is running` (the lock is busy), probe failures (`nothing was signed`), and a refused v0.1 layout |
| `6` | paid, but the remote response failed | the ledger row is `settled`; show the error/body; a retry pays again |

## Approval

If the amount is above `confirmAbove`, the human must **type the amount** at
the prompt, not `y`. A non-interactive run is denied with exit `3` and
nothing is signed. Do not try to satisfy the prompt programmatically.

## References

- `{baseDir}/references/networks.md` — the four networks, USDC addresses, the
  profile boundary and the facilitator.
- `{baseDir}/references/security.md` — what the policy, lock, TTY prompt and
  key files do and do not protect.