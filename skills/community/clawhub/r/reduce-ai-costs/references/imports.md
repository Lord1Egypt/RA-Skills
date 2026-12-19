# Import local usage

Choose **one export for one app and one period**. Filter to the project or workspace first. Use a usage export with model IDs and separate input and output token counts. A spending total, a credit balance, or a combined token count cannot establish the token mix.

```sh
reduce-ai-costs --usage ./billing/openai-usage.csv --days 7
reduce-ai-costs --usage ./logs/requests.jsonl --format omniroute --days 30
reduce-ai-costs --usage - --days 7 < ./exports/anthropic-usage.json
```

Use `--days` for the number of complete days represented by the file. The monthly projection multiplies costs by 30 divided by this number. Without a period, model totals are treated as monthly and request logs show sample costs only. Dates in filenames and individual timestamps do not establish coverage. Check the period before sharing a savings figure.

The importer reads the file locally. The default audit fetches a public model catalog. Pass `--catalog FILE` for a local snapshot. Use `--no-discover` to skip automatic discovery or `--scan-only` to skip both pricing and usage. Prefer exports with prompt, completion, header, key and user fields removed. Native records can contain these fields. The importer discards them and uses fixed diagnostic messages.

## Accepted files

Use UTF-8 CSV with a header, a JSON array or object, or JSONL with one complete record per line. Quoted CSV fields may contain commas, doubled quotes or newlines. Use plain numeric token counts without thousands separators. Header names can use snake case, camel case or spaces. The CLI limits local files to 64 MiB. Import up to 200,000 source records and 512 CSV columns at a time.

Use `--format` when different providers use the same field names. The default is `auto`. A format hint selects accounting rules and cannot recover missing columns.

| Format | Supported records | Token accounting |
| --- | --- | --- |
| `openai` | Organization completions usage CSV or JSON grouped by model, including `data[].results[]`. Native Chat Completions and Responses with `model` and `usage`. Identified embeddings can omit output. | Subtract cached reads and cache writes from `input_tokens` or `prompt_tokens`. Reconcile `input_uncached_tokens` if present. Accept `input_cached_tokens`, nested token details and `input_cache_write_tokens`. Keep `output_tokens` or `completion_tokens` inclusive of reasoning. |
| `anthropic` | Messages usage grouped by model in CSV or `data[].results[]`, or a Messages object with `model` and `usage`. | `uncached_input_tokens` or native `input_tokens` already exclude reads and writes. Keep `cache_read_input_tokens` separate. Use `cache_creation_input_tokens` once or sum the 5-minute and 1-hour fields in `cache_creation`. Exclude extended writes from standard pricing. |
| `openrouter` | Activity CSV with `model` or `model_permaslug`, `tokens_prompt`, `tokens_completion`, `cost_total`. Activity API `data[]` with `requests`, `prompt_tokens`, `completion_tokens` and numeric `usage`. Generation `data` or native `usage`. | Prefer paired `native_tokens_prompt` and `native_tokens_completion` on generation records. Subtract cache tokens from the prompt total. Reasoning is already in completion tokens. Use billed credits in USD once. BYOK and identified non-token charges require separate verification. |
| `langfuse` | Generation and embedding observations in `data[]`, `observations[]`, JSONL or CSV with JSON-encoded `usageDetails`. Select model-bearing observations before export. | Flat usage details are disjoint. Keep `input`, `input_cached_tokens` or `cache_read_input_tokens`, and `cache_creation_input_tokens` separate. Add a separate `output_reasoning_tokens` bucket to `output`. Only explicit `providedCostDetails.total`, `providedTotalCost` or user-supplied spend counts as reported cost. |
| `omniroute` | `logs[]`, `history[]`, request CSV or JSONL with `tokens_in` and `tokens_out`, `promptTokens` and `completionTokens`, or nested `tokens`. Model analytics tables can use `models[]` with `inputTokens`, `outputTokens` and `cachedInputTokens`. | Expect inclusive input. Subtract `tokens_cache_read` and `tokens_cache_write` or corresponding cache counts. Ignore `tokens_reasoning` already counted in output. Use only the model table of an analytics response. A false `cachedInputTokensComplete` flag requires review. Ignore estimated dashboard cost. |

For plain disjoint CSV use the following columns. Rows with the same model and route are combined. For request data, use [the strict JSON schema](usage.md) or one JSON object per line with request metadata.

```csv
model,input,output,cache_read,cache_write,current_usd
gpt-5.4-mini,12000000,2500000,8000000,0,20.85
```

A native request can include a recognized endpoint, provider, relative source `path`, `line`, `latency_ms`, `success` or a hexadecimal `fingerprint` of 16 to 128 characters. Supply a digest you have already computed locally. Request IDs are checked for duplicates where available and discarded. A recorded failure with zero tokens remains a failed request. Successful records require token volume.

## Check the result

- Match the imported period and totals to the source. Collapse streaming updates into one final usage record per request. Combine paginated results first. Keep requests and aggregates in separate files, and never combine a summary with its underlying rows.
- Check whether the source counted cache hits inside input. For example, an inclusive input of 100 with 35 cache hits maps to 65 ordinary input and 35 cached input. An Anthropic record with 100 uncached input and 35 cache hits represents 135 input tokens. Missing cache columns do not establish that caching was absent.
- Use `current_usd`, `billed_usd` or `token_cost_usd` for verified spend in the same period. For ordinary provider billing CSV, `cost_usd`, `total_cost_usd` and `amount_usd` are accepted. Supply a consistent cost basis within each route. Review subscription, reseller or free traffic before relying on a list-price comparison.
- Check batch, special service tiers, regional rates, long context, extended cache retention, paid tools, media and failed requests. The comparison excludes recognized exceptions. Missing flags, older router versions, estimates made by telemetry tools and mixed pricing in aggregate rows can hide exceptions. Split such traffic or prepare disjoint [usage JSON](usage.md). Unknown models and unverified routes need review.
- Discovery checks only the root and immediate `exports/`, `billing/`, `usage/`, `logs/` and `data/` folders. Names include `usage.csv`, `openai-usage-2026-05.json`, `openrouter-activity.csv`, `langfuse-generations.json` and `omniroute-call-logs.jsonl`. It skips symlinks and arbitrary logs. If several files match, select one with `--usage`.

## Provider references

[OpenAI organization usage](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/completions/) · [Anthropic usage reports](https://platform.claude.com/cookbook/observability-usage-cost-api) · [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [OpenRouter activity](https://openrouter.ai/docs/api/api-reference/analytics/get-user-activity) · [Langfuse token accounting](https://langfuse.com/docs/observability/features/token-and-cost-tracking) · [OmniRoute cache reporting](https://github.com/cheaper-inference/OmniRoute/blob/release/v3.8.55/docs/ops/CACHED_INPUT_REPORTING.md)
