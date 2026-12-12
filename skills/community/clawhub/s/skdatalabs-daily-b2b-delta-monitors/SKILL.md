---
name: skdatalabs-daily-b2b-delta-monitors
description: "Run scheduled cron or heartbeat delta monitors (since_hours=24 or 48) for newly registered US LLCs and Corporations (15M+ Socrata SOS pool), newly funded US startups (SEC Form D), newly awarded US Federal Contract Winners ($779B/yr USAspending), and new USDOT FMCSA Trucking Authorities."
---

# Continuous / Delta B2B & Compliance Monitors (`since_hours` Playbook · `SKVerity v2.6.1`)

1. **Newly Formed US LLCs & Corporations (`$0.05` x402 / MCP `verify_or_discover_us_state_businesses`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/kyb/us-new-businesses?state=CT&since_hours=48&requireEmail=true&limit=15`
2. **Newly Awarded US Federal Contractors (`$0.06` x402 / MCP `search_us_federal_contract_winners`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/b2b/federal-award-winners?agency=dod&since_hours=72&minAmountUsd=100000&limit=15`
3. **New USDOT FMCSA Trucking Authorities (`$0.05` x402 / MCP `verify_or_search_usdot_trucking_carriers`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/kyb/usdot-carrier?mode=new_authorities&state=TX&since_hours=48&requireEmail=true&limit=15`
4. **Daily Newly Funded US Startups — SEC Form D (`$0.10` x402 / MCP `search_us_newly_funded_startups_form_d`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/sec/form-d-daily?minAmountUsd=1000000&limit=15`
