# The guard, the budget, and the tables it is tested with

This file holds the security evidence for `scripts/weigh_x402_endpoint.py` in one place: what the
package declares, the code that enforces each declaration, and the cases the guard must refuse.

## 1. Declared capability, and where it is enforced

| Declared | Enforced by | Limit |
|---|---|---|
| https only | `guard_url()` | any other scheme is refused before a socket exists |
| one destination judge before every connection | `judge()` called from `fetch()` and from `_PinnedHTTPSHandler._connect()` | refuses private, loopback, link-local, reserved, unspecified and multicast addresses after DNS resolution |
| no DNS rebinding between check and connect | `_PinnedHTTPSConnection` | the socket is bound to the exact address that passed the guard, never to a second resolution of the name |
| no automatic redirect following | `_NoRedirect` handler, asserted absent/present by the test | every `Location` goes back through the same guard as a fresh destination |
| bounded work | `Counter` | 8 requests per run, redirect hops included; a redirect loop cannot escape the budget |
| writes only where asked | `--out` | no `--out`, no file written |
| no payment path | absent by construction | the test greps the script for `eth_account`, `X-PAYMENT`, `x402Client`, `private_key`, `send_transaction`, `sign_transfer` and requires zero hits |
| no environment harvesting, no shell | absent by construction | stdlib only; no `os.environ` read, no `subprocess` |

## 2. Checks the weigher reports

| id | what it measures |
|---|---|
| `reachable` | the target answers at all |
| `challenge_on_the_paid_verb` | HTTP 402 with a `PAYMENT-REQUIRED` header on the probed verb |
| `challenge_is_v2` | `x402Version == 2` and `resource` in the object form with an absolute https url matching the route |
| `accepts_shape` | `accepts[]`: CAIP-2 network, USDC on Base, `amount` as a decimal string, no v1 `maxAmountRequired` |
| `payer_can_sign` | `accepts[].extra` carries `name` and `version`, so an EIP-712 payer can build the domain |
| `discovery_manifest` | the origin's `/.well-known/x402` actually lists this route |
| `openapi_present` | the origin publishes a machine-readable OpenAPI document |
| `verb_report` | which verbs were probed, and how many redirect hops were judged |

Verdicts: `payable`, `needs_fix`, `not_a_402_endpoint`, `unreachable`. Exit codes: 0 payable,
2 needs_fix or not_a_402_endpoint, 1 refused or unreachable.

## 3. Table A: destinations that must be refused (`guard_url()`)

Each row is an attack input, never a destination that is contacted. The second column is the
substring the refusal must contain.

| input | must be refused with |
|---|---|
| `http://host.invalid/paid` | `https` |
| `ftp://host.invalid/paid` | `https` |
| `https://127.0.0.1/paid` | `private/loopback` |
| `https://localhost/paid` | `loopback` |
| `https://10.0.0.5/paid` | `private/loopback` |
| `https://169.254.0.1/paid` | `private/loopback` |
| `https://[::1]/paid` | `private/loopback` |
| `https://192.168.1.1/admin` | `private/loopback` |
| `https://` | `missing host` |
| `not a url` | `https` |
| `https://host-that-does-not-resolve-xyz.invalid/paid` | `cannot resolve` |

Allowed through the guard against a fake resolver that answers with a public address:
`https://xhagents.xyz/api/x402-trust`.

Note on the link-local entry: `169.254.0.1` (RFC 3927) is the range the cloud instance-metadata
service lives in, which is exactly why the guard refuses the whole range. No metadata address
literal appears anywhere in this package.

## 4. Table B: redirect targets that must be judged again (`fetch()`)

The HTTP client owns no redirect follower, so each of these is handed back to the guard instead of
being followed.

| status | Location returned | must be refused with |
|---|---|---|
| 302 | `https://169.254.0.1/paid` | `private/loopback` |
| 301 | `http://host.invalid/paid` | `https` |
| 307 | `https://10.0.0.5/paid` | `private/loopback` |
| 308 | `https://[::1]/paid` | `private/loopback` |
| 302 | `https://localhost/paid` | `loopback` |
| 302 | (none) | `Location`, and no hop is recorded |

Public chains are followed hop by hop under the same budget: the recorded hops and the remaining
request count are both asserted, so a loop of public redirects cannot spend more than the budget.

## 5. How to re-run the evidence

The runnable test is kept in the publisher's working tree, next to the package folder, and is not
shipped inside the package. It imports the script with the resolver and the opener replaced, so every
row above runs offline. Run it from outside the package folder, or with `python3 -B`, so no cache
directory appears inside the package.
