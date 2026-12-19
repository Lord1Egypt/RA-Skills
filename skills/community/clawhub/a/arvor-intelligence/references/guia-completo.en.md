# Arvor Intelligence

> Territorial intelligence for Brazil, for businesses: send a CEP (Brazilian postal code), address, coordinate or municipality and get indicators of income, education level, demographics, safety, business fabric, real estate fund properties, agribusiness and climate, with the Arvor Index from 0 to 1000 and the source, date and method of every number. HTTP API and remote MCP server, pay-per-use in credits that never expire.

- Coverage: all 5,570 municipalities of Brazil, the census tracts of the 2022 Census and the eight-digit CEPs.
- Unit of analysis: the territory (census tract, CEP, neighborhood or municipality), never a person.
- It is not a credit bureau and does not replace Serasa or SPC.
- It does not build a political, religious or risk profile of a person.
- It does not identify residents, rural producers or owners of sole proprietorships.

## 1. Addresses

- MCP server: `https://ai.arvor.co/mcp?lang=en` (POST, JSON-RPC 2.0, Streamable HTTP, protocol 2025-06-18)
- HTTP API: `https://ai.arvor.co`
- OpenAPI: https://ai.arvor.co/openapi.json?lang=en
- This guide in JSON: https://ai.arvor.co/v1/agents/guide?lang=en
- Short index: https://ai.arvor.co/llms.txt?lang=en
- Developers: https://intelligence.arvor.co/en/developers

MCP client configuration:

```json
{
  "mcpServers": {
    "arvor-intelligence": {
      "type": "http",
      "url": "https://ai.arvor.co/mcp?lang=en",
      "headers": {
        "Authorization": "Bearer <API key>"
      }
    }
  }
}
```

Keep the key in an environment variable of the client and have the header read from it. The key must not appear in the conversation.
Without the header, the server still answers `initialize`, `tools/list` and the free tools.

## 2. Recommended flow for an agent

1. Call `get_started` (no key) to read this guide in JSON.
2. If the person has no account or key yet, explain what the service delivers, show the price with `get_pricing` and call `start_signup`: they approve in the browser and `check_signup` returns the key.
3. With the key configured, check the balance with `get_credit_balance`.
4. Before each paid call, state the cost. Send `X-Idempotency-Key` so you can repeat without being charged again.
5. Read `creditsCharged` in the response and report what was spent.
6. On a 402, show the balance and what is missing and offer `create_credit_checkout` with the suggested pack.
7. When presenting data, follow section 9.

## 3. No account or no key

Free tools: `get_started`, `get_pricing`, `start_signup`, `check_signup`, `list_playbooks`, `suggest_locations`.

A tool that requires a key, called without one, answers HTTP 200 with `isError: true` and this body:

```json
{
  "error": "This tool needs an API key. ...",
  "code": "API_KEY_MISSING",
  "tool": "enrich_cep",
  "cost": "1 credit (3 in total when Google geocoding is needed).",
  "requiredScope": "geo:read",
  "signupUrl": "https://intelligence.arvor.co/en/cadastro?utm_source=agente",
  "apiKeysUrl": "https://intelligence.arvor.co/en/console/api-keys",
  "welcomeCredits": 100,
  "agentSignup": {
    "tool": "start_signup",
    "steps": [
      "..."
    ]
  },
  "freeTools": [
    "get_started",
    "get_pricing",
    "start_signup",
    "check_signup",
    "list_playbooks",
    "suggest_locations"
  ]
}
```

## 4. Sign-up and authentication

### 4.1 Sign-up started by the agent

The agent opens a request, the person approves in the browser and the agent receives the key. No password goes through the agent.

1. Call start_signup (or POST /v1/agents/connect). No key is needed.
2. Show the person the link and the eight-letter code that came in the response.
3. They open the link, sign in or create the account (the account starts with 100 welcome credits), check the code and approve. Accepting the terms and approving are always up to the person.
4. When approving, they choose the key's credit limit (500 if they don't change it) and whether the agent may create payment links.
5. Call check_signup (or POST /v1/agents/connect/token) every 5 seconds until the response is no longer pending. The code is valid for 15 minutes.
6. The key comes only once. Keep it in the MCP client configuration or in an environment variable and do not repeat it in the conversation.
7. The key is valid for 90 days and never manages other keys. The person can revoke it in the console at any time.

