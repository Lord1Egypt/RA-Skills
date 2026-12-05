---
name: agentic-weighbridge
description: Use when an agent is about to pay an unfamiliar x402 endpoint. Weigh the live endpoint first with unpaid probes (GET by default; POST only with an explicit flag) that read the 402 challenge, the v2 shape, accepts[], the discovery manifest and the OpenAPI document, and print PASS/FAIL/ERROR per check. The local weigher runs on the Python 3 standard library alone, with no payment path, no wallet, no key material, no environment read, and no file written unless you name an output directory with --out. Verifying a signed verdict offline needs the cryptography package, which the package documents. It also covers how to obtain that verdict document from the hosted arena, how to verify it against a PINNED public key, and the fact that the hosted call is settled by your own x402 client rather than by this package.
category: agents
tags: [x402, verification, agents, payments, discovery, trust]
allowed-tools: [WebFetch, Write]
permissions:
  network:
    scheme: https-only
    documented_hosts:
      - https://xhagents.xyz
    other_hosts: "the endpoint the caller names, plus redirect targets it hands back; every destination is judged before a socket is opened and the connection is pinned to the judged address"
    post_probes: "only with --method POST, which sends a real body a non-conforming target may act on"
    payment: none
    request_budget: "8 requests per run, redirect hops included"
  file_write: "the --out directory only, and only when --out is given"
  file_read: none
  environment: none
  secrets: none
  shell: none
---

# agentic-weighbridge

Bring an x402 endpoint, leave with a measurement. Two halves:

1. a free local weigher (no keys, no payment, no writes outside `--out`);
2. how to get a signed verdict document from the hosted arena, which a third party can re-check
   offline and cite later.

## Files

| path | what it is |
|---|---|
| `scripts/weigh_x402_endpoint.py` | the local weigher. Python 3 standard library only, ASCII only, no payment path, no environment read |
| `references/guard-and-limits.md` | every declared capability paired with the code that enforces it, the request budget, the check list with its verdicts and exit codes, and the attack/redirect tables the guard is tested against |
| `references/verdict-verification.md` | how to verify a signed verdict offline: pinned keys, the check, rotation, what the signature does not prove, and the one third-party dependency the snippet needs (the weigher itself imports nothing) |
| `agents/openai.yaml` | display name for the platform card |

## What this skill can do to your machine

| Capability | Where | Guard and limit |
|---|---|---|
| HTTPS GET to the endpoint you name (unpaid probe, no payment header) | `scripts/weigh_x402_endpoint.py` | one guard (`judge`) runs before every socket: https only, refuses private, loopback, link-local, reserved and multicast addresses after DNS resolution; the connection is then pinned to the address that passed |
| HTTPS POST to the endpoint you name, with a small JSON body | same script, only with `--method POST` | same guard. This is a real request a non-conforming target may act on, which is why it is never the default |
| HTTPS GET to the same origin's `/.well-known/x402` and its OpenAPI document | same script | same guard, same budget |
| follow an HTTP redirect | same script, inside the request loop | the client never follows one: each Location is handed back to the same guard, judged as a fresh destination, and spends from the same budget |
| write a JSON result | same script, only with `--out` | that directory only |
| no wallet, no key, no signature, no payment, no environment read, and no file written except into `--out` | the whole package | stated in the frontmatter `allowed-tools` and `permissions` block and checked in `references/guard-and-limits.md` |

## Half one: weigh locally (free)

```bash
python3 scripts/weigh_x402_endpoint.py https://<seller-host>/<paid-route>
python3 scripts/weigh_x402_endpoint.py https://<seller-host>/<paid-route> --method POST --json
python3 scripts/weigh_x402_endpoint.py https://<seller-host>/<paid-route> --out <dir>
```

Default probing is GET, so an ordinary run cannot change anything on the target beyond a read. Add
`--method POST` when the seller only challenges on POST, knowing that the body is delivered.

Each check is reported PASS, FAIL or ERROR (ERROR means "could not measure", never a silent pass).
The check list, the four verdicts and the three exit codes are in `references/guard-and-limits.md`.

## Half two: the signed verdict (hosted)

The local run tells you what the endpoint looks like right now. It cannot give you something a
counterparty can verify later, because you computed it. For that, the hosted arena runs the same
checks from a machine that is not yours:

- `GET https://xhagents.xyz/api/weighbridge/method` publishes the check list, the price and the
  charging rules, free, before anything is submitted.
- the paid call is the live 402 challenge answered by a POST to
  `https://xhagents.xyz/api/weighbridge` with a JSON body carrying `url` and `method`; that
  challenge is settled by a client you authorized, and by nothing else.

Settlement belongs to that client. This package holds no key, signs nothing and spends nothing, and
it runs no shell command of its own: the commands printed in this file are for you to type in your
own terminal.

You receive a verdict document containing per-check status, the raw captures behind every verdict,
the 0-100 trust score of the target, its own `sha256`, and an ed25519 `attestation`.

**Privacy: this call sends your target URL to a third party.** The arena operator sees the URL you
submit, including its path and query string. Do not submit a URL that carries credentials, tokens,
session ids or confidential identifiers; strip them first. If disclosing the address is not
acceptable, stay in half one: the local weigher contacts nothing but the endpoint you name.

## Verify a verdict offline (no call back to us)

The signing key must come from somewhere other than the document being checked: a key read out of
the document proves nothing. Pin the key out of band and treat the key inside the document only as
an identifier that must match the pin. The recipe, the pinned keys and the rotation rule are in
`references/verdict-verification.md`.

What the signature proves is deliberately narrow: the payload was produced by the holder of the
pinned key and was not altered afterwards. It is not a claim that the measurements are correct, and
it says nothing about whether the seller delivers after payment.

## The guard is tested, not asserted

This package ships no test directory. The table-driven guard test runs from the publisher's working
tree, next to the package folder, with the resolver and the HTTP opener replaced so every case runs
offline and nothing is ever contacted. Every table it uses, with the refusal each case must produce,
is reproduced in `references/guard-and-limits.md`, so a reviewer can check the guard from the
documentation alone.

## What this skill does not tell you

- whether the seller delivers after payment, uptime over time, operator identity;
- whether the data sold is truthful, or whether the price is worth it;
- anything about endpoints that require credentials or a session.

## Rules worth keeping

- Read the price from the live 402 challenge, never from a copied table: a copied price is a stale price.
- Probe the verb the paying client will use. A seller that answers 402 on GET often answers 400 on POST.
- A 402 response with an empty body is fine for header readers and invisible to body-only readers; that is
  a finding, not a failure.
- Prefer `https` and check the `payTo` address yourself before paying; this skill does not audit addresses.
