# API reference
Use when: API reference pages, endpoint docs, SDK and library reference entries, CLI help and flag reference, configuration or environment variable reference. For the repository README or changelog, use `readme-docs.md`; for inline comments and docstrings, use `comments.md`.

## Specific checks
- **Match the code, not the wishlist.** Read the handler, route, schema, CLI parser or config loader before writing a claim. If the source is not available, keep the draft's claims and say they are unchecked rather than adding new ones.
- **Every entry has the caller's facts.** Method and path, or command and subcommand; required and optional parameters with types; defaults only when the code sets them; units and limits; return shape and status codes; errors and side effects such as retries or writes. Leave `[fill in: default?]` when a fact is missing.
- **Examples are real and runnable.** Use the exact field names, flags, paths, types and status codes from the source. Never invent a default, rate limit, timeout, auth scheme, enum value or error code. Show one minimal request and its matching response.
- **Say limits where they apply.** Pagination, maximum page size, idempotency, permissions, deprecations and version notes belong next to the parameter or endpoint they affect. If the code does not state a limit, do not make one up.
- **Plain, scannable prose.** Lead with what the endpoint or command does. Use a table or definition list for repeated parameters; keep descriptions short and concrete. Cut marketing adjectives and benefits that do not help a caller.
- **Keep identifiers exact.** Names, casing, paths, flags, env vars, error codes, status codes, versions, anchors and code samples stay unchanged except for a real error.
- **Indonesian entries** keep the same technical terms the codebase uses (endpoint, payload, token, cache), use plain imperative Indonesian for actions, and preserve every identifier and value.

## Avoid
- "Our powerful, comprehensive API empowers developers", "seamlessly integrate", "robust and scalable", "best-in-class".
- "Handles errors gracefully", "returns the appropriate response", "various options are available": name the code, status or option instead.
- A list of features that repeats the parameter table, or an example that uses fields the endpoint does not accept.
- Promising backwards compatibility, a default or a rate limit that the source does not state.

## Example (endpoint, English)
Before: "In today's fast-paced commerce landscape, our comprehensive refunds API empowers teams to seamlessly manage returns. It handles errors gracefully and returns the appropriate response."
After: "`POST /v1/refunds` creates a refund for an order. Send `order_id` and `amount` in cents (minimum 100); `idempotency_key` is optional. Returns `201` with `refund_id` and `status`. Returns `409 REFUND_EXISTS` if a refund already exists and `422 AMOUNT_TOO_SMALL` if `amount` is below 100."

## Example (CLI help, Indonesian)
Before: "Perintah `export` yang canggih dan fleksibel ini membantu Anda melakukan ekspor data secara komprehensif dengan berbagai pilihan yang tersedia."
After: "`export` menulis data ke berkas CSV. Pemakaian: `tool export --out <path> [--since <date>] [--limit <n>]`. `--since` bawaan: awal bulan berjalan; `--limit` bawaan: 1000. Contoh: `tool export --out orders.csv --since 2026-01-01`."

## Second pass for this medium
- Do the method, path, flags, fields, types, defaults, limits, status and error codes all match the code or source notes?
- Are missing defaults or limits left as `[fill in: ...]` instead of invented?
- Is the entry free of marketing filler and repeating feature lists, with one real example?