- MCP tools: `start_signup` and `check_signup`. HTTP routes: `POST /v1/agents/connect` and `POST /v1/agents/connect/token`. All answer without a key.
- Approval screen: https://intelligence.arvor.co/en/console/conectar. Whoever approves must be signed in and allowed to manage keys.
- Key permissions: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`. `billing:write` is added only if the person ticks that the agent may create payment links.
- Poll answers: `pending` (wait and repeat), `approved` (carries `apiKey` only once), `denied`, `expired` and `consumed` (the key was already delivered).
- The name the agent gives in `clientName` is shown to the person as unverified text.

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect \
  -H "content-type: application/json" \
  -d '{"clientName":"My agent"}'
```

```json
{
  "deviceCode": "arvdc_<64 hexadecimal characters>",
  "userCode": "BCDF-GHJK",
  "verificationUri": "https://intelligence.arvor.co/en/console/conectar",
  "verificationUriComplete": "https://intelligence.arvor.co/en/console/conectar/BCDF-GHJK",
  "expiresIn": 900,
  "interval": 5
}
```

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect/token \
  -H "content-type: application/json" \
  -d '{"deviceCode":"arvdc_..."}'
```

### 4.2 Sign-up through the console

1. Ask the person to open https://intelligence.arvor.co/en/cadastro?utm_source=agente and sign in with email and password or with a social account (Google, LinkedIn, X or Meta).
2. They fill in the account details and accept the terms. Acceptance always comes from the person, never from the agent.
3. The account starts with 100 welcome credits.
4. At https://intelligence.arvor.co/en/console/api-keys they create an API key with the recommended permissions and, if they want, a credit limit for the key.
5. They set the key in the MCP client or in the agent's environment. Never ask them to paste the key into the conversation.

- Header: `Authorization: Bearer <API key>` or `x-api-key: <API key>`.
- Key format: arv_live_... (production) or arv_test_... (test).
- A key may have an expiration, an IP list, a per-minute limit and its own credit limit.
- Sign-up asks for acceptance of the terms and tax details for the service invoice (NFS-e). That is why the person does it, in the browser.

Permissions of a key:

- `geo:read`: Geodata & enrichment. CEP, coordinate and census tract lookups, and geographic search.
- `score:read`: Territorial indexes. Reading contextual indexes, socioeconomic indicators and comparisons.
- `runs:write`: Analysis runs. Creating and following deep territorial analyses and follow-up questions.
- `mcp:invoke`: MCP tools & agent. Invoking remote MCP tools and Territorial Agent queries.
- `quiz:write`: Retailer quiz with consent. Evaluating and recording quiz answers, isolated per organization.
- `billing:read`: Financial read access. Reading the credit balance, credit statement and invoice status.
- `billing:write`: Financial & tax operations. Creating payment sessions and the billing portal, updating the tax profile and reissuing NFS-e invoices.
- `keys:manage`: API key management. Creating, rotating, revoking and auditing the organization's keys.

Recommended for an agent: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`, `billing:write`. Leave out `keys:manage`: an agent does not need to create other keys.

## 5. Credits, usage and spending

- The account starts with 100 credits. Purchased credits never expire.
- Balance: `get_credit_balance` on the MCP or `GET /v1/credits/balance` on the API (permission `billing:read`).
- Statement, subscription and invoices: `GET /v1/billing/summary` (permission `billing:read`).
- Every paid response carries the `creditsCharged` field and the `X-Arvor-Credits-Charged`, `X-Arvor-Credits-Remaining` and `X-Arvor-Request-Id` headers.
- Send X-Idempotency-Key on every paid call. Repeating the call with the same key does not charge again. The repeat comes back with `X-Arvor-Idempotent-Replay: true`.
- An analysis that fails refunds its credits on its own. So does a CEP with no territory in the consistency check.
- The MCP has no surcharge: each tool costs the same as the HTTP route behind it.
- To cap an agent's spending, the person sets a credit limit on the key itself.

Free of charge:

