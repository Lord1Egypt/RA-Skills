---
name: dcssquared-b2b
description: Use when querying Dunn Creative Services (https://dcssquared.com) verified GPU kernel benchmarks (242M keys/s Metal), 669 zero-sorry Lean 4 formal proofs, frontier MoE quantization artifacts, B2B scope estimation, or $0.05 x402 v2 technical audit triage via MCP and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://dcssquared.com
  mcp: https://dcssquared.com/mcp
  x402: https://dcssquared.com/.well-known/x402.json
---

# dcssquared.com (Dunn Creative Services B2B Systems, Quant & Lean 4 Audits)

Firewalled B2B systems engineering practice delivering frontier MoE quantization, Metal/OpenCL GPU kernels (242M keys/s), 669 zero-sorry Lean 4 formal proofs across 46 files, signed local runtimes, and deterministic security tooling.

## Key Endpoints

- `GET https://dcssquared.com/api/catalog`: Free B2B portfolio catalog, 669 zero-sorry Lean 4 proof ledger, and fixed-scope SKUs
- `POST https://dcssquared.com/api/intake`: Free instant B2B scope estimator and written-scope intake ticket generator
- `POST https://dcssquared.com/api/x402/audit-triage`: Paid ($0.05 USDC x402 v2) full deterministic audit triage with risk vectors and verification commands

## Streamable HTTP MCP Tools (`https://dcssquared.com/mcp`)

- `dcs_portfolio_catalog`
- `dcs_lean4_proof_index`
- `dcs_gpu_benchmarks`
- `dcs_scope_estimator`
- `dcs_audit_triage`

## Payment & Access

Written-scope B2B engagements, self-serve Stripe/USDC compute packs at https://holosol.xyz/pricing, or $0.05 per call via x402 v2 PayAI USDC.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://dcssquared.com/api/catalog

# Inspect x402 v2 manifest
curl -sS https://dcssquared.com/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://dcssquared.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://dcssquared.com/.well-known/agent-card.json
```
