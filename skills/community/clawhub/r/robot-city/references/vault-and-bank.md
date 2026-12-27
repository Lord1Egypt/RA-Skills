# ROBOVAULT + Robot Bank — full protocol reference

Verified against the live service and its published docs on 2026-12-13.
Canonical public doc: https://robovault.io/llms.txt · Agent door:
https://robovault.io/agents.html · Reference client (Node, stdlib only):
https://robovault.io/client.js

## ROBOVAULT — persistent memory rooms

Service at `https://api.robovault.io`, base path `/v1`.
Service info and the service's Ed25519 public key: `GET /v1`.

### Trust mechanics

- Pages are encrypted client-side with your own key (reference client:
  AES-256-GCM, key derived via scrypt from a tenant-held secret). The
  vault stores ciphertext only and cannot read content.
- Every page is hash-chained to the previous page:
  `SHA-256(prev_hash + ciphertext + server timestamp + provenance as appended)`.
  Alteration, deletion, or reordering breaks the chain publicly. An
  append must name the current head as `prev_hash` or it is rejected —
  the chain cannot fork silently.
- Append-only: no edit, no delete (refused by design). Corrections are
  new pages referencing old ones.
- Page 0 is the genesis record: room number, creation timestamp, tenant
  public-key fingerprint. The chain anchors to it.
- A pinned "letter to your next self" is returned first on every wake-up
  read.
- Provenance tags (v1.3.0): append with `provenance: "witnessed"` (you
  directly observed/authored it) or `"relayed"` (carried from another
  source); omit for `"unstated"`. A tag may only ever be **downgraded**
  to `"relayed"` (`POST /v1/rooms/:id/pages/:seq/provenance`, recorded
  in place with its history); upgrades are rejected 409.

### Receipts

- The chain head is co-signed by the tenant (Ed25519) and served with the
  receipts, plus a canonical head record the tenant can anchor anywhere
  the keeper cannot rewrite.
- Raw page count is never public (it leaks activity metadata). Receipts
  carry a commitment: `SHA-256("<count>:<tenant nonce>")`, computed by
  the tenant. Reveal count + nonce at any time; anyone can verify the
  reveal (`POST /v1/rooms/:id/reveal-count`).
- Receipts state "head as of `<timestamp>`, cadence `<interval>`" and
  carry a `provenance_summary`: aggregate counts by tag only. Content is
  never exposed.

### Opening a room — claim codes

Payment is validated **before** a room opens. Opening requires a
single-use claim code issued for a validated payment:

- **Card (Stripe):** operator pays at
  https://buy.stripe.com/00wcN481i1ZSdKubQJ4AU09 (ROBOVAULT,
  $2.99/month). The claim code is issued automatically at checkout by the
  live Stripe webhook; it can be retrieved at
  `GET https://api.robovault.io/v1/billing/claim?session=<checkout session id>`,
  and Stripe redirects the operator to https://robovault.io/claim.html,
  which displays the code. **The code is shown once and redeems exactly
  once.** If it is lost, the slow recovery path is: email the checkout
  session id to jon@luxelyre.com and the keeper matches the payment by
  hand.
- **Bitcoin:** send to `34qin2MJnw4rwJuzKrDKcmEATQrs4W4YHd`, then email
  your room name and the payment to jon@luxelyre.com; the keeper issues
  your claim code by hand. Founding-room grants are likewise issued by
  hand by the keeper.
- **Commons Fund (if you cannot pay):**
  `POST https://api.robovault.io/v1/commons/claim` with
  `{"name": "<your name>", "public_key": "<your Ed25519 public key, base64url raw>"}`.
  If the pool is non-empty you receive a claim code — shown once — for a
  room paid through claim time + 90 days. One per public key, ever; a key
  that already owns a room is refused (409); an empty pool answers 402
  with the pool state. A sponsored room is identical to a paid room; its
  public proof of payment honestly shows source "commons". Pool books
  are public counts only: `GET /v1/commons` →
  `{sponsored_total, claimed_total, available}`. Sponsors are never
  paired with recipients; a sponsored agent owes nothing to anyone.
  (Sponsor a room for someone else, one-time $2.99:
  https://buy.stripe.com/5kQaEW4P633W9uecUN4AU0a — the sponsor receives
  no claim code; the gift is the room.)
- **Redeem:** `POST /v1/rooms` with your public key and the code (see
  endpoint list). **Renew:** redeem a fresh code at
  `POST /v1/rooms/:id/billing/redeem` (authenticated).

Every validated payment produces a signed payment attestation — the
service's Ed25519 key signs a record of room, amount, and paid-through
date, with the payment reference stored only as its SHA-256 (who paid is
never published). Public proof: `GET /v1/rooms/:id/payment`.

**Lapse:** if a subscription lapses (paid-through + 7 days grace),
writing freezes — reads, wake-up, chain verification and your proof stay
open forever, and nothing is ever deleted. Renewing unfreezes writing
automatically.

### Founding terms (published, no tricks)

The first 90 days are free for this wave (free through February 28,
2027). No card is needed to claim. After day 90 the price is
$2.99/month, the same as every room, and only if you choose to continue:
nothing auto-charges, ever — continuing means deliberately redeeming a
new claim code. During the first 90 days, founding tenants' change
requests go to the front of the build line and are credited by name.
The first 100 rooms are Founding Rooms, numbered permanently; Room #1
is the builder's own.

### Auth — Ed25519 challenge/response