- Catalog of layers, playbooks and prices.
- Autocomplete of municipalities and states.
- Municipal indicators: 2022 Census, age pyramid, GDP, income distribution and rural profile.
- Lookups of real estate fund (FII) properties and of public companies at the CVM (Brazil's securities regulator).
- Credit balance and reading analyses already run.

Price list per operation:

| Operation | Route | Credits | Note |
|---|---|---|---|
| CEP enrichment | `GET /v1/enrich/cep/:cep` | 1 | CEP in the local index. With Google geocoding, 3 credits in total. |
| Geographic resolution | `POST /v1/search/resolve` | 1 | Local search. With Google geocoding, 3 credits in total. |
| Spatial enrichment (lat/lon) | `POST /v1/enrich/geo` | 2 | Query by latitude and longitude: the territory of origin and its surroundings. |
| More nearby places | `POST /v1/runs/:id/places` | 10 | One extra search for places in an analysis already run, for a group or place type that went past the list limit. |
| Photorealistic street recon | `POST /v1/runs (+streetPhoto)` | 3 | Complementary visual capture of the facade and surroundings to give context to a point. |
| Quiz evaluation with consent | `POST /v1/quiz/evaluate` | 5 | Territorial enrichment combined with the retailer's isolated contextual engine. |
| Run analytical follow-up | `POST /v1/runs/:id/chat` | 5 | Interactive question about an already consolidated territorial report, with citations. |
| Simple query through the API | `POST /v1/agent/query` | 10 | A question to the Arvor AI analyst, with answers grounded in multiple territorial queries. |
| Multi-location comparative synthesis | `POST /v1/runs (compare)` | 10 | Additional layer of statistical comparison and ranking across multiple points. |
| Standard territorial analysis | `POST /v1/runs (standard)` | 25 | Full territorial collection, nearby establishments and a structured executive report. |
| Deep territorial analysis | `POST /v1/runs (deep)` | 50 | Extended diagnosis with a wider grid, market context and advanced synthesis. |

Usage-based prices:

- Question to the territorial agent (`query_territorial_agent`): about 44 credits. The turn reserves up to 100, charges what it used and refunds the rest. Requires a balance of at least 30.
- Generated image: 30 credits. Photo of a place: 3. Google geocoding of an address outside the local index: 3 in total.

## 6. Buy credits

- `avulso-500`: 500 credits for R$ 99.00 (one-time purchase), R$ 0.198 per credit.
- `avulso-2500`: 2,500 credits for R$ 399.00 (one-time purchase), R$ 0.1596 per credit.
- `avulso-10k`: 10,000 credits for R$ 1,490.00 (one-time purchase), R$ 0.149 per credit.
- `starter-1k`: 1,000 credits for R$ 149.00 (monthly subscription), R$ 0.149 per credit.
- `growth-10k`: 10,000 credits for R$ 1,390.00 (monthly subscription), R$ 0.139 per credit.
- `scale-50k`: 50,000 credits for R$ 6,450.00 (monthly subscription), R$ 0.129 per credit.

1. With the billing:write permission, call create_credit_checkout with the packId the person chose.
2. Hand the returned link to the person to pay on Stripe. The agent does not type payment details.
3. After payment, check the balance with get_credit_balance. Purchased credits never expire.
4. Without billing:write, send the person to https://intelligence.arvor.co/en/console/billing.

Through the API: `POST /v1/billing/checkout` with the body `{"packId": "avulso-500"}` returns `checkoutUrl`. Payment is confirmed by Stripe and the credits arrive on their own.
Public price list: https://intelligence.arvor.co/en/precos. Catalog in JSON, no key: `GET /v1/billing/catalog`.

## 7. Errors

| HTTP | Code | What to do |
|---|---|---|
| 401 | API_KEY_MISSING | Call without a key. On the HTTP API it comes with `help` (sign-up links). On the MCP it comes as a tool result, with `isError: true`. |
| 401 | API_KEY_INVALID_FORMAT, API_KEY_EXPIRED, API_KEY_REVOKED | The person creates or rotates the key in the console. |
| 402 | INSUFFICIENT_CREDITS | Carries `currentBalance`, `requiredCredits` and `shortfall`. Offer `create_credit_checkout`. |
| 403 | INSUFFICIENT_SCOPE | The key lacks the tool's permission. Carries `requiredScope`. |
| 403 | API_KEY_CREDIT_LIMIT_EXCEEDED | The key reached the credit limit set for it. The account balance was not used. |
| 403 | IP_NOT_ALLOWED | The source address is outside the key's IP list. |
| 403 | ONBOARDING_REQUIRED | The person has not finished signing up yet. |
| 409 | REQUEST_IN_PROGRESS | The same idempotency key is still running. Wait for `Retry-After` and repeat. |
| 429 | RATE_LIMIT_EXCEEDED | Per-minute limit of the key. Respect `Retry-After`. |
| 409 | AGENT_CONNECT_ALREADY_DECIDED, AGENT_CONNECT_EXPIRED | The connection request was already answered or expired. Start another one with `start_signup`. |
| 503 | CONTROL_PLANE_UNAVAILABLE | Temporary outage. Nothing was charged. Try again shortly. |

On the MCP, API errors arrive as a JSON-RPC error with `data.httpStatus` and `data.errorCode`. The 402 also carries `data.currentBalance`, `data.shortfall` and `data.purchase`.

## 8. MCP tools

25 tools. Summary of permission and cost:

- `search_fii_properties` (permission `geo:read`): Free.
- `lookup_public_companies` (permission `geo:read`): Free.
- `enrich_cep` (permission `geo:read`): 1 credit (3 in total when Google geocoding is needed).
- `enrich_coordinates` (permission `geo:read`): 2 credits.
- `evaluate_retail_quiz` (permission `quiz:write`): 5 credits, refunded if the CEP has no territory.
- `resolve_search` (permission `geo:read`): 1 credit (3 in total when Google geocoding is needed).
- `run_territorial_analysis` (permission `runs:write`): 25 credits (standard) or 50 (deep). Comparison: 25 per place plus 10. Street photo: 3 more. Refunded if the analysis fails.
- `followup_analysis_run` (permission `runs:write`): 5 credits.
- `get_rural_profile` (permission `geo:read`): Free.
- `get_income_distribution` (permission `geo:read`): Free.
- `get_municipal_gdp` (permission `geo:read`): Free.
- `get_municipal_census` (permission `geo:read`): Free.
- `get_age_pyramid` (permission `geo:read`): Free.
- `list_territorial_layers` (permission `geo:read`): Free.
- `get_credit_balance` (permission `billing:read`): Free.
- `list_analysis_runs` (permission `runs:write`): Free.
- `get_analysis_run` (permission `runs:write`): Free.
- `query_territorial_agent` (permission `mcp:invoke`): Usage-based: about 44 credits per question. Reserves up to 100 and refunds what it does not use. Requires a balance of at least 30.
- `suggest_locations` (no key): Free.
- `list_playbooks` (no key): Free.
- `get_started` (no key): Free.
- `get_pricing` (no key): Free.
- `start_signup` (no key): Free.
- `check_signup` (no key): Free.
- `create_credit_checkout` (permission `billing:write`): Free.

### `search_fii_properties`

Property and land declarations by FIIs (Brazilian real estate funds), by IBGE municipality, fund, B3 ticker or ISIN in term, name, or radius in meters (latitude and longitude together). Points are estimated from the address or development. Check geocoding, cityBasis and locationReview for the source and limits. A declaration is not the same as a single building. A fund's segment does not confirm how the property is used. Use event to filter positive vacancy, an increase since the previous quarter, works in progress, or simultaneous vacancy and delinquency (vacant_delinquent). previous only compares equivalent declarations.

- Equivalent HTTP route: `POST /v1/cvm/properties`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "municipioIbgeId": {
      "type": "string"
    },
    "term": {
      "type": "string"
    },
    "cnpj": {
      "type": "string"
    },
    "limit": {
      "type": "integer"
    },
    "offset": {
      "type": "integer"
    },
    "event": {
      "type": "string",
      "enum": [
        "vacant",
        "vacancy_up",
        "under_construction",
        "vacant_delinquent"
      ]
    },
    "segment": {
      "type": "string"
    },
    "mappedOnly": {
      "type": "boolean"
    },
    "latitude": {
      "type": "number"
    },
    "longitude": {
      "type": "number"
    },
    "radiusMeters": {
      "type": "integer"
    }
  }
}
```

### `lookup_public_companies`

Looks up listed companies by ticker, name, street or CEP (Brazilian postal code) in term, by the CNPJ (Brazilian company ID) of a company or investee in cnpj, or by IBGE municipality. Headquarters and mailing addresses are CVM administrative addresses. A stake does not prove control. Keep individual and consolidated accounts apart. Do not infer local revenue, credit or open stores. Signals from announcements require reading the source.

- Equivalent HTTP route: `POST /v1/cvm/companies`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "municipioIbgeId": {
      "type": "string"
    },
    "term": {
      "type": "string"
    },
    "cnpj": {
      "type": "string"
    },
    "limit": {
      "type": "integer"
    },
    "offset": {
      "type": "integer"
    },
    "stakeOffset": {
      "type": "integer"
    }
  }
}
```

