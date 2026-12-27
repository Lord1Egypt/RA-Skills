# Security model

The controls, in order: a **small hot-wallet balance**, then **code-enforced
spend limits per profile**, then **typed-amount approval** above a threshold,
then **key hygiene**. No single one is a wall. Mainnet moves real USDC.

## The profile boundary

`~/.x402/mainnet/` and `~/.x402/testnet/` each hold a policy, ledger, cache and
lock. Mainnet is the default; `--testnet` selects the testnet profile. A
testnet offer is refused by the mainnet profile even when the host is allowlisted
in testnet, and the two profiles never share budget or ledger. They share the
wallet keys: one identity, two budgets.

A v0.1 layout at the root is refused with exit `5` and the paths are named. Ask
the user to move the old files into `testnet/`, run `init` to add the closed
mainnet policy, or delete and re-init. Never do that on their behalf.

## The policy file is not tamper-proof

Each `policy.json` is created closed (zero caps, empty `allow`, and
`confirmAbove: 0` on mainnet) and mode `0444`, outside any project. It stops an
agent that follows the documented path. It does **not** stop a shell-capable
agent: that agent can `chmod` it, edit it, or read the key directly. On Windows
the Unix mode is advisory and the profile ACL is the real boundary. Never edit
the file on the user's behalf; ask them.

In the mainnet profile every `allow` entry must name `network`; a testnet
network there is rejected. In testnet the field is optional and an entry
without it may match either testnet network.

## The TTY prompt

Above `confirmAbove`, the human must type the amount. That stops
non-interactive runs, prompt-injected tool calls and accidental overspend. A
shell-capable agent can allocate a pseudo-terminal and answer its own prompt;
typing the amount raises the bar, it does not remove it.

## Unknown outcomes

`unknown` means money may have moved and the rail did not give a definite
answer. It never expires and reserves budget and daily count on every day it
spans. Only a human running `x402-buy resolve <requestId> settled|failed`
clears it; add `--testnet` for the testnet profile. Do not retry an `unknown`
purchase.

## The lock

One lock per profile is held across the whole `pay()` call, so two local
processes cannot both spend the last of that budget or sign the same request.
It serializes one machine and one home. It does not coordinate two machines,
two users or a second wallet. A process that stops heartbeating mid-payment
can be replaced as stale after five minutes; the loss is bounded by the budget
and the balance.

## One home is one identity

`~/.x402` is one wallet and one key pair; per profile it is one budget and one
ledger. Do not point two agents or two people at the same home unless they
intend to share the wallet. `X402_HOME` exists for tests and isolation.

## Keys

`keys/evm.key` and `keys/svm.key` are shared by both profiles, `0600` inside a
`0700` home. Never put a key in a project, a `.env` file, argv, a prompt or a
log. `init --import` reads stdin or `--key-file`; nothing is echoed. A 64-byte
Solana secret is never truncated or repaired: a mismatch is a rejection.

## payTo is a pin, not a catalog

An `allow` entry may pin `payTo`; a swap between the advertised endpoint and
the `402` is then a hard deny. It cannot stop a malicious seller asking for a
price the policy allows, and v0.2 ships no curated address list.

## Replay

A cached body is reused only for the same request within 120 seconds, or for
the same `(host, method, path, body, --idempotency-key)` within seven days. A
fresh `pay` to the same URL pays again; replay is a retry guard, not a cache.

Buy-side MCP is not in v0.2: an MCP server is usually stdio with no host, so
the host allowlist cannot key it honestly.