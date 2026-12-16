---
name: xh-phish-check
description: Use when an unsolicited job, advisory-panel or investment message carries a link and you want evidence before you act on it. Teaches the pattern indicators, the published weighted scoring model and the verdict bands, and ships a read-only local preview that fetches GET only, never submits a form and never reads a key. Every redirect hop is judged before it is contacted and the request budget covers every request. The full hosted check is a paid x402 resource settled by the buyer's own client - this package deliberately contains no payment path, no wallet SDK and no key read.
version: 1.0.2
category: security
tags: [phishing, security, verification, due-diligence, x402]
allowed-tools: [WebFetch, Read]
permissions:
  network:
    scheme: https-only
    documented_hosts:
      - https://xhagents.xyz
    other_hosts: "the link the caller names, plus the redirect hops it hands back; every destination is judged before a socket is opened, and private, loopback, link-local and metadata addresses are refused"
    payment: none
    request_budget: "the local preview makes at most six GET requests per run, redirect hops included"
  file_read: none
  file_write: none
  environment: none
  secrets: none
  shell: none
---

# XH Phish-Check

An unsolicited "opportunity" that arrives with a link - a paid advisory panel, a board seat, a
recruitment mandate, an investment - is a hypothesis until the link's own source says otherwise. This
skill is the method, the scoring weights and a read-only local preview; the hosted verdict document is a
separate paid artifact.

## When to use it

- A LinkedIn DM or e-mail offers a compensated panel, board seat, retainer, equity or a "role" you never
  applied for, and asks you to open a link or "register interest".
- You must decide whether to click, reply, or hand over any detail - and you want a recorded basis.
- A colleague forwards one and asks "is this real?".

## What the checks measure (the whole model is published)

Two layers, in this order. Passive first, because it costs nothing and needs no page: the link's shape
(shortener hop, free self-publishable hosting platform, redirect count, an opaque per-recipient token),
the registrable domain age over RDAP, the TLS certificate the host actually serves, and the sender
domain's mail authentication (MX, SPF, DMARC). Only then one bounded active fetch.

The page layer reads the source, not the rendering, and it is where these kits give themselves away:
a rebrand block left in the operator's own code, a company name still present in the static HTML while a
script substitutes a different brand at runtime, content hidden inside an embed or an escaped payload so
a text scanner sees an empty page, a form that asks for name plus e-mail plus profile URL, an invisible
field no human can fill, a collection endpoint stored base64-encoded so a URL scanner matches no address,
and a next step that is another free-hosted page rather than a document.

Every component carries a published weight and a stated reason, so a buyer can redo the arithmetic.
The full table, the bands and the confidence definition are in `references/verdict-and-scoring.md`; the
indicator catalogue with the refusal policy and request budget is in `references/patterns-and-limits.md`.

## Verdicts (there is deliberately no "safe")

| Verdict | Meaning |
| --- | --- |
| `phishing` | 70 points or more, or 55 or more with a hard kit marker (rebrand block, brand mismatch, encoded endpoint, third-party form post) |
| `suspicious` | 40 to 69 points - do not act; verify through the brand's own channel |
| `no_evidence_found` | under 40 points - the checks that ran found nothing contradicting the claimed identity; not a clean bill of health |
| `unknown` | nothing could be measured (no answer, or no readable body) |

A check that could not run is reported as "could not be measured", never as a negative finding.

## The local preview (read-only, in this package)

`scripts/check_link_locally.py` performs the passive layer plus one GET-only redirect walk and prints a
local impression with the evidence it found. It cannot produce the hosted verdict: it makes no payment,
reads no key, submits no form, and writes nothing at all. Run it first; it is often enough to decide
whether the message deserves any further attention.

Know what running it means: it contacts the page you name, so the operator of a per-recipient link can
see that one address opened it, at that minute - the script prints which host it reached, and it sends
no cookies, no referer and no identifier of yours. Every hop's address is resolved ONCE, judged, and the
socket is opened to that judged address while TLS still verifies the name, so a second DNS answer cannot
move the connection somewhere else. Usage and the exact refusal behaviour are documented in
`references/patterns-and-limits.md`.

## The hosted check (a separate paid artifact)

`POST https://xhagents.xyz/api/phish-check` answers a full document for one link (payload fields, the
redirect chain, per-component points, `data_collected_by_form`, `decoded_hidden_endpoints`,
`sender_assessment`, `do[]` and paste-ready report text). It is an x402 resource priced in USDC on Base,
and the payment is constructed and settled by the buyer's own x402 client - not by this package. This
package ships no payer script, no wallet import and no key-file flag on purpose: a read-only method should
not be able to spend. Discovery is free and machine-readable at
`https://xhagents.xyz/.well-known/x402` and `https://xhagents.xyz/openapi.json`.

## Limits, stated plainly

It is evidence from technical indicators, not a guarantee. It never submits a form and never signs in
anywhere, so it cannot see what a victim would receive after submitting - it reports what the form is
built to collect. Pages behind a bot challenge cannot be read. Nothing is stored beyond a hash of the URL
with the verdict. It does not identify whoever is behind the message, and it never sends a report on
anybody's behalf: it hands you text to send yourself.

## Files

- `scripts/check_link_locally.py` - the read-only local preview.
- `references/patterns-and-limits.md` - indicator catalogue, refusal policy, request budget, usage.
- `references/verdict-and-scoring.md` - the weighted components, bands, confidence and how to redo the math.
- `agents/openai.yaml` - the display name, category and tags a registry reads from the package.
