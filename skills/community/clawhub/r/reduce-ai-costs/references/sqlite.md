# Import usage from SQLite

Use Node.js 22.13+ or 24+ with the built-in SQLite module. From the application root, point the CLI at a local database and a single physical table. Use a snapshot when possible. A running application can change its database independently.

    reduce-ai-costs --sqlite ./usage.db --table inference_requests --days 7

Set `--days` to the complete days covered by the table, including `--days 30` for a 30-day export. This scales costs to 30 days without filtering rows. Omit it for sample totals only. Use one row per request, including separate rows for repeated calls. The importer rejects empty tables and tables above 100,000 rows instead of silently truncating usage.

| Field | Accepted column names | Meaning |
| --- | --- | --- |
| Model | model, model_id | Exact model ID |
| Input | input, input_tokens | Uncached input token count |
| Output | output, output_tokens | Output token count |
| Cache reads | cache_read, cache_read_input_tokens, cache_read_tokens | Cached tokens read |
| Cache writes | cache_write, cache_creation_input_tokens, cache_write_tokens | Tokens written to the cache |
| Cost | current_usd, cost_usd | Actual USD token charge for that request |
| Endpoint | endpoint | chat, responses, messages or embeddings, or the corresponding /v1/ API path |
| Source file | path, source_path | Project-relative filename |
| Source line | line, source_line | One-based call location, requires a source file |

Model, input and output are required. Supply only one column for each field. Present fields must have valid values in all rows. Use numeric counts and prices. If the provider includes cached tokens in input, subtract them before importing. If your schema stores prompts under input or output, use a separate normalized table or a token-only usage file.

The importer opens the database read-only. It reads a fixed list of columns and accepts a table name with letters, digits and underscores, starting with a letter or underscore. It rejects views, virtual tables, generated fields in the mapping, symlink files and SQL expressions. It never sends rows to Cheaper Inference. The CLI fetches the public pricing catalog separately unless you supply a local catalog.

## OmniRoute call logs

For an OmniRoute SQLite snapshot, select the call_logs table.

    reduce-ai-costs --sqlite ./omniroute.db --table call_logs --days 7

The importer recognizes this table by its tokens_in and tokens_out columns. It subtracts tokens_cache_read and tokens_cache_write from inclusive input exactly once. It keeps tokens_out intact because it already includes reasoning. The importer rejects cache counts that exceed input and mismatched totals in tokens_total or total_tokens. These rules apply only to the OmniRoute schema.

It reads model or model_id and can carry through provider, endpoint, duration_ms, status_code, source_path and source_line. It accepts only current_usd or billed_usd as an actual charge. It ignores dashboard cost estimates, HTTP request paths, prompts and responses.
