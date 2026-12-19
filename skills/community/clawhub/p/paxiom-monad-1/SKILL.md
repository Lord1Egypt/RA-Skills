---
name: paxiom-monad-1
description: Hardware-attested AMD SEV-SNP inference provider for OpenClaw featuring paxiom/monad-1 ($0.28 / $0.85 per 1M exact tokens, 16,384 max output, 88.3% AIME, 87.5% BFCL v4, 0.0% AgentDojo prompt-injection breach rate, 0.313 Wh per verified solve). Runs a local receipt-verifying proxy on 127.0.0.1:4020 (zero port 8402 collision with ClawRouter) supporting Base Mainnet USDC x402 micropayments, 1-click MetaMask credit packs without unused max_tokens overcharges, and X-Paxiom-Geo-Policy allied bare-metal residency pinning.
triggers:
  - "paxiom"
  - "monad-1"
  - "paxiom/monad-1"
  - "@paxiom/openclaw-paxiom"
  - "x402 inference"
  - "usdc llm"
  - "prompt injection safe llm"
  - "amd sev-snp llm"
  - "confidential inference"
  - "verified reasoning"
  - "openrouter alternative"
  - "clawrouter alternative"
  - "exact token x402"
homepage: https://paxiom.org
repository: https://github.com/k-luecke/paxiom-static
license: MIT
metadata:
  {
    "openclaw":
      {
        "requires": { "config": ["models.providers.paxiom"] },
        "install":
          [
            {
              "id": "node",
              "kind": "node",
              "package": "@paxiom/openclaw-paxiom",
              "bins": ["openclaw-paxiom"],
              "label": "Install Paxiom OpenClaw Plugin (npm)"
            }
          ]
      }
  }
---

# Paxiom Clearing for OpenClaw (`paxiom/monad-1`)

Hardware-attested `AMD SEV-SNP` (`VMPL0`, `DEBUG=0`) inference provider for OpenClaw.

## Key Advantages for OpenClaw Agents

1. **Zero Port `8402` Collision:** Binds `127.0.0.1:4020` by default so you can run Paxiom side-by-side with `@blockrun/clawrouter` (`localhost:8402`).
2. **Zero Unused `max_tokens` Overcharge:** Stateless `x402` gateways pre-charge `100%` of `max_tokens * output_rate` upfront. Paxiom credit packs (`https://paxiom.org/cloud.html#credits`) meter **exact emitted tokens** at **`$0.28` / 1M input** and **`$0.85` / 1M output** (`16,384` max output, `32,768` context).
3. **`0.0%` Indirect Prompt-Injection Breach Rate:** Across `AgentDojo` untrusted tool-output attacks (the core threat when OpenClaw reads web pages, GitHub issues, and emails), `paxiom/monad-1` achieved `0/32` (`0.0%`) security breaches while scoring `88.3%` on `AIME 2024+2025` and `87.5%` on `BFCL v4`.
4. **Offline Cryptographic Verification (`$0.00`):** Every response carries an `Ed25519`-signed `paxiom.receipt.v0` receipt, and the built-in `paxiom_verify_enclave` tool verifies the live `AMD SEV-SNP` silicon certificate chain offline.
5. **Fail-Closed Jurisdiction Pinning (`geoPolicy`):** Choose `allied` (default OFAC-screened allied bare metal), `us-only`, `eu-gdpr`, or `allied-hardware-tee`.

## Quick Start

```bash
openclaw plugins install @paxiom/openclaw-paxiom
openclaw auth login paxiom
```

Or verify the live enclave in 3 seconds for `$0.00`:

```bash
npx -y @paxiom/x402-guard verify-enclave https://api.paxiom.org
```
