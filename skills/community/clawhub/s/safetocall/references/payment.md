# Paying for a check

## x402 (per call)

The `402` answer lists the payment options in the `PAYMENT-REQUIRED` header (base64 JSON, x402 v2):

```json
{"x402Version": 2, "accepts": [{"scheme": "exact", "network": "eip155:8453", "amount": "20000", "asset": "<USDC address>", "payTo": "0x00c8dB9fa4CD4775CfB7B8A0EEec28e9e714574d"}]}
```

`amount` is in USDC base units (6 decimals). The live answer is authoritative for amount, asset, network and `payTo`.

Any x402 v2 client can pay it. Set a per-call ceiling in the client (for example 0.05 USD) so a call priced above it fails instead of paying.

## Free key (no account, no funds move)

`POST https://safetocall.xyz/v1/keys/free` returns `api_key` (stc_free_...) once: 100 checks a day, 10 calls a minute. Send it as `Authorization: Bearer <key>`. A cached answer uses 1 check, a fresh one 2.5; errors use nothing. Checks left: `GET /v1/credits`.

## Signed free tier (no key)

5 checks per address per UTC day. Sign this exact text with EIP-191 (`personal_sign`):

```
SafeToCall free tier|<EIP-55 checksummed address>|<YYYY-MM-DD in UTC>
```

Sign it with the wallet the agent already uses.

Then send the header `X-SafeToCall-Free: <address>:<YYYY-MM-DD>:<signature>`, for example:

```bash
SAFETOCALL_FREE_HEADER="0xYourChecksummedAddress:2026-12-09:0xSIGNATURE" sh scripts/check.sh 8453 0xCONTRACT
```

The server recovers the signer from the signature, so this works for EOA-style signatures; an ERC-1271 smart-account signature is rejected (`X-SafeToCall-Free-Rejected` says why) and the call answers `402`.
