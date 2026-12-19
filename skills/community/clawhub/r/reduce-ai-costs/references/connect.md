# Read usage from a provider

Skip this step if a local [usage export](usage.md) already covers the app. Use the connector only when the operator authorizes a read from that specific provider and scope. Choose an isolated project or workspace that actually serves the application. A shared workspace's totals can overstate its spend.

## Setup

Run from a trusted checkout or installed CLI. Supply exactly one provider, one scope and 1 to 90 complete UTC days (up to 30 for OpenRouter). Replace the example IDs. The current partial UTC day is excluded.

| Provider | Process environment variable | Report scope |
| --- | --- | --- |
| [OpenAI completion usage](https://platform.openai.com/docs/api-reference/usage/completions) | `OPENAI_ADMIN_KEY` | One project beginning with `proj_` |
| [Anthropic message usage](https://platform.claude.com/docs/en/manage-claude/usage-cost-api) | `ANTHROPIC_ADMIN_KEY` | One Claude Console workspace beginning with `wrkspc_` |
| [OpenRouter activity](https://openrouter.ai/docs/api/api-reference/analytics/get-user-activity-grouped-by-endpoint) | `OPENROUTER_MANAGEMENT_KEY` | One workspace UUID |
| [Langfuse Cloud observations](https://langfuse.com/docs/api-and-data-platform/features/public-api) | `LANGFUSE_SECRET_KEY` | `REGION:PROJECT_ID:MODEL_ID` |

Have the operator inject the required credential into the process with a secret manager. Use the least privileged credential that can read the report. Admin credentials may carry additional authority. Never put their values in chat, CLI arguments, a project file or an MCP configuration. The tool does not read credentials from dotenv files.

```sh
reduce-ai-costs --connect openai --scope proj_example --days 30
reduce-ai-costs --connect anthropic --scope wrkspc_example --days 14
reduce-ai-costs --connect openrouter --scope 550e8400-e29b-41d4-a716-446655440000 --days 30
reduce-ai-costs --connect langfuse --scope eu:exampleproject:openai/gpt-4.1 --days 7
```

The OpenAI connector reads `GET /v1/organization/usage/completions` on `api.openai.com`. The Anthropic connector reads the supported legacy Claude Console report at `GET /v1/organizations/usage_report/messages` on `api.anthropic.com`. Enterprise analytics keys use a different API. For accounts without access to these reports, use an export.

## OpenRouter

Use a workspace management key with `activity:read`. The connector reads `GET /api/v1/activity` on `openrouter.ai`, filtered and grouped by workspace. It retrieves the full 30-day period in one request or one specific date per request for shorter periods. Each row reports daily endpoint totals without prompts. The baseline uses USD credits spent. A row with a positive BYOK inference cost is excluded from comparison. The import stops if replayed cache hits exceed prompt tokens.

Use a workspace dedicated to standard text generation. Activity totals cannot separate cache writes, hosted tools, media or other charges from text inference. If these apply, supply a token-only export with matching USD amounts. Check attribution when auditing a default workspace, since older activity may predate workspace tracking.

## Langfuse Cloud

Use a project key with read access to traces. Choose the project's region (`eu`, `us` or `jp`) and the exact model name recorded by the application. The connector queries `GET /api/public/v2/observations` on that region's Langfuse Cloud host, restricted to one project, one model and `GENERATION` observations. Review the result as a **single-model estimate**. Restrict the project to the intended app and environment. Sampling, incomplete instrumentation or duplicate tracing can distort the estimate.

The request asks for `fields=core,usage` and applies the model filter on the server. This excludes prompts, inputs, outputs, metadata and free-form model parameters. It receives observation identifiers and timestamps to validate the report, then discards them. The calculation uses disjoint `usageDetails` counts and ignores inferred Langfuse costs. Supply a local export for multiple models, self-hosted instances, specialized pricing, or periods exceeding 10,000 observations.

```sh
reduce-ai-costs --usage ./langfuse.json --format langfuse --days 7
reduce-ai-costs --usage ./openrouter.csv --format openrouter --days 30
```

## Results and limits

- Requests send the credential only to its provider. The scanner uses a separate public catalog download with no project data or credentials. Supply `--catalog FILE` to skip that download. The provider read still needs a network connection.
- OpenAI, Anthropic and Langfuse estimates use reference list prices. For an actual bill, negotiated pricing, prepaid commitments or Scale Tier, provide a local export with `current_usd` for the same traffic.
- OpenAI includes cache hits and writes in gross input. The importer subtracts both. Anthropic reports uncached input and cache usage separately. Unsupported cache durations, batch jobs, nonstandard tiers, media and hosted tools are excluded from comparable spend. Separate regional or long-context Anthropic traffic and scheduled OpenAI completions before importing.
- Review the exact model IDs. Providers may report resolved IDs that differ from the alias requested in code. Never merge unmatched traffic by guessing.
- A mismatched scope, a looping cursor, or an unavailable report stops the import. OpenAI and Anthropic require one complete bucket per day. OpenRouter and Langfuse can omit idle days. Reports can lag during recent days. Each import is limited to 16 MiB and 30 seconds, with up to 10 pages for paginated APIs. Try a shorter period or a local export.