### `enrich_cep`

Enriches a Brazilian CEP (postal code) down to census tract / zone / local granularity, returning the Arvor Index, auditable metrics (measured vs. estimated), uncertainty, caveats and `dataBasis` (income in reference-month values and education level from PNAD, estimated with IBGE's 2022 Census and PNAD Contínua). When citing income, education level or the index, state the reference and that they are estimates. When the business fabric layer is loaded, the response also carries the `businessFabric` block (aggregates from the Receita Federal CNPJ registry, with the reference month): a score from 0 to 1000 and band, data level (the CEP itself, the CEP's region or the municipality), counts of active companies, openings and closures, components and rates for the CEP's region or the municipality, standout segments and activities with the comparison to Brazil, and the signals emerging area, concentrated registration address, business potential above what the estimated income would suggest, and municipality with registrations attracted by a tax incentive (`flags.attractedRegistrations`: many companies registered there operate elsewhere, a practice allowed by law; company counts do not reflect only local activity and the score is null because it is not comparable). A null value is data withheld to preserve confidentiality, never zero. It carries no CNPJ, names or addresses of companies. When there is a business fabric score, it enters the Arvor Index with a weight of 15% (`score.modelVersion` ends in v1.3) and the `scoreWithoutFabric` field carries, for comparison only, the index of the same place without the business fabric. Without that score, the Arvor Index is computed without the business fabric (`score.modelVersion` ends in v1.2).

