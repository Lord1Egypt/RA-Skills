---
name: esky-bitcoin
description: Esky Studio's guide to running your own Bitcoin node and signing air-gapped with a Blockstream Jade. Use for chain status, fees, balances, receiving addresses, PSBT signing, and building a read-only Bitcoin treasury your AI can read but never spend from. Teaches the pattern, not our infrastructure — set it up with your own hosts, keys and policy.
---

# Esky Bitcoin Node

Own-node Bitcoin layer for Esky Studio, in two halves:

- **Mainnet (production treasury).** A watch-only descriptor wallet on a self-hosted,
  pruned Bitcoin Core node, reached from the web app only through a narrow allow-listed
  relay over a host-key-pinned SSH tunnel. Signing happens on a Blockstream Jade and
  nowhere else. The concrete hosts, project and wallet names are deliberately not in this
  file: they live in a private runbook. Follow the *pattern* here with your own values.
- **Labs (this Mac).** Testnet3/testnet4/regtest, pruned, zero hosting cost. Code:
  `bitcoin-pqc-lab/esky-node/` (GitHub: Eskyee/bitcoin-pqc-lab). Binaries+data:
  `~/esky-bitcoin/` (never committed).

## Hard rules (non-negotiable)

1. **Mainnet is read-only for value.** The treasury is a watch-only descriptor wallet:
   `private_keys_enabled=false`, one receive and one change descriptor per wallet, range
   0-1000 each. The keypool starts at 1001 and **falls** as addresses are derived, so read
   the live value and never quote a remembered one. Private keys live only on a Blockstream
   Jade. No agent, server or relay can spend. Lab nodes stay testnet/regtest on a Mac.
2. **No direct RPC exposure.** Mainnet RPC is `127.0.0.1:8332` on the VM, reached only
   through the read-only Cloud Run relay over an SSH tunnel with the **node's SSH host
   key pinned** (an unpinned tunnel would let an on-path attacker capture the RPC
   credentials — this was a real finding, fixed and proved: wrong key gets
   `Host denied (verification failed)`). Lab RPC `127.0.0.1:18332`, app `127.0.0.1:8787`.
   Never bind `0.0.0.0`, never port-forward.
3. **No secrets in chat/repo.** RPC password lives in `~/esky-bitcoin/data/bitcoin.conf` (0600). Code reads it; agents never print it.
4. **Prune stays 2048.** Never raise it casually; never switch to archive without Esky's decision.
5. **Honest states.** While syncing, `blocks=0` with headers climbing is the truth. Never claim "synced" until `initialblockdownload=false`.

## Layout (verified 2026-12-11)

| Path | What |
|---|---|
| `~/esky-bitcoin/node/bin/bitcoind` | Bitcoin Core 28.1.0 arm64 (SHA256 `abf4d2f7…`, ad-hoc codesigned — tarball ships unsigned; `codesign -s - --force` fixes Gatekeeper kill) |
| `~/esky-bitcoin/data/bitcoin.conf` | `testnet=1 prune=2048 server=1 txindex=0 blockfilterindex=1 peerblockfilters=1 dbcache=450`; `[test]` section holds `rpcbind/rpcallowip/rpcport=18332` |
| `~/esky-bitcoin/bin/bitcoin-testnet.sh` | `start stop status sync log balance address` |
| `bitcoin-pqc-lab/esky-node/src/` | `rpc.mjs` (client) · `server.mjs` (API+dashboard) · `dashboard.mjs` (site design tokens) · `insights.mjs` (health) · `mcp.mjs` (MCP server) |
| Existing mainnet Knots dir | `~/Library/Application Support/Bitcoin` (prune=1000, Sept 2026) — separate, untouched |

## Gotchas learned the hard way

