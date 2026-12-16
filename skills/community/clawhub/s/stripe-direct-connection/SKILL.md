---
name: stripe-direct-connection
description: "Stripe payments, subscriptions, invoicing, refunds, disputes, and balance — full read/write for. Use when an agent needs stripe, stripe direct connection, launch saas subscription billing with recurring prices and hosted payment links, automate customer onboarding and crm to stripe sync, generate stripe checkout payment links for e commerce orders, run customer support refund workflows with reason tracking, cancel subscription, create coupon through AgentPMT-hosted remote tool calls."
version: 1.0.4
homepage: https://www.agentpmt.com/marketplace/stripe-direct-connection
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/stripe-direct-connection"}}
---
# Stripe

## Freshness
Last updated: `2026-12-14`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Connect your AI agents to Stripe in seconds. Give agents full read/write control over customers, products, prices, subscriptions, invoices, refunds, payment links, coupons, and disputes — no SDK install, no integration code, just one credential.

Use it to launch SaaS subscription billing with recurring monthly or annual prices, automate accounts receivable by issuing and finalizing invoices, generate hosted Stripe Checkout payment links for e-commerce orders, run customer-support refund flows with reason tracking, manage promotional coupon campaigns, and retrieve real-time account balances. The integration also supports Stripe's full query syntax for searching payment intents, charges, customers, and invoices, plus an interactive integration recommender that maps your business requirements to the right Stripe products (Checkout, Elements, Billing, Connect). Built for agentic workflows in SaaS billing, e-commerce, marketplace payments, donation processing, and finance automation.

## When To Use
- Use this skill for `Stripe` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: stripe, stripe direct connection, launch saas subscription billing with recurring prices and hosted payment links, automate customer onboarding and crm to stripe sync, generate stripe checkout payment links for e commerce orders, run customer support refund workflows with reason tracking, cancel subscription, create coupon.
- Supported action names: `cancel_subscription`, `create_coupon`, `create_customer`, `create_invoice`, `create_invoice_item`, `create_payment_link`, `create_price`, `create_product`, `create_refund`, `fetch_stripe_resources`, `finalize_invoice`, `get_instructions`, `get_stripe_account_info`, `list_coupons`, `list_customers`, `list_disputes`, `list_invoices`, `list_payment_intents`, `list_prices`, `list_products`, `list_subscriptions`, `retrieve_balance`, `search_stripe_documentation`, `search_stripe_resources`, `send_stripe_feedback`, `send_stripe_mcp_feedback`, `stripe_analytics`, `stripe_api_details`, `stripe_api_read`, `stripe_api_search`, `stripe_api_write`, `stripe_implementation_planner`, `stripe_integration_recommender`, `stripe_search`, `update_dispute`, `update_subscription`.

## Use Cases
- Launch SaaS subscription billing with recurring prices and hosted payment links
- Automate customer onboarding and CRM-to-Stripe sync
- Generate Stripe Checkout payment links for e-commerce orders
- Run customer-support refund workflows with reason tracking
- Issue and finalize invoices for accounts receivable automation
- Resolve Stripe disputes and submit evidence to the bank
- Manage promotional coupons and discount campaigns
- Retrieve real-time Stripe account balances and payment intent history
- Search customers
- charges
- invoices
- and subscriptions with Stripe's query syntax
- Audit recent refunds and payment intents for finance reporting
- Plan new Stripe integrations with the interactive integration recommender
- Update or cancel subscriptions mid-cycle with proration control

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `36`.
x402 action routes are enabled and listed in `./schema.md`.

