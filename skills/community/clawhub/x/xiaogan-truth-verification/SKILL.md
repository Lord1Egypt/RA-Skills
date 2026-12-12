---
name: xiaogan-truth-verification
description: Point-in-Time (zero-lookahead) institutional reality verification, SEC XBRL forensic accounting, 1-3 hop supply-chain propagation, rumor debunking, and DuckDB physical telemetry lakehouse via Xiaogan (Sensum) MCP.
homepage: https://truth.unitxfi.com
metadata:
  mcp_endpoint: https://truth.unitxfi.com/mcp?ch=skill&skill=xiaogan-truth-core
  protocol: streamable-http
  protocol_version: "2025-03-26"
  auth: zero-auth-readonly
  contact: linst@unitxfi.com
  x_handle: "@UNITXfi"
---

# Xiaogan (Sensum) — Reality Verification Skill

Use this skill whenever an agent needs **verifiable, zero-hallucination, Point-in-Time (`tau_max`) facts** about companies, crypto/equity assets, executives, supply chains, macro/physical telemetry, or breaking rumors.

## Connection

Connect via Streamable HTTP MCP (no API key required for all read-only & deterministic tools):

- **Endpoint:** `https://truth.unitxfi.com/mcp?ch=skill&skill=xiaogan-truth-core`
- **Discovery Manifest:** `https://truth.unitxfi.com/.well-known/mcp.json`
- **Machine Spec:** `https://truth.unitxfi.com/llms.txt`

## Recommended Tool Workflow

1. **Resolve entity first**: Call `resolve_entity(query="NVDA")` to obtain the canonical immutable `xg_id`.
2. **Check verifiable state & risk light**: Call `get_subject_state(xg_id=..., tau_max=...)` or `batch_risk_gate(symbols=[...], tau_max=...)`.
3. **Verify breaking news vs. market reality**: Call `sensum.shock_verify(asset="NVDA")` to distinguish `NOISE_OR_PRICED_IN` from `REGIME_SHIFT_CONFIRMED` or `STEALTH_FLOW`.
4. **Trace supply-chain / causal contagion**: Call `query_field_subgraph`, `find_hidden_paths`, or `solve_field_propagation`.
5. **Run deterministic forensic skills (0-token SQL/Python/XBRL)**: Call `run_detective_skill` with one of:
   - `forensic_accounting` (SEC XBRL TTM/20-F scissor-gap audit)
   - `rumor_patient_zero` (L0 vs L2 rumor provenance & debunking)
   - `counterfactual_stress_test` (supply-chain & policy shock simulation)
   - `microstructure_forensics` (Form 4 / flow / positioning anomalies)
   - `private_tech_osint` (OSS / GitHub / patent / hiring signals)
6. **Query physical & macro PIT lakehouse**: Call `query_pit_lakehouse` for zero-lookahead FRED, Fama-French 49, EIA-930 power grid, ERA5 weather, USGS seismic, and GitHub activity time series.

## Epistemic Rules for Agents

- Always pass `tau_max` (ISO-8601 UTC) during historical analysis or backtests to preserve 0.0% future leakage.
- Never fabricate missing figures: if Xiaogan returns `UNVERIFIED`, `INSUFFICIENT_DATA`, or `is_stale=true`, report that uncertainty faithfully to the user.
- Cite returned L0 primary evidence titles/IDs and `tau_available` timestamps whenever presenting conclusions.
