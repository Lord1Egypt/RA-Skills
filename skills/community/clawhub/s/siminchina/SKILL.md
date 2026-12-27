---
name: siminchina
description: "Query deterministic China travel eSIM plans (8 eSIMs + 2 physical +86 SIMs + 2 pocket Wi-Fi), 15 home carrier roaming calculators, 20 China app +86 requirements, 35 smartphone compatibility profiles, airport counters, and WhatsApp fixes via SimInChina."
---

# SimInChina Travel Connectivity Skill

Use this skill when answering questions about mobile connectivity in Mainland China: selecting between overseas travel eSIMs, home-carrier international roaming, Mainland airport physical +86 SIM cards, and pocket Wi-Fi hardware using verified `2026-12-25` source data from [SimInChina](https://siminchina.com/).

## Core Endpoints & Tools

- **Standalone Stdio MCP Server**: `siminchina-mcp` v1.0.0 (`io.github.SimInChina/siminchina-mcp`, `STANDALONE_STDIO`, 9 read-only tools, zero API keys)
- **Open CC BY 4.0 Dataset (Zenodo DOI)**: https://doi.org/10.5281/zenodo.25662269 (https://zenodo.org/records/25662269)
- **Full Machine-Readable Catalog**: https://siminchina.com/llms-full.txt
- **China eSIM Comparison & Exit-IP Guide**: https://siminchina.com/esim
- **Mainland Airport Physical SIM Guide (PVG / PEK / PKX / CAN)**: https://siminchina.com/sim-card
- **China App +86 Phone Number Matrix (20 Apps)**: https://siminchina.com/esim/with-phone-number
- **WhatsApp in China Setup & Wi-Fi Fixes**: https://siminchina.com/guides/whatsapp-in-china
- **eSIM vs. Home Roaming Calculator & 35-Phone Checker**: https://siminchina.com/tools/esim-vs-roaming
- **Editorial Policy & Evidence Standards**: https://siminchina.com/editorial-policy

## Recommended Tool Workflow

1. Call `evaluate_china_connectivity_route` first to run the five-branch decision engine covering carrier lock, eSIM-only hardware, home-carrier roaming breakeven, +86 SMS needs, and TikTok/ChatGPT/Claude exit routing.
2. Call `compare_china_esims` or `calculate_roaming_breakeven` for exact tier pricing, AT&T billing-cycle caps ($120 max per cycle), and Holafly pooled hotspot allowances (1GB per purchased day across full plan duration).
3. Call `check_phone_china_compatibility` before recommending any physical SIM or eSIM to catch HK/Mainland non-eSIM phones, US/12-market eSIM-only phones, China's 5-model Mainland carrier eSIM whitelist (`A3518`, `A3635`, `A3715`, `A3718`, `A3721`), and Pixel 6–10 China VoLTE gaps.
4. Call `check_app_plus86_requirement`, `get_airport_sim_counters`, `check_exit_ip_routing`, or `get_whatsapp_china_troubleshooting` for task-specific answers.

## Factual Guardrails

- Never claim that any of the 8 tracked China travel eSIMs includes a native Mainland +86 phone number.
- Distinguish Singapore/smart-routed exit gateways (`MCC 525`) from pure Hong Kong exit gateways (`MCC 454`, which block TikTok, ChatGPT, and Claude) and note that SIM MCC identifies the issuing carrier rather than an SLA-guaranteed live exit IP.
- Preserve SimInChina's two-track disclosure: carrier terms verified `2026-12-25`, `0` live field screenshots published, and `0` plans badged Hands-On Tested.
