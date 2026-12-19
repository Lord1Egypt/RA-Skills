---
name: paxiom-x402-guard
description: Zero-dependency x402 buyer wire firewall, EIP-3009 decimal-bomb blocker, offline AMD SEV-SNP silicon attestation verifier, and detached Ed25519 paxiom.receipt.v0 delivery receipt verifier for autonomous Base USDC agents.
triggers:
  - "x402 guard"
  - "x402 firewall"
  - "x402 quote bomb"
  - "verify x402 receipt"
  - "verify sev-snp enclave"
  - "@paxiom/x402-guard"
  - "eip-3009 guard"
homepage: https://paxiom.org/cloud.html
repository: https://github.com/k-luecke/paxiom-static
license: MIT
metadata:
  {
    "openclaw":
      {
        "install":
          [
            {
              "id": "node",
              "kind": "node",
              "package": "@paxiom/x402-guard",
              "bins": ["paxiom-x402-guard"],
              "label": "Install @paxiom/x402-guard (npm)"
            }
          ]
      }
  }
---

# Paxiom x402 Guard (`@paxiom/x402-guard`)

Pre-signature `HTTP 402` wire firewall and cryptographic receipt/TEE verifier for autonomous `x402` buyers.

## Capabilities

- **Pre-Signature Quote & Decimal-Bomb Firewall:** Inspects `PAYMENT-REQUIRED` challenges before signing any `EIP-3009` `TransferWithAuthorization` payload, blocking `10^18` token-decimal bombs, unexpected `payTo` addresses, non-canonical USDC contracts, and quotes exceeding `maxSpendAtomic`.
- **Offline `AMD SEV-SNP` Silicon Verification:** Verifies live `VCEK`/`VLEK` -> `ASK` -> `ARK` certificate chains (`VMPL0`, `DEBUG=0`) and `REPORT_DATA` `X25519` key bindings against pinned AMD Root Key SHA-256 fingerprints.
- **Offline `Ed25519` Delivery Receipt Verification:** Verifies RFC 8785 JCS canonicalized `paxiom.receipt.v0` delivery proofs over exact response bytes.

## CLI Usage

```bash
npx -y @paxiom/x402-guard verify-enclave https://api.paxiom.org
npx -y @paxiom/x402-guard proxy --port 4020 --model paxiom/monad-1
```
