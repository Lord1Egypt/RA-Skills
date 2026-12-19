# Arvor Intelligence — Skill for AI Agents (English)

English companion to `SKILL.md`, which stays the Portuguese source of the skill (the skill format has one `SKILL.md` per folder). Tool names, field names and status codes are never translated. Pass `lang=en` on the MCP endpoint URL (or send the `x-arvor-locale: en` header) to get the tool descriptions and messages in English.

Territorial data of Brazil for business decisions. The unit is always the territory (census tract, CEP, neighborhood or municipality), never a person.

## Connection

- MCP server: `https://ai.arvor.co/mcp?lang=en` (HTTP, JSON-RPC).
- HTTP API: `https://ai.arvor.co` (routes in `/openapi.json?lang=en`).
- Authentication: `Authorization: Bearer <API key>` header or `x-api-key`.

## First step

1. Call `get_started`. It works without a key and returns the guide in JSON: sign-up, prices, packs and rules.
2. `get_pricing`, `start_signup`, `check_signup`, `list_playbooks` and `suggest_locations` also work without a key.
3. If a tool answers `code: "API_KEY_MISSING"`, the person has not set up the key yet. Call `start_signup` and follow the `arvor-intelligence-conta` skill: they approve in the browser and `check_signup` returns the key. The account starts with 100 credits.

## Which tool to use

| Need | Tool | Cost |
|---|---|---|
| Find a city's IBGE code | `suggest_locations` | free, no key |
| Indicators and Arvor Index of a CEP | `enrich_cep` | 1 credit |
| The same from latitude and longitude | `enrich_coordinates` | 2 credits |
| Free text (address, city, CEP) to territory | `resolve_search` | 1 credit |
| Full report on a place or comparison of 2 to 5 places | `run_territorial_analysis` | 25 (standard) or 50 (deep) |
| Question about a report already run | `followup_analysis_run` | 5 credits |
| Open question to the territorial specialists | `query_territorial_agent` | usage-based, about 44 credits |
| Consistency between what a customer declared and the territory | `evaluate_retail_quiz` | 5 credits, requires consent |
| 2022 Census, age pyramid, GDP, income, rural profile of the municipality | `get_municipal_census`, `get_age_pyramid`, `get_municipal_gdp`, `get_income_distribution`, `get_rural_profile` | free |
| Real estate fund (FII) properties and public companies | `search_fii_properties`, `lookup_public_companies` | free |
| Catalog of layers and playbooks | `list_territorial_layers`, `list_playbooks` | free |
| Previous reports | `list_analysis_runs`, `get_analysis_run` | free |
| Balance and credit purchase | `get_credit_balance`, `create_credit_checkout` | free |

Start with what is free: municipal indicators answer many questions about a city. Use the paid tools when the question is about a CEP, an address or a radius.

Input, permission and cost of each tool: `references/guia-completo.en.md`.

## Spending

- State the cost before a paid call and ask for confirmation for reports and for the territorial agent.
- Check the balance with `get_credit_balance` before a sequence of calls.
- Send `X-Idempotency-Key` (or the `idempotencyKey` argument) on paid calls. Repeating with the same key does not charge again.
- Read `creditsCharged` in the response and report what was spent.
- Error 402: show the balance and what is missing (`currentBalance`, `shortfall`) and offer `create_credit_checkout` with the suggested pack.

## How to present the data

- Territory is not an individual. Never attribute the indicator of the tract, the CEP or the municipality to a person.
- Repeat the `method` of each number: `measured` is measured, `estimated` is estimated. Income and education level by CEP are estimates.
- `null` is missing data or data withheld for confidentiality. Never treat it as zero.
- Cite the source, the reference date and the caveats (`caveats`) that come in the response.
- A municipal indicator applies to the municipality. Do not present it as data of a neighborhood or a radius.
- The Arvor Index is territorial context. It does not replace a credit bureau and does not decide credit on its own.
- Religion, color or race and ethnicity groups describe the territory. Do not derive an individual profile, risk or segmentation from them.
- For FII properties, count fund declarations. Do not extrapolate vacancy to the market.