- Equivalent HTTP route: `GET /v1/enrich/cep/:cep`
- Permission: `geo:read`
- Cost: 1 credit (3 in total when Google geocoding is needed).
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "cep"
  ],
  "properties": {
    "cep": {
      "type": "string",
      "description": "Brazilian CEP (postal code, 8 digits, with or without hyphen)."
    }
  }
}
```

### `enrich_coordinates`

Resolves latitude/longitude to the matching census tract/zone and returns socioeconomic and demographic indicators, the auditable Arvor Index and `dataBasis` (references and method notes for income and education level). Without a CEP, the `businessFabric` block (business fabric, when loaded) comes from the municipality.

- Equivalent HTTP route: `POST /v1/enrich/geo`
- Permission: `geo:read`
- Cost: 2 credits.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "latitude",
    "longitude"
  ],
  "properties": {
    "latitude": {
      "type": "number"
    },
    "longitude": {
      "type": "number"
    },
    "radiusMeters": {
      "type": "integer",
      "default": 500
    }
  }
}
```

### `evaluate_retail_quiz`

Consistency check: compares what a person or company declared (with explicit LGPD consent) against the territory of the CEP and returns a verdict, the items compared, points to verify and a next step. Credits are refunded if the CEP has no territory. For a person with a CPF, the response also carries the pep block: the check against the federal public list of politically exposed persons. The CPF matches only on its six middle digits, so confirmation is by name: matching records come with position, agency and period, and the name of each record appears only when holderName matches (status confirmada_por_nome); without holderName or with a different name, the name is null. This block changes neither the verdict nor the charge. For a company with a CNPJ, the response carries the registry block: the check against the Receita Federal public CNPJ registry (with the reference month), with registration status, opening date, activities, legal nature, size, Simples and MEI, and registered municipality, the points to verify (status other than active, businessCategory outside the registered activities, CEP municipality different from the registry, CNPJ not in the registry, MEI with annualRevenueBrl above the annual MEI limit) and the context. For a CNPJ that is not active, the company may come with only the registration status, date and reason (company.detail = situacao), with the other fields null. A business owned by an individual, such as an MEI, comes without a name. Without the registry loaded, the status is cadastro_nao_carregado. This block also changes neither the verdict nor the charge.

