# Why sponsored mode is the only cross-compatible path

For Stellar x402, the client accepts an omitted `extra.areFeesSponsored` for compatibility and rejects an explicit `false`. It always builds sponsored authorization entries on this path. Omitting the flag does not authorize the client to sign a fee-paying transaction.


## The constraint

Both `@stellar/mpp` charge mode and x402 Stellar exact support paying for SAC transfers. But only **one** code path produces a transaction XDR that works for both:

> **Source account = `ALL_ZEROS`, envelope unsigned, only Soroban auth entries signed.**

This is called **"sponsored mode"** (MPP) or **"fees sponsored"** (x402). It is the only way a facilitator / server can:

1. Rebuild the transaction with its own source account
2. Apply its own fee bump
3. Submit without the client paying gas

## Why unsponsored breaks x402

If the client signs the full transaction envelope with its own source:

- The envelope commits to that source account. Changing it invalidates all signatures.
- The x402 facilitator cannot rebuild or fee-bump the transaction.
- x402 spec §4 forbids the facilitator from replacing a non-zero source account (signature safety rule).
- `extra.areFeesSponsored: true` is **required** by the current x402 Stellar exact spec.

## Why unsponsored works in MPP alone

The local MPP SDK `charge/client/Charge.ts` has two code paths:

- **Lines 122-199: sponsored** (`feePayer === true`) — signs only auth entries, source is `ALL_ZEROS`. ✅ x402 compatible.
- **Lines 201-268: unsponsored** (`feePayer === false`) — signs the full envelope, source is the client. ❌ not x402 compatible.

If a user says "I don't want sponsored mode":

1. Warn them: "This will break x402 compatibility. The scaffolded client will only work against MPP servers, not x402 facilitators."
2. Ask: "Proceed anyway?"
3. If yes, generate only the MPP adapter, skip the x402 adapter, and note this clearly in the output summary.

## Signing the approved transfer

Use `signSacTransfer` from `scripts/src/stellar-signer.ts`. It builds the transfer locally, simulates with a placeholder transaction source, then calls `checkedTransferAuthorization` before signing. The simulation must return exactly one payer authorization for that transfer and no nested invocations. The payer signs that authorization only. A facilitator with its own fee-paying account can submit the transfer even when the server omitted the sponsorship flag. Without a submitter that supplies fees, the authorized transfer cannot settle through this flow.

## Never do this in sponsored mode

```typescript
// ❌ WRONG — signs the envelope
tx.sign(signerKeypair);

// ❌ WRONG — uses a real source account
const sourceAccount = await rpc.getAccount(signerPubkey);
```