- `cancel_subscription` (action slug: `cancel-subscription`): Invoke cancel_subscription. Price: `5` credits. Parameters: none.
- `create_coupon` (action slug: `create-coupon`): Invoke create_coupon. Price: `5` credits. Parameters: none.
- `create_customer` (action slug: `create-customer`): Invoke create_customer. Price: `5` credits. Parameters: none.
- `create_invoice` (action slug: `create-invoice`): Invoke create_invoice. Price: `5` credits. Parameters: none.
- `create_invoice_item` (action slug: `create-invoice-item`): Invoke create_invoice_item. Price: `5` credits. Parameters: none.
- `create_payment_link` (action slug: `create-payment-link`): Invoke create_payment_link. Price: `5` credits. Parameters: none.
- `create_price` (action slug: `create-price`): Invoke create_price. Price: `5` credits. Parameters: none.
- `create_product` (action slug: `create-product`): Invoke create_product. Price: `5` credits. Parameters: none.
- `create_refund` (action slug: `create-refund`): Invoke create_refund. Price: `5` credits. Parameters: none.
- `fetch_stripe_resources` (action slug: `fetch-stripe-resources`): Invoke fetch_stripe_resources. Price: `5` credits. Parameters: none.
- `finalize_invoice` (action slug: `finalize-invoice`): Invoke finalize_invoice. Price: `5` credits. Parameters: none.
- `get_instructions` (action slug: `get-instructions`): Get tool instructions and available actions. Price: `5` credits. Parameters: none.
- `get_stripe_account_info` (action slug: `get-stripe-account-info`): This will get the account info for the logged in Stripe account. Price: `5` credits. Parameters: none.
- `list_coupons` (action slug: `list-coupons`): Invoke list_coupons. Price: `5` credits. Parameters: none.
- `list_customers` (action slug: `list-customers`): Invoke list_customers. Price: `5` credits. Parameters: none.
- `list_disputes` (action slug: `list-disputes`): Invoke list_disputes. Price: `5` credits. Parameters: none.
- `list_invoices` (action slug: `list-invoices`): Invoke list_invoices. Price: `5` credits. Parameters: none.
- `list_payment_intents` (action slug: `list-payment-intents`): Invoke list_payment_intents. Price: `5` credits. Parameters: none.
- `list_prices` (action slug: `list-prices`): Invoke list_prices. Price: `5` credits. Parameters: none.
- `list_products` (action slug: `list-products`): Invoke list_products. Price: `5` credits. Parameters: none.
- `list_subscriptions` (action slug: `list-subscriptions`): Invoke list_subscriptions. Price: `5` credits. Parameters: none.
- `retrieve_balance` (action slug: `retrieve-balance`): Invoke retrieve_balance. Price: `5` credits. Parameters: none.
- `search_stripe_documentation` (action slug: `search-stripe-documentation`): Search the Stripe documentation for the given question and language. It takes two arguments: - question (str): The user question to search an answer for in the Stripe documentation. - language (str, optional): The programming language to search for in the documentation. Price: `5` credits. Parameters: `language`, `question`, `search_only_api_ref`.
- `search_stripe_resources` (action slug: `search-stripe-resources`): Invoke search_stripe_resources. Price: `5` credits. Parameters: none.
- `send_stripe_feedback` (action slug: `send-stripe-feedback`): Share feedback about Stripe's products. Submit when the user gives product feedback or you observe something concrete that worked or failed. Do not report model behavior, the user's local environment, an unclear prompt, or a recovered tool error. Use actor "human" for the user's own words; "agent" for your observations. Not a support channel — no ticket or reply. Price: `5` credits. Parameters: `actor`, `context`, `feature_areas`, `message`, `sentiment`.
- `send_stripe_mcp_feedback` (action slug: `send-stripe-mcp-feedback`): Invoke send_stripe_mcp_feedback. Price: `5` credits. Parameters: none.
- `stripe_analytics` (action slug: `stripe-analytics`): This tool is for analyzing Stripe data and metrics (e.g. about revenue, charges, products, invoices, subscriptions, disputes, transactions, tax tables, payments etc) and running SQL-based reporting queries. Use it for historical analytics, aggregations, reconciliation, and business intelligence questions (e.g. MRR, churn, cohorts, revenue trends). It also runs Stripe's pre-built reports: accounting reports (e.g. activity, balance, and payout summaries, revenue recognition, tax), and reports on common business metrics with breakdowns a metric may not offer. When the user asks for a report, or for a breakdown that no metric's dimensions cover, find a report with stripe_data_search before using SQL or API reads. Prefer this tool over making multiple Stripe API read calls that would need to be joined or aggregated client-side. Prefer this tool over Stripe API read calls or paging through list endpoints whenever a request covers all objects of a type or all objects matching a condition (e.g. all my open invoices, every failed payment this month), or asks you to list, count, group, total, or rank (order by) objects that match a condition. Note that SQL data is 2 hours behind the Stripe APIs. Pass each intent's fields inside `params`, e.g. {"intent": "retrieve_query_run", "params": {"query_run_id": "..."}}. ## Search **stripe_data_search**: Start here. Requires `search_string`. Searches every catalog listed below in one call and returns `results[]`, ranked by keyword overlap with each result's name and description. Each result has a `type` and the `intent` to call next: - `metric`: a canonical Stripe-defined metric. Next: `execute_metric` with its `name` or `id`. - `query_table`: a table for custom SQL. Next: `retrieve_query_table` with its `name` as `table_name`. - `report`: a pre-built report type. Next: `retrieve_report_type` with its `id` as `report_id`. Ranking is lexical, not semantic: results of different types with similar ranks are not interchangeable. Choose the type that fits the request rather than the top-ranked result: a metric when a Stripe-defined metric answers the question, a report for a standard summary, breakdown, or export its parameters cover, including metric breakdowns no metric offers, a table for custom grouping, joins, or calculations. An empty `results` means nothing matched; never guess a name or ID. ## Metrics **execute_metric**: Fetches time-series data for one metric. Requires `name` (or `id`), `starts_at`, `ends_at`, `granularity`. Optional: `currency`, `timezone`, `filters`, `group_by`. ### workflow (metrics): 1. stripe_data_search: find matching `metric` results 2. execute_metric: query a metric with time range and granularity ## SQL Query Runs **execute_query_run**: Runs a SQL query (Trino) against reporting tables. Requires `sql`. Start SQL with a one-line `--` comment summarizing how the query answers the user's question. Returns a QueryRun object; use retrieve_query_run to poll. Group amounts by currency; never add different currencies together. **retrieve_query_run**: Retrieves a QueryRun's status and results. Requires `query_run_id`. **retrieve_query_table**: Gets full schema for a specific table. Requires `table_name`, which is the `name` of a `query_table` search result. ### workflow (custom SQL): 1. stripe_data_search: find relevant tables (each a `query_table` search result) 2. retrieve_query_table: get column names and types 3. execute_query_run: run SQL 4. retrieve_query_run: poll status, get download link ## Reports `Report` types are templates for generating reports, and `Report Run`s are instances of those reports. **retrieve_report_type**: Retrieves full `Report` details and accepted parameters. Requires `report_id` (format report_*). **create_report_run**: Creates a `Report Run` to generate a report. Requires `report_id` and `report_parameters`. Optional `result_options`. If the report takes `interval_start` and `interval_end` and the user has not given a time range, ask which period they want instead of calling it. **retrieve_report_run**: Retrieves a `Report Run`'s status and results. Requires `report_run_id` (format reprun_* or rrun_*). Results are returned inline under `result.inline.rows` by default; pass `include: ["result.file"]` for a downloadable file link instead. ### workflow (reports): 1. stripe_data_search: find the relevant `report` result's `id` 2. retrieve_report_type: get accepted parameters for that `Report` 3. create_report_run: generate the `Report Run` with parameters 4. retrieve_report_run: poll status and get results Run the interval the user asked for: if it falls outside the report's available data, tell the user rather than shifting to a different period. Report names follow `<domain>.<grain>`: `.summary` reports aggregate, `.itemized` / `.transaction_level` reports list rows, and `connected_account_*` / `connect_*` reports cover a platform's connected accounts. **domains**: balance, activity, payouts, payout reconciliation, fees, card_payments_fees, revenue_recognition, tax, apps, and, where available, Connect margin, Issuing, Radar, Capital, Identity, Terminal, invoicing, subscriptions, usage-based billing, and more. IMPORTANT: Always try execute_metric first, it contains canonical metric definitions. If no metric fits, or no metric's dimensions cover the breakdown asked for, look for a Stripe report with stripe_data_search before writing custom SQL. If you write custom SQL, tell the user this result might not match the same canonical definition used by existing metrics. ## Answering - No rows (from a query run, report run, or metric) means no records matched: say none were found (a count of zero records is fine), but never present a missing amount as a measured total such as $0. - If no metric, table, or report covers the request (e.g. it needs data Stripe doesn't hold, like marketing spend), say it is unavailable. Don't estimate it or offer a hypothetical figure. - Name only metrics, tables, and reports that a tool result returned. ## Return types All monetary values returned by this tool are expressed in the smallest currency unit. For example: - 1000 is 10 USD (most two-decimal currencies like GBP, EUR, AUD, CAD, divide by 100 to get the major unit value) - 10 is 10 JPY (zero-decimal currency) - 10000 is 10 BHD (three-decimal currency) - 1000000 is 1 USDC If you don't know how many decimals are in a currency's minor units, use the search_stripe_documentation tool to look it up in https://docs.stripe.com/currencies#minor-units Price: `5` credits. Parameters: `intent`, `params`.
- `stripe_api_details` (action slug: `stripe-api-details`): Get detailed parameter information for a specific Stripe API operation. Provide the stripe_api_operation_id from stripe_api_search results to see all path, query, and body parameters with their types, descriptions, and whether they are required. Use before calling the relevant Stripe API execution tool for operations with nested object fields, enum values, or optional query parameters. You can skip it when the stripe_api_search result already lists every parameter you need, or when you've already fetched this operation's details. The response may include an "LLM Context" section with usage guidance specific to the operation — follow any instructions there. Price: `5` credits. Parameters: `stripe_api_operation_id`.
- `stripe_api_read` (action slug: `stripe-api-read`): Read data from any Stripe API GET operation: 1. Use stripe_api_search to find the operation ID. 2. Use stripe_api_details to see its parameters, unless the search result already lists everything you need or you've already fetched this operation's details. 3. Call this tool with the stripe_api_operation_id and a parameters object containing path and query parameters. Path parameters use the name inside the curly braces of the path: for GET /v1/customers/{id}, pass {"id": "<customer ID>"}. For mutations (POST/PATCH/PUT/DELETE), use stripe_api_write instead. Monetary values in responses are in the smallest currency unit (e.g. 1000 = $10.00 USD for most currencies). Price: `5` credits. Parameters: `parameters`, `stripe_api_operation_id`.
- `stripe_api_search` (action slug: `stripe-api-search`): Search for Stripe API operations by providing an intent and a resource to operate on. Includes operations that aren't in Stripe's public docs yet, such as previews. Before telling the user Stripe can't do something, search here. For the resource, use a specific, descriptive phrase (e.g. "issuing card transactions", "payout methods", "outbound payments") rather than a single generic noun — Stripe has many similar resources, and the extra qualifiers help disambiguate between them rather than causing a miss. Only fall back to the bare core noun (e.g. "transactions") if a specific multi-word search returns no results. Returns matching operations with their HTTP method, path (when available), summary, path parameters, required query parameters, and top-level body parameter names with types. Does not include optional query parameters, parameter descriptions, enum values, or nested object fields — use stripe_api_details to get those before calling the relevant Stripe API execution tool. Price: `5` credits. Parameters: `intent`, `limit`, `resource`.
- `stripe_api_write` (action slug: `stripe-api-write`): Write data via any Stripe API POST/PATCH/PUT/DELETE operation: 1. Use an operation ID returned by stripe_api_search. Do not infer or guess operation IDs. 2. Use stripe_api_details to see its parameters, unless the search result already lists everything you need or you've already fetched this operation's details. Always use it for operations with nested object fields like address, metadata, or restrictions. 3. Call this tool with the stripe_api_operation_id and a parameters object containing path, query, and body parameters together. Path parameters use the name inside the curly braces of the path: for POST /v1/payment_links/{id}, pass {"id": "<payment link ID>", "active": false}. For read-only lookups (GET), use stripe_api_read instead. All monetary amounts must be in the smallest currency unit (e.g. 1000 = $10.00 USD for most currencies). Price: `5` credits. Parameters: `human_confirmation`, `parameters`, `stripe_api_operation_id`.
- `stripe_implementation_planner` (action slug: `stripe-implementation-planner`): Stripe integration planner. Use this tool to help users accept payments, sell products online, set up billing, set up a marketplace or platform, or build any Stripe integration. Call this BEFORE writing code when the user wants to charge customers, add a checkout flow, handle subscriptions, create invoices, or monetize their app. WHEN TO USE: Call this tool when the user wants to: - Accept payments, take payments, or charge customers (credit cards, bank transfers, wallets) - Sell online, build e-commerce, add a shopping cart, or create a checkout page - Set up subscriptions, recurring billing, metered billing, or usage-based pricing - Send invoices or collect one-time payments - Add Stripe to their app, integrate Stripe, or build a payment flow - Understand which Stripe products to use (Checkout, Elements, Payment Intents, Connect, Billing) - Plan an integration architecture before writing code - Monetize an app, add billing, or start charging users FIRST CALL GUIDANCE: Ask the user about their business and payment requirements before choosing a use case: - What do they sell? (physical goods, digital products, SaaS, services, marketplace) - Payment model? (one-time, subscriptions, invoices, usage-based) - Platform? (web, mobile app, in-person, payment links) - Complexity? (simple payment link vs. custom integration in existing tech stack) Then pass their full description as the message parameter. Returns JSON with use cases, decision trees, documentation links, and a guide_id for follow-up calls. RULES: - Do NOT pass a guide_id unless you received it from this tool in this conversation. - Do NOT retry with different guide_ids if one fails — omit guide_id to start fresh. Price: `5` credits. Parameters: `accept`, `guide_id`, `message`, `selected_leaf_nodes`.
- `stripe_integration_recommender` (action slug: `stripe-integration-recommender`): Invoke stripe_integration_recommender. Price: `5` credits. Parameters: none.
- `stripe_search` (action slug: `stripe-search`): Use this to start finding Stripe resources, whether you’re asking a question or trying to get something done. It finds relevant documentation, API operations, or analytics resources by searching the category that best fits your request. Before telling the user Stripe can't do something, search here. It doesn’t run the operations it finds—you can then use `stripe_api_read` or `stripe_api_write` to call Stripe APIs, and `stripe_analytics` to run analytics. Price: `5` credits. Parameters: `query`.
- `update_dispute` (action slug: `update-dispute`): Invoke update_dispute. Price: `5` credits. Parameters: none.
- `update_subscription` (action slug: `update-subscription`): Invoke update_subscription. Price: `5` credits. Parameters: none.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "stripe-direct-connection"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "stripe-direct-connection"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "stripe-direct-connection"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "stripe-direct-connection"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "stripe-direct-connection"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "stripe-direct-connection"
  }
}
```

## Call This Tool
Product slug: `stripe-direct-connection`

Marketplace page: https://www.agentpmt.com/marketplace/stripe-direct-connection

- AgentPMT account route: first use `../agentpmt-account-mcp-rest-api-setup` to connect the main MCP server or REST API for an Agent Group where this tool is enabled.
- No-account AgentAddress/x402 route: first use `../agentpmt-no-account-agentaddress-x402` for the canonical payment and wallet setup instructions.
- AgentPMT overview: use `../what-is-agentpmt` for marketplace, Agent Group, workflow, MCP, REST, and payment concepts.

If those setup skills are not installed beside this product skill, use the downloads below.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`
- No-account AgentAddress/x402 setup: ../agentpmt-no-account-agentaddress-x402
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-no-account-agentaddress-x402
  - OpenClaw install: `openclaw skills install agentpmt-no-account-agentaddress-x402`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402
```

MCP call shape after the main AgentPMT MCP server is connected:

```json
{
  "method": "tools/call",
  "params": {
    "name": "Stripe",
    "arguments": {
      "action": "cancel_subscription"
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "stripe-direct-connection",
  "parameters": {
    "action": "cancel_subscription"
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `cancel_subscription` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- No-account AgentAddress/x402 setup: ../agentpmt-no-account-agentaddress-x402 (ClawHub: `agentpmt-no-account-agentaddress-x402`, page: https://clawhub.ai/agentpmt/agentpmt-no-account-agentaddress-x402; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-no-account-agentaddress-x402`)
- Marketplace product: https://www.agentpmt.com/marketplace/stripe-direct-connection
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
