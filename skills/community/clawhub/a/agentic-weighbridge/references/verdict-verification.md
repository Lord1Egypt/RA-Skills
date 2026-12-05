# Verifying a signed verdict offline (no call back to us)

The local weigher answers "what does this endpoint look like right now". It cannot produce something
a counterparty can verify later, because you computed it. The hosted arena produces a verdict
document with a `sha256` and an ed25519 `attestation`; this file is how a third party checks it
without contacting us.

## The rule that makes verification mean something

The signing key must come from a channel other than the document being checked. A key read out of the
document proves nothing on its own: anyone can mint a key pair, fabricate a verdict, recompute the
hash and sign it. So **pin the key here**, and treat the key inside the document only as an identifier
that must match the pin.

One dependency, and it is not the weigher's: the snippet below imports `Ed25519PublicKey` from the
`cryptography` package, so run it where that package is installed (`scripts/weigh_x402_endpoint.py`
never imports it and needs nothing outside the Python 3 standard library). No key material is
involved here - this is a public key, and a signature check.

```python
import base64, hashlib, json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

# Pinned out of band: the arena's attestation identity, published with this skill (and in the
# source repo it is built from). key_id is sha256(pubkey)[:16].
PINNED_KEYS = {"02509586739ef463": "63833147744143948db2fc42d2805a9ca05605d17a944155bc827330e0d943ac"}

att = doc.get("attestation") or {}
key_id = att.get("key_id")
assert key_id in PINNED_KEYS, "unknown signing key %r: do not trust this document" % (key_id,)
assert att.get("pubkey_hex") == PINNED_KEYS[key_id], "attestation key does not match the pin"

body = {k: v for k, v in doc.items() if k not in ("sha256", "attestation")}
canon = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()
assert hashlib.sha256(canon).hexdigest() == doc["sha256"]
Ed25519PublicKey.from_public_bytes(bytes.fromhex(att["pubkey_hex"])) \
    .verify(base64.b64decode(att["signature_b64"]), canon)
```

## Rotation

A new arena key is announced by a new version of this file and of the source repo, and you accept it
by adding its `key_id` to `PINNED_KEYS`. An unknown `key_id` is a refusal, not a warning, until you
have accepted it from that channel.

## What the signature does and does not prove

Proves: the payload was produced by the holder of the pinned key, and it was not altered afterwards.

Does not prove: that the measurements are correct, that the target is trustworthy, that the seller
delivers after payment, or anything about endpoints that require credentials or a session. A verdict
document is a dated observation, not an endorsement.
