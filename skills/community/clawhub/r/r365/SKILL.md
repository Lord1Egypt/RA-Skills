---
name: r365
description: Use when the user asks about Restaurant365 (R365) data - daily/period sales or checks, check detail, GL transactions or invoices, the chart of accounts, locations, or labor punches/hours - through the read-only r365-odata MCP tools. Not for writing, posting, or editing anything in R365.
---

# R365 (read-only)

## Setup (once, before the tools will answer)

The tools come from the `r365-odata-mcp` server. Install it, then register it with your client:

1. **Install the server** — `npm install -g https://github.com/phyrex-net/r365-odata-mcp/releases/download/v0.1.0/r365-odata-mcp-0.1.0.tgz` (once published to npm, `npx -y r365-odata-mcp` works instead).
2. **Provide credentials** — either environment variables `R365_USERNAME` (format `Domain\Username`) and `R365_PASSWORD`, or a JSON file (`{"username":"Domain\\Username","password":"…"}`) pointed at by `R365_CREDENTIALS_FILE`. Credentials are only ever sent to `odata.restaurant365.net`.
3. **Register the server** — a stdio entry in your client's MCP config:
   `{"mcpServers":{"r365-odata":{"command":"r365-odata-mcp","env":{"R365_USERNAME":"Domain\\Username","R365_PASSWORD":"…"}}}}`
4. **R365 side** — the OData connector must be enabled on the instance, and the user needs the Accounting Clerk or Full Access role.

Use the `r365_*` tools from the `r365-odata` MCP server. Everything is read-only; nothing here can create, edit, approve, or delete R365 data. If asked to write to R365, say it is out of scope.

## Pick the tool

| Question | Tool |
| --- | --- |
| Which stores / what is the location id or number? | `r365_list_locations` |
| Sales for a day or range, by location | `r365_sales_checks` |
| What was on one check, how was it paid | `r365_sales_check_detail` (take `salesId` and `date` from `r365_sales_checks`) |
| Invoices, journal entries, deposits (accounting headers) | `r365_gl_transactions`, then `r365_gl_transaction_detail` for debit/credit lines |
| Chart of accounts | `r365_gl_accounts` |
| Hours, punches, labor cost | `r365_labor_punches` |
| Anything else in the schema | `r365_describe_schema`, then `r365_odata_query` |

Always resolve the location first. Pass a location GUID, `locationNumber`, or exact name to `location`; if a name is ambiguous the tool lists the candidates, so ask the user which one.

## Rules that prevent wrong answers

- **Sales and labor lag.** They appear only after R365 polls the Daily Sales Summary (DSS). Today and sometimes yesterday can be empty or partial. When the range includes the last day or two, say so. Transactions (GL) are near real-time.
- **31-day cap on sales.** R365 rejects sales queries over 31 days. `r365_sales_checks` splits ranges up to 92 days into 30-day requests; beyond that, ask for narrower ranges. In `r365_odata_query`, `SalesEmployee`, `SalesDetail` and `SalesPayment` need a date window of at most 31 days (or a single `salesId`), and do not accept `$select`.
- **Truncation.** If a result has `truncated: true`, totals cover only the returned rows. Narrow the date range or location instead of presenting the totals as complete.
- **Voids.** `r365_sales_checks` leaves voided checks out of totals unless `include_voids` is true. State which you used.
- **Dates are business dates**, `YYYY-MM-DD`, both ends inclusive. Report times in the user's time zone.
- **Rate limit.** R365 allows 750 requests per 15 seconds for the whole instance, shared with every other integration. Avoid fan-out; the tools retry once after `Retry-After` and then report the limit.
- **Never invent data.** If a tool returns an error or zero rows, say that and why (credentials, DSS lag, wrong location, date range). Do not estimate or fill in numbers. A 401 means credentials or role problems: `Domain\Username` format, correct password, and the Accounting Clerk or Full Access role. A personal login only sees that user's Location Access.
- **Money fields** are as R365 returns them (`netSales`, `grossSales`, `tax`, `tip`, `total`). Do not mix gross and net, and name which one you report. Prefer **netSales** for "sales for the day": `grossSales` is sometimes 0 on delivery-platform tickets (Uber Eats, etc.), so a summed gross can come out below net even though every row is populated (not a missing-field bug).
- **Totals are over every fetched row, not the sample.** `r365_sales_checks` and `r365_labor_punches` (and the other list tools) page through the result (R365 does not send `@odata.nextLink`; the plugin uses `$top`/`$skip`, live-confirmed as stable, and dedupes by id). `limit` only caps the sample of rows returned. Trust `rowsFetched`, `complete`, and `totals` / `byLocation` (and `byJob` for labor). If `complete` is false, a 20,000-row safety ceiling was hit; narrow the range or location. `truncated` is an alias for `!complete`.
- **Neighbor-day tickets.** A one-day sales query can include a few tickets whose `date` (and the `mm/dd/yyyy` at the end of `receiptNumber`) falls on a neighboring day. The result reports `neighborDateTickets`. Set `business_date_only: true` to drop those from totals; tell the user how many were excluded if you do.
- **Sales `$orderby` is ignored.** R365 accepts `$orderby` on `SalesEmployee` / `SalesDetail` / `SalesPayment` but does not sort by it. `r365_odata_query` will set `orderbyIgnoredByR365` when that happens. `$orderby` does work on non-sales sets such as `Transaction`.
- **`createdOn` on sales** is often the Daily Sales Summary poll time (next morning), not the check time. Do not treat `date` as midnight or as proof of the local calendar day; use `receiptNumber`'s trailing date or `business_date_only` when reconciling.

## Incremental sync

`r365_gl_transactions` with `min_row_version` returns rows with a higher `rowVersion`, ordered by it, plus `maxRowVersion` to pass next time. Deleted records are in the `EntityDeleted` entity set via `r365_odata_query`.
