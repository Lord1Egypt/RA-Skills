# How an agent can get a stock quote or market data

Bundled with the Navigator Skill because no live AgentReady task page for this exists yet. Every claim below comes from the vendor pages named under it, read on 2026-12-01. These are data APIs, not investment advice, and a quote here has not been checked against a live call.

Read the latest price or end-of-day data for a ticker. To place orders or read an account, use check-brokerage-account instead.

## Start here

1. **[Alpha Vantage](https://agentready-tools.com/tools/alpha-vantage)** (Free key, email signup): Alpha Vantage's key page says its free stock API service covers the majority of its datasets for 25 API requests per day, and that the key form asks for an email address. Its docs describe a GLOBAL_QUOTE function that takes function, symbol and apikey, for example https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=IBM&apikey=demo, and an optional datatype of json or csv. The docs also point to an official MCP server at https://mcp.alphavantage.co/. Whether the key needs email verification, and what the MCP server requires, were not checked.

   Source: https://www.alphavantage.co/support/#api-key, https://www.alphavantage.co/documentation/, checked 2026-12-01.

2. **[Marketstack](https://agentready-tools.com/tools/marketstack)** (Free plan, 100 requests per month): Marketstack's pricing page lists a Free plan at $0 per month with 100 requests per month, end-of-day data, 1 year of history, HTTPS encryption and non-commercial use. Its FAQ says the same 100 requests and up to 12 months of history. The docs say V2 endpoints use HTTPS GET requests and return JSON. The access key parameter name and the base URL were not read, so open the docs page before writing the call.

   Source: https://marketstack.com/pricing, https://marketstack.com/, https://docs.apilayer.com/marketstack/docs/api-documentation, checked 2026-12-01.

Booking and limits: Keep the key in an environment variable and never ask for it in chat. Free limits are small, so cache a result instead of calling in a loop. Say which source and date each price came from, and do not present it as advice. No call was run for this page.
