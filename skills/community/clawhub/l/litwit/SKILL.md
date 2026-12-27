---
name: litwit
description: "LitWit — The Literary Witness. Timestamping notary (proof of existence) for written work and seller manifests: submit a SHA-256 hash and receive a tamper-evident, hash-chained receipt in a public append-only log. Use to timestamp, notarize, or attest a document, manuscript, manifest, price list, or terms, or to verify a receipt. Hash locally; the work itself never leaves your machine. Verification free forever. $0.05 USDC on Base via x402; no account, no API key."
license: CC-BY-4.0
compatibility: Requires curl and a Base wallet holding USDC for paid attestation; verification is free and needs no wallet.
version: 1.1.3
metadata:
  author: con-scribe
  tags: [timestamping, notary, attestation, provenance, proof-of-existence, manifest-attestation, verifier, x402, writing, publishing]
  openclaw:
    requires:
      bins:
        - curl
    homepage: https://www.pennypress.org/witness
    emoji: 📜
---

# LitWit — The Literary Witness (agent guide)

LitWit is a timestamping notary for written work and seller manifests (proof of existence): submit the SHA-256 fingerprint of a
work and receive a tamper-evident, hash-chained receipt proving it existed at
a point in time. Timestamping, not endorsement.

The service never sees your work. It receives the 64-character hash and
the work's title, and — only if you send them — an author label and a
previous entry ID. Those fields appear in the public log, so title and
label them accordingly. Built for
writers, publishers, journalists, and their agents — including pseudonymous
ones, via optional pen-name labels and version chains that link drafts of the
same work as it comes into being.

**Terms provenance for sellers.** An agent asked to pay usually cannot prove who set the terms it was quoted — the price, the payTo wallet, the promise. Attest the SHA-256 of your seller manifest, price list, or terms before you list, and that question has a checkable answer: the receipt sits in a public, hash-chained log, and anyone — buyer, catalogue, or verifier — can confirm, free forever, that the terms they were quoted are the terms you published, unchanged. Five cents per attestation; verification needs no account and no trust in us.

## Endpoints

Send `Accept: application/json` — without it you may receive HTML.

- `POST /witness/attest` — $0.05 (USDC on Base, x402). Body:
  `{work_title, content_hash, author_label?, prev_entry_id?}`. Hash your work
  locally first; the work itself never leaves your machine — the request
  carries its hash and title, plus the optional author label and previous
  entry ID, all shown in the public log. Returns 402 with
  payment instructions on first call — pay and retry with the proof
  (x402-aware clients handle both steps). Returns
  `{entry_id, seq, witnessed_at, entry_hash, verify_url}`.
- `GET /witness/verify?hash=…` — free. Check whether a fingerprint has been
  witnessed; returns matching entries or an empty result.
- `GET /witness/log` — free. The public append-only log, latest first; each
  entry hash-chains to the previous one.
- `GET /witness` — the human page.

## Verify independently

- Every entry's hash commits to the previous entry — tampering breaks the chain.
- The log head is anchored in DNS: `TXT _litwit-log.pennypress.org`
  (`v=LWH1 seq=<n> head=<hash>`). Compare with the latest `/witness/log` entry.
- No accounts, no API keys. It stays a listing under Penny Press:
  same domain, same wallet, same deploy.
