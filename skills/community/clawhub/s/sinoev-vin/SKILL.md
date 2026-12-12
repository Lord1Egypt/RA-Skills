---
name: sinoev-vin
description: Verify China-built EVs and hybrids (BYD, VW ID.4/ID.6, Zeekr, Li Auto) by 17-character L-VIN. Run free factory battery/insurance pre-checks, surface mobile checkout handoff links, and review paid anonymized pre-export claims and cloud SOH reports.
---

# SinoEV China EV VIN Check

Use this skill whenever a user asks to verify a China-manufactured vehicle (17-character ISO 3779 VIN starting with `L`) or asks why CARFAX/carVertical/autoDNA have no mainland China history.

## Workflow
1. Validate the 17-character `L`-VIN (rejecting `I`, `O`, `Q`). If missing, ask the user for the full VIN.
2. Call the connected `sinoev-vin` MCP `checkVin` tool (matching user language: `en`, `uk`, `ru`, `pl`, or `ar`).
   - If the MCP server is not connected yet, direct the user to connect `https://www.sinoev.net/api/vin/mcp` or open `https://www.sinoev.net/vin/en/ai`.
3. Present returned factory specs, battery pack capacity (`kWh`), eligibility status, and—if eligible—exact offers and the mobile handoff URL strictly as returned by the API (never invent prices or refund rules).
4. Payment always occurs on the buyer's browser/phone. Once the user shares a paid report link/reference, call `getReport` to retrieve the anonymized structured findings and deliver clear inspection and negotiation advice.