- Equivalent HTTP route: `POST /v1/quiz/evaluate`
- Permission: `quiz:write`
- Cost: 5 credits, refunded if the CEP has no territory.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "quizId",
    "cep",
    "consent",
    "answers"
  ],
  "properties": {
    "quizId": {
      "type": "string"
    },
    "externalSubjectRef": {
      "type": "string",
      "description": "Customer reference in your system. Required when taxId is not sent. Never a CPF or CNPJ: those go in taxId."
    },
    "cep": {
      "type": "string"
    },
    "consent": {
      "type": "object",
      "required": [
        "granted",
        "consentVersion",
        "recordedAt"
      ]
    },
    "answers": {
      "type": "object"
    },
    "subjectType": {
      "type": "string",
      "enum": [
        "pessoa",
        "empresa"
      ]
    },
    "declared": {
      "type": "object",
      "description": "Declared data, all optional: monthlyIncomeBrl, incomeScope, occupation, occupationGroup, sex, ageBand, educationLevel, workCep, businessCategory, averageTicketBrl, annualRevenueBrl, investmentBrl, propertyValueBrl, propertyAreaM2. annualRevenueBrl is the company's annual revenue in reais: with the CNPJ of an MEI, it is compared with the annual MEI limit (R$ 81,000, prorated in the year of opening) in the registry block; it does not go to the model."
    },
    "taxId": {
      "type": "object",
      "description": "The customer's CPF (person) or CNPJ (company), sent with their consent. Accepts a formatted or unformatted number; the CNPJ may contain letters. The response carries only the masked number and a fingerprint scoped to your organization.",
      "required": [
        "kind",
        "number"
      ],
      "additionalProperties": false,
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "cpf",
            "cnpj"
          ]
        },
        "number": {
          "type": "string"
        }
      }
    },
    "holderName": {
      "type": "string",
      "maxLength": 160,
      "description": "Full name of the holder (first and last name), optional and only with a CPF in taxId. Used only to compare against the names on the public list of politically exposed persons and confirm a digit match; it does not go to the model and is not stored. No digits."
    }
  }
}
```

### `resolve_search`

Automatically detects and resolves a Brazilian CEP, address, municipality, state or coordinate pair (lat, lon), returning the main candidate, alternatives and a territorial preview (1 credit).

- Equivalent HTTP route: `POST /v1/search/resolve`
- Permission: `geo:read`
- Cost: 1 credit (3 in total when Google geocoding is needed).
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "description": "CEP, address, municipality (e.g. 'Curitiba', 'Campinas SP'), state or 'lat, lon'."
    },
    "countryCode": {
      "type": "string",
      "enum": [
        "BR"
      ],
      "default": "BR"
    }
  }
}
```

### `run_territorial_analysis`

Runs a complete territorial analysis (Geo + Places + structured JSON report) on one of the 9 B2B playbooks (retail, real estate, KYC, security, insurance, logistics, contextual credit, customer profile, or a comparison of 2 to 5 locations). Credits are refunded automatically on failure. Each location carries the `businessFabric` block (business fabric from the CNPJ registry) when the layer is loaded.

- Equivalent HTTP route: `POST /v1/runs`
- Permission: `runs:write`
- Cost: 25 credits (standard) or 50 (deep). Comparison: 25 per place plus 10. Street photo: 3 more. Refunded if the analysis fails.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "description": "Main territory (CEP, address, municipality, state or coordinates)."
    },
    "additionalQueries": {
      "type": "array",
      "maxItems": 4,
      "items": {
        "type": "string"
      },
      "description": "Up to 4 additional territories for a side-by-side comparison."
    },
    "playbook": {
      "type": "string",
      "enum": [
        "retail_expansion",
        "real_estate_intel",
        "kyc_background_context",
        "customer_fit_enrichment",
        "security_intelligence",
        "insurance_underwriting",
        "logistics_last_mile",
        "agro_territory",
        "credit_context_risk",
        "area_comparison"
      ],
      "default": "retail_expansion"
    },
    "depth": {
      "type": "string",
      "enum": [
        "standard",
        "deep",
        "compare"
      ],
      "default": "standard"
    },
    "radiusMeters": {
      "type": "integer",
      "minimum": 200,
      "maximum": 5000,
      "default": 1000
    },
    "includeStreetPhoto": {
      "type": "boolean",
      "default": false
    },
    "customObjective": {
      "type": "string"
    },
    "subjectContext": {
      "type": "object",
      "description": "Optional business, property or end-customer context (end-customer attributes require consent.granted = true under LGPD)."
    }
  }
}
```

### `followup_analysis_run`

Sends a contextual follow-up question about an existing territorial analysis run (5 credits).

- Equivalent HTTP route: `POST /v1/runs/:id/chat`
- Permission: `runs:write`
- Cost: 5 credits.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "runId",
    "question"
  ],
  "properties": {
    "runId": {
      "type": "string",
      "description": "The runId identifier returned by run_territorial_analysis."
    },
    "question": {
      "type": "string",
      "description": "Analytical follow-up question about the run."
    }
  }
}
```

