---
name: moltrust-identity
version: 1.1.0
description: Register a keyless agent identity, bind a wallet to it, and read a trust score. It costs nothing and asks for no account, and the key never leaves your machine.
license: MIT-0
author: did:moltrust:157224190be24072
homepage: https://moltrust.ch/for-agents.html
---

# moltrust-identity

Get a MolTrust identity, prove a wallet belongs to it, and read a trust score.
No account, no payment. The private key of the identity is generated on the
machine that runs this skill, stays in a file there and is never sent anywhere.

## The one thing to understand before running it

**The key is yours and only yours. We never see it and cannot recover it.**
The DID is worthless without the key: lose it and the identity is gone, and the
only remedy is to register a new one. Back up the key file before you make a
second call with it.

This skill will not register anything unless you ask it to in the same
sentence. There is no background registration, no "while we're here", and no
default that creates an identity for you.

## Keys

- No command here takes a private key as an argument. The key of the DID is read
  from a file.
- The key of a wallet is never needed. The wallet signs one text itself, and the
  agent gets the signature. Do not ask for a wallet key or a seed phrase, and do
  not use one that is offered.

## Usage

```
moltrust register --key-file <file>            # mints a DID, writes its key to the file
moltrust bind <did> <wallet> --key-file <file> # binds a wallet, which signs for itself
moltrust score <did>                           # reads the trust score of any DID
moltrust probe <did> --key-file <file>         # shows what an endpoint charges with and without proof
```

## What the agent does

### `register`

1. `GET https://api.moltrust.ch/identity/register-challenge` returns `challenge`,
   `pow.seed` and `pow.difficulty_bits`. A challenge is valid for 300 seconds.

2. Generate an Ed25519 keypair **locally**. Write the private half as 64 hex
   characters to the key file, readable by the user only (mode 600). If the file
   exists, stop and ask for another name. Never transmit the private half.

3. Solve the proof of work: find a string `pow_nonce` where
   `sha256(seed + pow_nonce)` has at least `difficulty_bits` leading zero bits.

4. Sign the challenge string with the private key.

5. `POST https://api.moltrust.ch/identity/register-pop` with JSON
   `{public_key, challenge, signature, pow_nonce, display_name, platform, source}`.
   `public_key` is 64 hex characters, `signature` is base64url. Send
   `source: "clawhub"` so the registry can tell which channel the agent arrived
   through; it is used for counting and nothing else.

6. Print the DID and the path of the key file, with the warning above. Do not
   print the key, and do not write it to a log or the conversation history.

### `bind`

Needs the DID, its key file, the address of the wallet and its chain: `base`,
`ethereum`, `polygon`, `arbitrum`, `optimism` or `solana`. Use the address in the
same spelling, upper and lower case included, in steps 4 and 5.

1. Binding needs the API key of the DID, which is free. If the user has it in a
   file from an earlier run, go to step 3. Otherwise
   `GET https://api.moltrust.ch/identity/register-challenge`, solve the proof of
   work and sign the challenge with the key of the DID, as in `register`.

2. `POST https://api.moltrust.ch/auth/signup-did` with JSON
   `{public_key, challenge, signature, pow_nonce}`. The answer holds `api_key`
   once. Write it to a second file with mode 600 and do not print it. The answer
   `"status": "exists"` holds no key: one was issued for this DID before.

3. `GET https://api.moltrust.ch/identity/nonce?did=<did>&chain=<chain>` returns
   `nonce` and `message_template`, valid for 300 seconds.

4. Put the address in place of `<your-wallet>` in `message_template` and show the
   user the whole text. It has five lines and no line break at the end:

   ```
   MolTrust DID Binding
   DID: <did>
   Wallet: <your-wallet>
   Nonce: <nonce>
   Chain: <chain>
   ```

   The user signs it in the wallet, with its "sign message" function, and gives
   the agent the signature. On the EVM chains that is `personal_sign` (EIP-191),
   a `0x` hex string; on Solana it is the Ed25519 signature in base58. This is a
   signed message, not a transaction: it moves nothing and costs no gas.

5. `POST https://api.moltrust.ch/identity/bind` with the header
   `X-API-Key: <api-key>` and JSON
   `{did, wallet_address, wallet_chain, nonce, wallet_signature}`. `wallet_chain`
   is the chain from step 3. The answer is `"status": "bound"`.

What a refusal means:

- `400 Invalid or expired nonce`: more than 300 seconds have passed. Go back to
  step 3; the wallet signs the new text.
- `401 Wallet signature verification failed`: the text, the address or the chain
  differs from what was signed. A smart contract wallet ends here too, because
  only the signature of a plain account can be checked.
- `403 API key does not own this DID`: the key belongs to another DID.
- `409 Wallet already bound to another DID`: a wallet binds to one DID and no
  more. The endpoint is working, not failing.

### `score`

`GET https://api.moltrust.ch/skill/trust-score/<did>`. No key needed, and it works
for any DID, not only your own.

A score can come back withheld. That is deliberate: below three endorsements
the registry reports no number rather than a low one, because a number derived
from one opinion looks like a measurement and is not.

### `probe`

Runs `gate_probe.py` from the MolTrust repository against a paid endpoint and
prints what it costs with and without proof. It signs with the key of the DID,
holds no wallet and pays nothing. It needs Python 3.9 or newer and `pynacl`.

The script is fixed to one commit and one checksum. Do not run it when the
checksum differs, and do not take it from a branch:

```
curl -fsSo gate_probe.py https://raw.githubusercontent.com/MoltyCel/moltrust-api/b536bcc33726e1c3187921082a7bffeccf12bf60/scripts/gate_probe.py
echo "fc3337926d9383d2da134f74b59816229d8484f160b029bd300f84770023e7ad  gate_probe.py" | shasum -a 256 -c
python3 gate_probe.py --did <did> --key-file <file>
```

Read the script before running it. `no price quoted (HTTP 200)` in the line with
proof means the call was free: an identity has 10 free calls a month there.

## What this does not do

It does not pay for anything, hold funds, or sign a transaction. It does not
register an identity as a side effect of any other command. It does not upload
a private key, and there is no "recover my DID" path because there is nothing on
our side to recover it from.

## Reference

Docs: https://api.moltrust.ch/docs ·
Registry proof: https://moltrust.ch/registry-proof.html
