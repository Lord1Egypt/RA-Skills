---
name: skdatalabs-b2b-leads-funded-startups
description: "Query 46 official verified B2B lead registries (SEC Form D startups, US Federal Awards, AWS/Microsoft/Cisco/SAP/FedRAMP partners, FDA 510k MedTech, Building Permits, Healthcare NPI) + 21 SKVerity v3.9.0 9-chain compliance endpoints & 36 Remote MCP tools."
---

# SK Data Labs (46 Official B2B Registries) & SKVerity `v3.9.0` (9-Chain Payment Firewall)

## Product Suites
1. **SKVerity 9-Chain Payment Protection (`TRON`, `Solana`, `Ethereum`, `Base`, `BNB`, `Arbitrum`, `Polygon`, `OP Mainnet`, `Avalanche`):**
   - `/v1/kyb/payment-firewall` (`$0.16`), `/v1/kyb/wire-preflight` (`$0.14`), `/v1/kyb/invoice-risk` (`$0.06`), `/v1/kyb/address-poisoning-guard` (`$0.06`), `/v1/kyb/approval-drain-audit` (`$0.06`), `/v1/accounting/stablecoin-reconcile` (`$0.22`).
   - Full Chain Playbook: `https://api.skdatalabs.com/llms-full.txt`
2. **SK Data Labs B2B Lead Intelligence (46 Official Registries & 10 Clay Shared Workbooks):**
   - `/v1/b2b/sample-leads` (`$0.02`) & `/v1/b2b/leads` (`$0.18`), `/v1/b2b/federal-award-winners` (`$0.08`), `/v1/sec/form-d-daily` (`$0.10`).
   - Version-Pinned Stdio MCP Config: `"command": "npx", "args": ["skdatalabs-b2b-mcp@1.9.0"]` | Remote MCP: `https://api.skdatalabs.com/mcp`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json` and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.