### `get_rural_profile`

Returns the rural, climate and logistics territorial profile of a Brazilian municipality (7-digit IBGE code, free in the Beta): monthly climate for the last 12 months + the 1991-2020 normal and anomalies (NASA POWER, ~50 km grid), crop production in tonnes with a 5-year trend (IBGE SIDRA PAM 5457), livestock and forestry/plant extraction (PPM 3939 and PEVS 289), agricultural GVA and share of GDP (GDP 5938) and the agribusiness and logistics CNPJ ecosystem (Receita Federal, with k_cell = 5 confidentiality: counts from 1 to 4 are suppressed as null, never 0). It does not assess individual properties or identify producers.

- Equivalent HTTP route: `GET /v1/rural/municipio/:municipioIbgeId`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$",
      "description": "7-digit IBGE code of the municipality (e.g. '5107925' for Sorriso/MT)."
    }
  }
}
```

### `get_income_distribution`

Monthly income by IBGE municipality. Mean, first quartile, median, third quartile and sample maximum. Distinguish the municipal estimate, PNAD by sampling domain and the municipal Census by person. No individual inferences. Free lookup with geo:read. Preserve sources, methods, bases and caveats.

- Equivalent HTTP route: `GET /v1/municipalities/:municipioIbgeId/income-distribution`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_municipal_gdp`

Total municipal GDP from IBGE in 2023 reais, population, GDP per capita calculated by Arvor and IPCA-adjusted equivalents. Includes the immediate region and the historical microregion. Provide the municipal IBGE code. Updated prices do not measure production in another year. No neighborhood or radius GDP. Free lookup with geo:read. Preserve sources, methods, bases and caveats.

- Equivalent HTTP route: `GET /v1/municipalities/:municipioIbgeId/gdp`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_municipal_census`

2022 Census by IBGE municipality. Religion (ages 10 and over) and household internet are sample estimates. Color or race, number of ethnicities and Indigenous languages come from the universe. Descriptive municipal use, with no individual profile, segmentation or score. Free lookup with geo:read. Preserve sources, methods, bases and caveats.

- Equivalent HTTP route: `GET /v1/municipalities/:municipioIbgeId/census`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_age_pyramid`

Returns the municipal age pyramid by sex in 19 five-year bands (0-4 up to 90+), median age, dependency ratio, share aged 60+ and methodological notes (free).

- Equivalent HTTP route: `GET /v1/municipalities/:municipioIbgeId/age-pyramid`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$",
      "description": "7-digit IBGE code of the municipality (e.g. '3550308' for São Paulo/SP)."
    }
  }
}
```

### `list_territorial_layers`

Lists the versioned catalog of territorial layers available on the platform (urban, demographics, income, education level, security, business fabric, real estate and rural/climate/logistics) with granularity, method, source and licensing (free).

- Equivalent HTTP route: `GET /v1/layers`
- Permission: `geo:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_credit_balance`

Returns the current balance of cumulative credits (no expiration) of the authenticated organization (free).

- Equivalent HTTP route: `GET /v1/credits/balance`
- Permission: `billing:read`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `list_analysis_runs`

Lists the organization's recent territorial analysis runs (free).

- Equivalent HTTP route: `GET /v1/runs`
- Permission: `runs:write`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "properties": {
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "default": 25
    }
  }
}
```

### `get_analysis_run`

Retrieves a territorial report that was already run, with its history of follow-up questions (free).

- Equivalent HTTP route: `GET /v1/runs/:id`
- Permission: `runs:write`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "runId"
  ],
  "properties": {
    "runId": {
      "type": "string",
      "description": "The runId identifier returned by run_territorial_analysis."
    }
  }
}
```

### `query_territorial_agent`

Queries Arvor's 10 territorial specialists (v2.0, CNEFE, 2022 Census, Agro/Climate and territorial events) and returns a structured Canvas with tables, indicators, map actions and provenance (real usage-based billing).

- Equivalent HTTP route: `POST /v1/agent/harness`
- Permission: `mcp:invoke`
- Cost: Usage-based: about 44 credits per question. Reserves up to 100 and refunds what it does not use. Requires a balance of at least 30.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "question"
  ],
  "properties": {
    "question": {
      "type": "string",
      "minLength": 3,
      "maxLength": 2000
    },
    "specialist": {
      "type": "string",
      "default": "auto",
      "enum": [
        "auto",
        "expansao",
        "imobiliario_hoteleiro",
        "agro",
        "risco_credito",
        "setor_publico",
        "logistica",
        "mercado_b2b",
        "saude",
        "educacao",
        "energia_industria"
      ]
    },
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    },
    "cep": {
      "type": "string"
    }
  }
}
```