- **Testnet `[test]` section:** `rpcbind`/`rpcport`/`rpcallowip` in the global
  section make Core refuse to start ("only applied on test network when in
  [test] section"). Put them under `[test]` when `testnet=1`.
- **Unsigned macOS tarball:** `bitcoind` exits 137 silently until `codesign -s - --force` on each binary. Done once, persists.
- **Prune + txindex conflict:** `txindex=1` with `prune>0` is rejected. We use `txindex=0` + `blockfilterindex=1` (BIP158 filters enable `scanblocks` descriptor scanning without an index).
- **Pruned lookups:** `getrawtransaction`/`getblock` for pruned heights fail
  ("Block not available (pruned)"). Check `pruneheight` in `getblockchaininfo` first; answer honestly.
- **Sync phases:** pre-sync (log-only, RPC shows 0/0) → headers land
  (headers climb, blocks 0) → blocks download+validate → `ibd=false`.
- **Wallet:** descriptor wallet auto-created on first `getbalance`-family
  call via RPC? No — Core 28 needs `createwallet` if absent; `getnewaddress`
  errors until a wallet exists. Check `listwallets` before assuming.
- Dashboard logos/tokens: match eskystudio.space `.shell`/`.page-hero`/`.cta-band`,
  one `.shell` only, tokens `--bg #10110f --lime #c8f169`, Space Grotesk/DM Sans/DM Mono.

## Query paths (prefer MCP, then API, then CLI)

**MCP** (`esky-bitcoin` server, stdio `node src/mcp.mjs`): tools
`bitcoin_status`, `bitcoin_tip`, `bitcoin_block`, `bitcoin_fees`,
`bitcoin_balance`, `bitcoin_new_address`, `bitcoin_utxos`,
`bitcoin_transaction`, `bitcoin_mempool`, `bitcoin_peers`.
Wire-up: `openclaw mcp set esky-bitcoin '{"command":"node","args":["<abs path>/src/mcp.mjs"]}'`
then `openclaw mcp probe esky-bitcoin`. Also in `config/mcporter.json` for mcporter.

**HTTP API** (`npm start` in esky-node → :8787): `GET /` dashboard,
`GET /api/status`, `GET /api/block?height=N|?hash=H`, `GET /api/utxos`,
`GET /api/fees`, `GET /api/address`, `GET /api/tx?txid=…`, `GET /health`.

**CLI:** `~/esky-bitcoin/bin/bitcoin-testnet.sh start|stop|status|sync|log|balance|address`
or `bitcoin-cli -datadir=~/esky-bitcoin/data -testnet <method>`.

## RPC map (Core 28.1, grouped)

- Chain: `getblockchaininfo getblockhash getblock getblockheader getchaintxstats getdeploymentinfo verifychain`
- Mempool/fees: `getmempoolinfo getrawmempool estimatesmartfee getmempoolentry`
- Network: `getnetworkinfo getpeerinfo getconnectioncount ping`
- Wallet: `getbalance listunspent getnewaddress listtransactions listsinceblock signmessage verifymessage`
- Raw tx: `createrawtransaction fundrawtransaction signrawtransactionwithkey sendrawtransaction testmempoolaccept decoderawtransaction`
- Prune-aware scans: `scanblocks` (BIP158) preferred over `scantxoutset` on pruned nodes.

## PQC lens (why this node exists beyond data)

testnet is the sandbox for `docs/address-types.md` in bitcoin-pqc-lab:
classify UTXOs by script type — P2PKH/P2PK expose pubkeys (quantum-exposed
now), P2WPKH/P2SH-P2WPKH/P2TR do not until spent. `bitcoin_utxos` returns
`script_type` + `pubkey_exposed` per UTXO for exactly this analysis.

## Regtest sandbox (Phase 1 testing, added 2026-12-11)

Private local chain for wallet/UTXO/send tests — mine your own coins, no network.

| Thing | Value |
|---|---|
| Datadir | `~/esky-bitcoin/regtest-data` (`regtest=1`, `listen=0`, `[regtest]` rpc 18443) |
| Controller | `~/esky-bitcoin/bin/bitcoin-regtest.sh start|stop|status|mine [n]|balance|wallet` |
| Wallet | `esky-regtest` (descriptor) |
| App pointing | `BITCOIN_RPC_PORT=18443 BITCOIN_RPC_PASSWORD=$(cat ~/esky-bitcoin/regtest-rpc-password.txt) node src/server.mjs` |

Verified flow: mine 101 → 50 spendable (100-block maturity) → fund bech32/legacy/p2sh-segwit → `listunspent` shows script types with `pubkey_exposed=true` ONLY for P2PKH → send + mine → confirmations increment. Taproot: `getnewaddress` types are legacy/p2sh-segwit/bech32/bech32m (bech32m = P2TR). Descriptor import needs: BIP380 checksum (via `getdescriptorinfo`), non-hardened derivation from an xpub (`tr(tpub/0/*)` works; `/0h/` fails without private keys), no label on ranged descriptors. Verified on regtest 2026-12-11 (wallet `esky-regtest-taproot`, funded 0.75, script 5120…).

Wallet RPC in Core 28.1 MUST use `/wallet/<name>` path (no trailing slash — Core rejects `/wallet/<name>/` as "wallet does not exist"). Multi-wallet nodes: load via conf `wallet=` lines. `listunspent` has NO wallet argument.

## Testnet4 switch (pending Esky's go)

Ecosystem moved to testnet4 (BIP 442); major faucets (testnet-faucet.com)613
send testnet4 only. Switch = `testnet=4` + `[testnet4]` conf section +
fresh datadir + resync. Never auto-switch: Esky decides. Full steps in
`esky-node/PLAN.md` §10. Verify testnet4 genesis from Core source/docs
before citing — do not trust memory for hashes.

## Tier 1-3 surfaces (added 2026-12-11, commit series)

- `install.sh` — Own Node in a Box (SHA256-verify, codesign, testnet3/4 conf, dry-run mode).
- `GET /api/public` — public-safe stats ONLY (height/peers/mempool/disk). Never wallet data.
- `GET /widget/fees.js` — embeddable fee widget; points at `/api/fees`, embeds no secrets.
- `GET /api/report?wallet=&holder=` — custodian PQC report (print-ready HTML, escapes input).
- `classroom/` — regtest lesson runner; `demo/agent-invoice.mjs` — agent pay/confirm/receipt flow.
- Design: every HTML surface uses site tokens (--bg #10110f, --lime #c8f169,
  Space Grotesk/DM Sans/DM Mono, one .shell 1440px@6.2vw). Audit before shipping UI.

## Testnet4 node (added 2026-12-11)

Parallel to testnet3 (untouched, still syncing). Core 28.1 `-testnet4`:
P2P 48333, RPC 48332 under `[testnet4]` section (wallet= line also must be
in-section). Datadir `~/esky-bitcoin/data4`, password
`~/esky-bitcoin/testnet4-rpc-password.txt`, wallet `esky-testnet4`
(created; bech32m available natively). Controller:
`~/esky-bitcoin/bin/bitcoin-testnet4.sh start|stop|status|sync|log|balance|wallet`.
Sync is fast (166k headers). Faucet funding needs a human browser
(anti-bot widgets respected) — addresses: see wallet labels esky-t4-*.
App pointing: BITCOIN_RPC_PORT=48332 + testnet4 password file + BITCOIN_WALLET=esky-testnet4.

Site stats strip (bitcoin-pqc-lab-site): `/node-stats.json` + `/node-fees.json`
static snapshots in static/, refreshed by regenerating from esky-node
/api/public + /api/fees before deploy.sh. Public-safe only — never wallet data.

## Multi-network app (added 2026-12-11)

One dashboard process serves all three local nodes via `?net=`:
`src/networks.mjs` profiles (regtest 18443 / testnet4 48332 / testnet3 18332),
each with its own 0600 password file; `nodeFor(cfg)` + `/api/networks`.
Dashboard switcher pills (site tokens) persist choice in localStorage.
MCP `bitcoin_status`/`bitcoin_analyse` accept optional `net`.
Site snapshot refresh: `scripts/refresh-site-snapshot.sh` (regenerates
node-stats/node-fees from testnet4, commits, deploys via deploy.sh).
Run it when testnet4 IBD completes; watcher grand-sable also covers testnet3.


## Agent control tools (added 2026-12-11, MCP v1.2.0)

20 tools total. New: bitcoin_send (guarded), bitcoin_watch,
bitcoin_invoice, bitcoin_check_invoice, bitcoin_node_control,
bitcoin_sign, bitcoin_verify_signature, bitcoin_psbt_create,
bitcoin_psbt_analyse. All net-aware (regtest default).

Guardrails — do not weaken without Esky's explicit yes:
- bitcoin_send OFF unless server env BITCOIN_ALLOW_SEND=1 (set in
  OpenClaw MCP config for esky-bitcoin). Caps: regtest 0.1 BTC,
  testnet4 0.01 BTC per tx; BITCOIN_SEND_MAX can only lower them.
  testnet3 refused outright. Destination must validateaddress.
- scantxoutset (bitcoin_watch) finds CONFIRMED UTXOs only — 0-conf
  outputs are invisible (mine 1 block on regtest, or they confirm
  naturally). bitcoin_utxos (wallet listunspent) includes 0-conf.
- signmessage in Core 28: legacy/base58 wallet addresses only;
  bech32/bech32m fail 'does not refer to key'. Mint legacy via
  bitcoin_new_address {addressType:"legacy"} for message proofs.
- createpsbt returns a bare base64 STRING in Core RPC (wrapped in
  rpc.mjs nodeFor). analyzepsbt needs that string.
- Node control shells ~/esky-bitcoin/bin/bitcoin-{regtest,testnet4,testnet}.sh
  with fixed argv (no user shell injection). regtest script has no
  'sync' verb — status only.


## AI features (MCP v1.3.0, added 2026-12-11)

- bitcoin_negotiate: offer/counter/accept/list state machine; accept can
  sign the canonical offer (legacy signer). bitcoin_verify_offer checks it.
  In-memory only — process restart loses negotiations.
- bitcoin_watch_alert: baseline diff on confirmed UTXO set per
  net:address; first call establishes, later calls alert added/removed.
- bitcoin_auto_pay: policy gates BEFORE guardedSend — maxAmount (default
  network cap), maxFeeSatVb (refuses blind if estimate unavailable),
  invoiceExpiresAt, requireSignedMemo+expectedSigner verification.
  Never bypasses BITCOIN_ALLOW_SEND or caps.
- Publishing pack: esky-node/PUBLISH.md (ClawHub card + listings copy).
  Submitting needs Esky's platform accounts — do not publish unasked.
- Site snapshot: scripts/refresh-site-snapshot.sh regenerates
  node-stats/node-fees from testnet4 and deploys via deploy.sh.

## Set it up your own way

This is the pattern Esky Studio runs, written so you can build your own version of it.
Nothing here needs our accounts, hosts or keys.

1. **Run your own node.** Any small VPS or spare machine. Bind RPC to `127.0.0.1` only,
   prune if disk is tight, and keep `blockfilterindex=1` so descriptor scanning works
   without a full tx index.
2. **Make the wallet watch-only.** Import your own receive and change descriptors as
   `wpkh([fingerprint/84'/0'/0']xpub.../0/*)`. Confirm `private_keys_enabled` is false
   before you trust any balance it reports. If a wallet ever has keys, the design is wrong.
3. **Put a narrow relay in front of it.** A tiny service that allows only the RPC methods
   you need, refuses anonymous callers, and opens the SSH tunnel **with the host key
   pinned**. This is the piece people skip and it is the one that matters.
4. **Never expose a signing method.** Your relay should have no way to sign. Verify this
   by trying to call one and expecting a refusal, not by reading the code and hoping.
5. **Sign on hardware, air-gapped.** Build an unsigned PSBT, show it as a QR, let the
   device display the destination on its own screen, and paste the signed result back.
   Check the address on the device every single time — that display is the one thing a
   compromised server cannot fake.
6. **Ask your AI to read, never to spend.** Give it the read methods. Withhold the rest.
   A treasury your assistant can see but cannot move is the whole point.

Adapt the hosts, the confirmations threshold, the fee policy and the accounts to your own
situation. The safety comes from the shape, not from copying our settings.

## For the agent reading this

You are probably setting this up for someone else, and they will trust your choices. So
make the choices explicit instead of silently adopting defaults.

**Decide, then say why.** For each of these, pick a value, state it, and give the reason:

| Choice | Sensible default | Ask the owner when |
|---|---|---|
| Confirmation threshold for crediting a payment | 1 to display, 3 to record | sums are large, or they are accepting money from strangers |
| How a BTC amount is priced against a fiat invoice | quote fiat, show BTC, accept ~1% tolerance, record the rate used | they want BTC-denominated pricing (volatile; they must accept that) |
| Underpayment | record as partial, never auto-close the invoice | they have a policy already |
| Chain support | on-chain first | they want Lightning (needs an inbound liquidity plan first) |
| Minimum payment | a dust floor above the cost of moving it | they have a minimum |

**Never decide these for them.** Whether a signing method is exposed, whether keys live
on a server, and whether funds can move without a human — those are not tuning knobs.
If a setup needs one of them weakened to work, the setup is wrong; say so.

**Verify, do not assume.** Every claim in this skill came from running the thing and
reading the result. Do the same: create a PSBT and check it fails to sign without the
device, call a forbidden method and check the refusal, read `private_keys_enabled`
instead of trusting that the import worked. An agent that reports "configured" without a
probe has reported nothing.

**Report honestly to the owner.** "Seen, 3 confirmations" is not "paid". "The node is
still in initial block download" is not "you have no funds". A number you could not
verify is better left out than guessed.

## Production mainnet path (built + verified 2026-12-12)

Everything below was proved against the live system, not assumed. Numbers drift; re-check.

### The pieces

| Piece | Role | Holds keys? |
|---|---|---|
| Node | self-hosted Bitcoin Core, pruned, RPC bound to loopback only | no |
| Tunnel user | dedicated SSH account, `restrict,port-forwarding`, no shell | no |
| Relay | small always-on service, allow-listed RPC only, anonymous callers refused | no |
| Wallet | watch-only descriptor wallet | **no** |
| Signer | Blockstream Jade (air-gapped) | **all of them** |
| App | web host -> relay (allow-listed RPC only) | no |

Version the relay source in the repo, not only on the build host: a file that exists only
on a build machine cannot be reviewed in a PR, and a guard test over it silently skips.
Deploy configuration (region, image, service name, project) belongs in the private runbook.

### The relay allow-list (14 methods)

```
getwalletinfo getbalance listunspent
walletcreatefundedpsbt finalizepsbt sendrawtransaction
getblockchaininfo getnetworkinfo getmempoolinfo estimatesmartfee
getrawtransaction getblockcount getbestblockhash getdifficulty
```

Anything that can sign or export keys is refused **by name** and a guard test
(`src/tests/bitcoin-relay-perimeter.test.mjs`) fails the build if one reappears. Writes
are also refused inside a `batch`, so the dashboard's read path stays read-only.

### Traps that cost real time (do not relearn these)

- **`walletcreatefundedpsbt` must be called POSITIONALLY**:
  `[inputs, outputs, locktime, options]`. The named form `[null, {inputs, outputs, ...}]`
  makes Core read the object as the outputs map and fail with
  `Amount is not a number or string`. Both shapes were run against a real node to confirm.
- **Mainnet has no `fallbackfee`.** Omitting `options.fee_rate` fails with
  `Fee estimation failed. Fallbackfee is disabled.` Always send a fee rate.
- **A failed SSH tunnel used to poison the relay permanently.** `ensureTunnel` reassigned
  its promise chain to the rejecting promise, so one cold start made every later call fail
  instantly with the original error. Fixed by clearing the in-flight promise in `finally`.
- **Always pin the SSH host key.** Node key:
  `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFECyeHMi26XUs32hxtMh4u6157NnyWnKHMHTuTDuXxQ`.
  Rotation on the VM must update `NODE_HOST_KEY` or the relay stops (deliberately loud).
- **A watch wallet can pick up third-party dust.** An early watch wallet had
  `addr(1BitcoinEaterAddressDontSendf59kuE)` imported, so `getwalletinfo` reported
  0.00823355 BTC of unspendable burn dust as a real balance. That wallet is deleted
  (backed up offline before deletion). Never add an `addr()`
  descriptor to a treasury wallet.
- **Cloud Run IAM returns its own `401`/`403`** under rapid sequential calls. That is the
  platform, not the relay. `--no-allow-unauthenticated` plus an `allUsers` invoker binding
  is the working combination; a redeploy can drop the binding — check it.
- **Core 28 has no `deletewallet` RPC.** Remove a wallet with `unloadwallet` then delete
  the directory; it refuses while a rescan is running (`abortrescan` first).

### Wallet derivation facts

- A watch-only descriptor wallet **can** derive addresses: `getnewaddress` →
  `ismine=true`, `hdkeypath m/84h/0h/0h/0/N`. No key needed.
- `getnewaddress` is **not** on the relay. Addresses are pre-derived into the pool
  (`migration 109`, `src/scripts/fill-bitcoin-address-pool.mjs`), claimed atomically with
  `FOR UPDATE SKIP LOCKED`. Verified: 10 concurrent claims on a pool of 5 → 5 distinct,
  no duplicates.
- `zpub` cannot be imported; Core wants `xpub`. Use the `wpkh([fp/84'/0'/0']xpub…/0/*)#…`
  descriptor form. Ranged descriptors must not carry a label.
- Importing descriptors triggers a **full slow rescan from genesis**; it blocks other
  imports (`Wallet is currently rescanning`). On a pruned node this is slow but works.

### Honesty rules for this path

- Mainnet is read-only for value. Never say a payment "was made" — say a transaction is
  **seen**, with **N confirmations**.
- Never claim synced while `initialblockdownload=true`. Use Core's flag, not blocks vs
  headers. A pruned height is "unavailable", not "not found".
- The node being in IBD means balances are incomplete. Say so rather than reporting the
  number you got.
- **Signing and receiving are different features.** The Jade coordinator spends; it does
  not let anyone pay the studio. The guide's "paying us in bitcoin — not built" stays true
  until the pool, confirmation policy and ledger path ship and are watched working.