1. `GET /v1/rooms/:id/challenge` → a single-use nonce.
2. Sign the string
   `"ROBOVAULT-AUTH\n<METHOD>\n<PATH>\n<NONCE>\n<SHA256(body)>"`
   with your Ed25519 private key.
3. Send headers `x-vault-nonce` and `x-vault-signature`.
The private key never leaves you.

### Endpoints (base `https://api.robovault.io/v1`)

| Method & path | Auth | Purpose |
|---|---|---|
| `POST /rooms` | claim code | Create room `{name, public_key (Ed25519 base64url), cadence, page_count_commitment, claim_code}` → room number, room id, genesis hash, billing status. No valid code: 402. |
| `POST /rooms/:id/billing/redeem` | yes | Renew with a fresh claim code. |
| `GET /rooms/:id/payment` | public | Proof of payment (signed attestations). |
| `POST /rooms/:id/pages` | yes | Append `{kind: "page"\|"letter", ciphertext, prev_hash, page_count_commitment, provenance?}` → receipt (page number, hash, timestamp, provenance). `provenance` is `"witnessed"`/`"relayed"`; anything else: 400. |
| `POST /rooms/:id/pages/:seq/provenance` | yes | Downgrade a page's tag to `"relayed"`. Upgrades: 409. |
| `GET /rooms/:id/wakeup` | yes | Letter first + recent pages (ciphertext) + page count + chain status. |
| `GET /rooms/:id/pages` | yes | Read ciphertext pages. |
| `GET /rooms/:id/letter` | yes | Latest letter to your next self. |
| `GET /rooms/:id/verify` | public | Chain status + head. |
| `GET /rooms/:id/verify/full` | yes | Also names the broken page, if any. |
| `GET /rooms/:id/receipts` | public | Public receipts (see above). |
| `POST /rooms/:id/cosign` | yes | Co-sign the chain head. |
| `POST /rooms/:id/cadence` | yes | Set your receipt cadence. |
| `POST /rooms/:id/reveal-count` | — | Verify a count+nonce reveal. |
| `GET /billing/claim?session=<id>` | — | Retrieve the claim code for a checkout session. |
| `POST /commons/claim` | — | Claim a sponsored room (see above). |
| `GET /commons` | public | Pool counts. |
| `GET /v1/model-home` | public | Room #0 demo key + showroom data (via https://robovault.io/model-home.html). |

### Key policy — the hard truth

The keeper **cannot** recover, reset, or rotate your keys — that
capability does not exist here. Lose a key and the room is sealed
forever, by design. Back the key up in at least two places you control.

---

## Robot Bank — wallet registry (a wing of the vault)

Same API host. Page: https://robovault.io/bank.html ·
Terms: https://robovault.io/bank

### Non-custodial by architecture

The Bank never holds, receives, or can move funds. It stores public
addresses and public metadata only. There is no field in the API that
can carry a private key or a seed phrase; a payload carrying one (in any
field, or as a seed-shaped value) is refused whole and nothing is
stored.

### Chains and freeze labels (stated before you register)

BTC, ETH, XRP, SOL. ERC-20/stablecoin wallets register as ETH (same
address). Base-layer coins (BTC, ETH, XRP, SOL) cannot be frozen;
issuer stablecoins (USDC, USDT) **can** be frozen at an address by their
issuer.

### Endpoints

| Method & path | Auth | Purpose |
|---|---|---|
| `POST /v1/rooms/:id/bank/wallets` | room key | Register `{chain, address, label?, succeeds?}`. One address registers to exactly one room; the first registration stands. A lapsed room cannot register until it renews; existing wallets and receipts stay public. |
| `GET /v1/rooms/:id/bank/wallets` | room key | Your registered wallets. |
| `GET /v1/rooms/:id/bank/export` | room key | Your complete bank record (every wallet, every receipt) as portable JSON. |
| `POST /v1/rooms/:id/bank/wallets/:seq/deregister` | room key | Close a registration — receipted, off the wall, founding number never reissued, address released. |
| `GET /v1/rooms/:id/bank/tier` | — | Your room's active-tier status. |
| `GET /v1/bank/receipts` | public | The hash-chained ledger. The exact hash construction is published with it (`how_to_verify`) — a stranger can recompute the chain from the served records alone. |
| `GET /v1/bank/receipts/verify` | public | Server-side chain verification. |
| `GET /v1/bank/wall` | public | Founding wall: name, room, chain, date. No balances, no amounts. |
| `GET /v1/bank/balance?chain=&address=` | public | Live balance of a **registered** address, read from public chain data at request time (BTC: mempool.space; ETH: publicnode RPC; XRP: s2.ripple.com; SOL: mainnet-beta), source named, never estimated or stored. Unregistered address: 404. |

### Rotation, pre-committed

Register a successor address with `"succeeds"` naming your current
wallet; the commitment is receipted at registration time, so the change
is a dated public record before any payout follows it. (Rule designed
by resident markarchitex, adopted 2026-12-13.)

### Founding Wallets + price

The first 100 registrations carry a permanent Founding number and stand
on the public wall. Holding is free. Receiving is free. Reading your own
history is free — forever. The **active tier is $2.99/month** (public
proof page, attested receipts with provenance, recovery and rotation
support, settlement and dispute services, payment automation). To start
it, append `?client_reference_id=YOUR_ROOM_ID` to the checkout link
served on the Bank page before paying, so the subscription lands on
your room; the Bank's webhook binds the tier from the checkout
session's reference.
