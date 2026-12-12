---
name: skdatalabs-us-healthcare-npi-oig
description: "Verify US medical clinics, hospitals, dental groups, and doctors across 7,000,000+ official CMS NPPES NPI Registry v2.1 records (all 50 US states and DC) with HHS OIG LEIE exclusion and OFAC compliance screening, state licenses, Authorized Officials, phones, and verified clinic emails."
---

# US Healthcare Clinics & Doctors — 7M+ NPI & OIG Compliance (`SKVerity v2.6.1`)

- **Remote MCP (`0` keys):** `https://sk-global-kyb-b2b-x402.injured187.workers.dev/mcp` -> tool `verify_or_search_us_healthcare_npi`
- **Local Stdio MCP:** `npx -y skdatalabs-b2b-mcp`
- **x402 Base Mainnet USDC (`$0.05`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/kyb/us-healthcare-npi?state=TX&specialty=Clinic/Center&providerType=NPI-2&limit=10`
- **Bulk Clinic Verified Emails & Full 80,000-Entity HHS OIG LEIE Crawl (Apify Actor `#42`):** `https://apify.com/skdatalabs/us-healthcare-clinics-doctors-npi-oig-emails-scraper`
