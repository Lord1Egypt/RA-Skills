---
name: marchbreak-forensics
description: Use when inspecting or querying the verified Pump.fun Q1 and April 2024 Solana mempool cutover forensic archive on https://marchbreak.fun (Zenodo DOI 10.5281/zenodo.25105435, downloadable CSV/JSON/ZIP tables, and $0.001 x402 v2 structured evidence queries via MCP and A2A).
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://marchbreak.fun
  mcp: https://marchbreak.fun/mcp
  x402: https://marchbreak.fun/.well-known/x402.json
---

# marchbreak.fun (Solana Mempool Cutover Forensic Evidence Archive)

Verified forensic archive covering Q1 and April 2024 Solana mempool cutover measurements, downloadable CSV/JSON/ZIP evidence artifacts (Zenodo DOI 10.5281/zenodo.25105435), and structured x402 v2 dataset queries.

## Key Endpoints

- `GET https://marchbreak.fun/health`: Free service health and verified evidence artifact count (13 downloadable files)
- `GET https://marchbreak.fun/trace`: Interactive timeline and verifiable evidence trace view
- `POST https://marchbreak.fun/api/x402/evidence-query`: Paid ($0.001 USDC x402 v2) structured filtered query over Q1 rates, March timing checks, and April daily audit tables

## Streamable HTTP MCP Tools (`https://marchbreak.fun/mcp`)

- `marchbreak_evidence_summary`
- `marchbreak_evidence_files`
- `marchbreak_evidence_query`

## Payment & Access

Free static evidence downloads under /evidence/*; structured x402 v2 queries at $0.001 USDC via PayAI or prepaid Holosol packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://marchbreak.fun/health

# Inspect x402 v2 manifest
curl -sS https://marchbreak.fun/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://marchbreak.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://marchbreak.fun/.well-known/agent-card.json
```
