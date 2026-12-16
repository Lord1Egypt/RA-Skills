# Runseal registry API and pricing canon

## Public registry (live, free)

Base: https://runseal-registry.netlify.app

| Route | What it does |
|---|---|
| `POST /receipts` | Store a receipt. Body is the bare receipt JSON, no wrapper object. First write wins: storing different bytes under an existing id returns 409; re-storing identical bytes is idempotent. On a 409 the first receipt stays stored and nothing is overwritten; retrying with changed bytes keeps returning 409. To see what is stored under that id, GET /receipts/<id>. |
| `POST /verify` | Run the full verification procedure (30 checks) on a receipt JSON. Returns verdict, the checks array (each check has a name and an ok flag), and receipt_id. |
| `GET /receipts/<id>` | Return the stored receipt JSON. |
| `GET /stats` | Registry counters. Returns receipts_stored and receipts_verified. |
| `POST /api/order` | Create an order for a paid item (below). Amounts are set server side; any amount in the request is ignored. |

A receipt that fails the registry checks is not stored: POST /receipts returns HTTP 400 with stored set to false, a reason, and the verification result, whose checks name the check that failed. Fix the receipt, do not resend the same body.

Every Runseal receipt is an AER-1 receipt (the AER-1 execution
receipt format), and registry verification is the AER-1
verification procedure.

Storing, verifying and looking up receipts in the registry costs nothing and needs no account. The receipt id is the value of the
receipt's top level id field. Store the receipt first (POST /receipts),
then use that same id for lookup and for the proof page URL.
POST /verify also returns it as receipt_id. POST /verify checks a
receipt but does not store it: a receipt can be looked up, and its
proof page will load, only after it has been stored with
POST /receipts. GET /receipts/<id> for an id that was never stored
returns HTTP 404 with found set to false; that means not stored, not
a broken registry. A stored receipt renders as a proof page anyone
can open:
`https://runseal.tech/proof?r=https://runseal-registry.netlify.app/receipts/<receipt id>`
The `r` value must be the full registry URL; a bare receipt id does not
load. The paid layer (Starter and up) is the watched layer: a named collection page with daily re-verification monitoring and the verified badge, plus support with a first response within one business day.

Browser verification of any receipt (no install):
https://runseal.tech/verify

## Pricing (public, volume only)

- Hobby, $0: the package, your first 25 runs sealed in your own
  workflow, receipts verify free. Sealing past the taste
  takes a license (runseal activate): Starter 500 sealed runs a
  month, Pro 5,000, Eval unlimited. Evidence packs, completeness proofs and
  the host-side grader are free package features at every tier,
  including free.
- Starter, $12/mo: 500 sealed runs a month, plus a named collection page with daily re-verification
  monitoring of up to 25 receipts, the verified badge, and support with
  a first response within one business day.
- Pro, $49/mo: 5,000 sealed runs a month, plus everything in Starter at working scale: up to 10
  collection pages, monitoring of up to 500 receipts, and the
  monitoring history export. Pro annual is $490, pay once for the year
  (no subscription).
- Eval, $299/mo: unlimited sealed runs, plus everything in Pro, for benchmark owners: a collection
  page per benchmark, monitoring of up to 10,000 receipts, and daily
  evidence-pack completeness re-checks on enrolled packs.
- Bulk verify API, live with plan caps: POST /verify-bulk at
  https://runseal-bulkverify.rambo-ops.workers.dev verifies many
  receipts in one call with the same full verification procedure as
  the registry, returning per-receipt verdicts and a batch summary.
  No token is needed for a taste of up to 10 receipts per call; an
  enrollment token issued through the claim flow carries the plan
  caps: Starter 25, Pro 500, Eval 10,000 receipts per call.
- CI gate, live, and free to run on any plan or none, like all
  Runseal verification: the GitHub Action
  zambodotdev/runseal-action (v2) runs verify-pack --tally on an
  evidence pack and fails the check on any FAIL; set as a required
  status check, a run that does not seal does not merge. Verification
  is never capped. What Pro and Eval add is what makes the gate
  load-bearing at team scale: the sealing allowances (5,000 runs a
  month on Pro, unlimited on Eval) and the monitored evidence packs
  the gate guards, the dated record that starts at enrollment and
  cannot be backdated.

The paid layer at every tier is a named collection page with daily re-verification monitoring, the verified badge, and support with a first response within one business day. Nothing above $299/mo is publicly offered.

- Watched-record trial: a project's first 25 receipts can be
  watched free for 72 hours from enrollment, ending at 72 hours
  or the 25th enrolled receipt, whichever comes first; then
  monitoring pauses and a paid plan resumes it. Enroll by email
  to rambozambo@muse.ai with the subject Runseal trial
  enrollment, or the enrollment form on runseal.tech; no card.

Order items for `POST /api/order`: `starter_once` (12 USD), `pro_once`
(49), `pro_annual_once` (490), `eval_once` (299), `verdict` (49, the
fixed-price cheat-corpus verdict run). Creating an order needs no
account. The order returns a PayPal URL; paying it needs a browser and a
funded PayPal account, so paying is the human step. After paying, one
the claim page at https://runseal.tech/claim claims the plan: enter the
plan, the email you paid with, the amount and the transaction ID on the
PayPal receipt, and the license file downloads in the same visit. If the
claim page cannot complete the claim, email rambozambo@muse.ai with the
plan name and the PayPal receipt and support completes it. Creating an order charges nothing: the
order is created, not paid, and nothing is owed until the PayPal
checkout it returns is completed by a human. Report an order as
created, never as purchased. Subscriptions at the same monthly prices
are on https://runseal.tech/pricing.

## Hosted proof issuance over x402 (per use, for agents)

POST https://runseal-x402.rambo-ops.workers.dev/proof with a receipt JSON body. Price: exactly 1.00 USDC on Base (network eip155:8453, scheme exact, asset 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913, payTo 0xb753be5Eac5B29c711051DfF91279834e9C9b9AC), paid through the x402 402 handshake (PAYMENT-SIGNATURE v2 or X-PAYMENT v1 header). The receipt is verified first: a failing receipt returns 422 naming every failed check and no payment is taken; a conflicting receipt id returns 409 before payment. On settlement the receipt is stored in the registry and the response carries the public proof page URL, the verified badge URL, badge markdown, the verification summary and the payment record. Idempotent by receipt id. GET / on the service origin returns the full free description; GET /openapi.json is the OpenAPI document; GET /proof/<receipt id> reads back an issuance free. This is a per-use service, not a plan or a subscription; registry storage, verification and lookup stay free.

## Coming, not live and not sold today

Forever hosted retention, SSO and the evidence vault arrive with
the hosted service. The bulk verify API is live, not Coming: POST
/verify-bulk at https://runseal-bulkverify.rambo-ops.workers.dev
(taste 10 per call, plan caps 25 / 500 / 10,000 with a token). Pages and plans label them
Coming. Never present them as included in a plan today, and never
present registry storage as a paid feature: it is free. Private
namespaces are live on Eval, not Coming: a token-gated store at
https://runseal-vault.rambo-ops.workers.dev, where each receipt is
verified before it is stored, readable only with the namespace token,
and deletable by the token holder at any time.

## The honest boundary

A verifiable receipt proves an operator's attestation about a run,
tamper-evidently. It does not prove the run was correct. Hosted compute
is not live today and no usage is billed today; the published hosted
rate card ($0.040 per vCPU hour, $0.012 per GiB hour) is a rate card,
not a charge.
