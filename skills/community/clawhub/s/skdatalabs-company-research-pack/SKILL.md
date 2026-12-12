---
name: skdatalabs-company-research-pack
description: "Replace 5 sequential company lookup calls (saving 56%) with one parallel 1.5-second executive dossier combining GLEIF Global LEI and Level-2 Parent Ownership Tree, EU VIES VAT, France INSEE, US Multi-State SOS filings, SEC Form D Funding Rounds, USAspending Federal Contracts, and OFAC SDN."
---

# All-in-One 5-Source Parallel Company Research Dossier (`SKVerity v2.6.1`)

- **Remote MCP (`0` keys):** `https://sk-global-kyb-b2b-x402.injured187.workers.dev/mcp` -> tool `get_company_research_pack` (`query`, optional `country`, `vat`, `lei`, `siret`)
- **Local Stdio MCP:** `npx -y skdatalabs-b2b-mcp`
- **x402 Base Mainnet USDC (`$0.18` — saves 56% vs `$0.41` unbundled):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/research/company-pack?query=Danone&country=FR`
- **Sections Returned in 1 Call:** `executiveSummary`, `corporateKybDossier`, `sanctionsAndOwnershipTree`, `usStateRegistrations`, `secFormDFundingFilings`, `usFederalContractAwards`, and `_provenance.citation`.