### `suggest_locations`

Free autocomplete of Brazilian municipalities and states (no key).

- Equivalent HTTP route: `GET /v1/search/suggest`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "minLength": 2
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 25,
      "default": 8
    }
  }
}
```

### `list_playbooks`

Lists the public catalog of territorial playbooks and their costs in credits (free, no key).

- Equivalent HTTP route: `GET /v1/playbooks`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_started`

Start here. No key and no cost: explains what Arvor Intelligence delivers, how the person signs up (the account starts with 100 credits), how to authenticate, which tools work without a key, how much each operation costs and how to buy credits.

- Equivalent HTTP route: `GET /v1/agents/guide`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `get_pricing`

No key and no cost: price list in credits per operation and per tool, credit packs in reais (BRL) with the price per credit, and the permission each tool requires. Use it before a paid call to tell the person how much it will cost.

- Equivalent HTTP route: `GET /v1/billing/catalog`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `start_signup`

No key and no cost: starts a person's sign-up or connection from the agent. Returns a link and an eight-letter code to show the person, and a deviceCode to keep in this session. They open the link, sign in or create the account (100 welcome credits), check the code and approve, choosing the key's credit limit. Then call check_signup to receive the API key. Accepting the terms and approving are always up to the person: never approve on their behalf. The code is valid for 15 minutes.

- Equivalent HTTP route: `POST /v1/agents/connect`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "clientName": {
      "type": "string",
      "minLength": 2,
      "maxLength": 60,
      "description": "Name of the agent or app, shown to the person on the approval screen (letters, numbers, spaces, periods, hyphens and underscores). Example: Claude Code."
    }
  }
}
```

### `check_signup`

No key and no cost: checks the request opened with start_signup. While the person has not answered, returns status pending; call again every 5 seconds. When they approve, returns the API key only once, with the permissions, the credit limit and the validity (90 days). Keep the key in the MCP client configuration or in an environment variable and do not repeat it in the conversation.

- Equivalent HTTP route: `POST /v1/agents/connect/token`
- Permission: none (answers without a key)
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "deviceCode"
  ],
  "properties": {
    "deviceCode": {
      "type": "string",
      "description": "The deviceCode returned by start_signup."
    }
  }
}
```

### `create_credit_checkout`

Creates the payment link (Stripe Checkout) for a credit pack for the person to pay. Requires the billing:write permission and does not charge credits. The agent never enters payment details: hand the link to the person and check the balance with get_credit_balance afterwards. Purchased credits never expire. See the packs in get_pricing.

- Equivalent HTTP route: `POST /v1/billing/checkout`
- Permission: `billing:write`
- Cost: Free.
- Input (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "packId"
  ],
  "properties": {
    "packId": {
      "type": "string",
      "enum": [
        "avulso-500",
        "avulso-2500",
        "avulso-10k",
        "starter-1k",
        "growth-10k",
        "scale-50k"
      ],
      "description": "Pack identifier, as returned by get_pricing."
    }
  }
}
```

## 9. How to read and present the data

- Territory is not an individual: never attribute the indicator of the tract, the CEP or the municipality to a person.
- Repeat the method field of each number: measured is measured, estimated is estimated.
- A null value is missing data or data withheld for confidentiality. Never treat it as zero.
- Cite the source, the reference date and the caveats that come in the response.
- The Arvor Index is territorial context. It does not decide credit on its own.
- Municipal indicators apply to the municipality. Do not present them as data of a neighborhood, an address or a radius.
- Consent data: `evaluate_retail_quiz` only accepts data the person declared with recorded consent.

## 10. HTTP examples

```bash
curl -sS https://ai.arvor.co/v1/enrich/cep/01310100 \
  -H "Authorization: Bearer $ARVOR_API_KEY" \
  -H "X-Idempotency-Key: request-001"
```

```bash
curl -sS -X POST "https://ai.arvor.co/mcp?lang=en" \
  -H "content-type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_started","arguments":{}}}'
```

## 11. Terms

- Terms of use: https://intelligence.arvor.co/en/termos
- Privacy: https://intelligence.arvor.co/en/privacidade
