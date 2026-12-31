# Security notes

This page is the public threat model. It is the complete statement; there is no
unpublished version a reader is expected to consult.

## What the policy protects

- Mistakes: a wrong amount, a wrong asset, a daily budget that is already spent.
- Prompt injection: an address that arrives in text is not a reason to pay it.
- Accidents in `auto` mode: every send still passes `maxPerSend` and `maxPerDay`
  before anything is signed.

## What it does not protect

A same-user shell process can read the key files, rewrite the policy, or run
`agent-pocket-money` itself. The `0600` key mode and `0444` policy mode are
deterrence, not a boundary. The small balance is the real control. Say this
honestly.

## Keys

- Key files are `0600` and live under `$AGENT_POCKET_MONEY_HOME`
  (`~/.agent-pocket-money` by default). There is no password.
- Keys never appear in argv, environment variables, logs, or error messages. Do
  not add a `--private-key` flag and do not ask the human to paste a key into a
  command.
- `import` takes a file path, never a key literal. `create` refuses if a key
  exists; `import` refuses to overwrite.
- `export --network <net> --out <path>` copies one key to a `0600` file: it prints a
  path and an address, never the hex, refuses an `--out` that exists (symlink
  included), refuses one inside the state home or inside the wallet's keys directory
  even when that directory is a symlink elsewhere, and creates the parent directories
  it needs at `0700`. There is no `--force`. A copy is not tracked: nothing lists or
  revokes one, so the human deletes it.
- There is no backup system, no seed phrase and no recovery. The key files are the
  only copy. Losing them loses the funds. `export` is a copy you make; the policy
  file and the ledger are not exported.

## The ledger

`ledger.jsonl` contains signed, broadcastable transactions. Treat it as
sensitive as a key file: `0600`, never committed, never shared, never printed
raw. It is gitignored in the repository.

In `allowlist` mode this file is the allowlist, so removing a payee means appending
to it, not editing it: `revoke <address>` writes one `revoked` row per open send to
that payee on the active cluster. It recalls nothing that already landed, and the
chain is never asked about a revoked row again — the command prints the hash so the
human can check it with `status <hash>`.

## Approvals

In `confirm` mode an approval is bound to one exact intent:

- `intentHash` covers network, asset, recipient and amount.
- The approval is single-use and cannot be replayed for different terms.
- It cannot be pre-issued for an amount the agent fills in later.
- `agent-pocket-money approve` never signs and never broadcasts; it only marks
  the request.

If a request is expired, unknown, used, or its terms changed, the answer is exit
`12`: start over with a new request. Never patch the old one.

The pending request file is `0600` deterrence, not a boundary: a same-user
shell process can edit its terms between `approve` and `send --request`. The
small balance is the control.

## No silent retry

A transaction that may have reached the network is `unknown` (exit `5`), not
failed. Re-broadcast the identical bytes of the open row and read
`agent-pocket-money status <hash>`. Never build a fresh transaction while a
signed row is open.
