---
name: farsirouter-api
description: Write and debug code that calls the FarsiRouter API (farsirouter.ir), an OpenAI-compatible and Anthropic-compatible gateway to hundreds of AI models. Use when adding FarsiRouter to an application with the OpenAI SDK, Anthropic SDK, LangChain, LlamaIndex, the Vercel AI SDK or plain HTTP, when choosing a model id or checking its price, and when handling FarsiRouter errors, rate limits, streaming, tool calls or billing.
---

# Build with the FarsiRouter API

FarsiRouter serves hundreds of models from OpenAI, Anthropic, Google, DeepSeek and other providers behind one key. Code written for the OpenAI or Anthropic SDK works after changing the base URL, the key and the model id.

## Addresses and authentication

| API | Base URL | Notes |
| --- | --- | --- |
| OpenAI-compatible | `https://api.farsirouter.ir/v1` | Chat Completions, Responses, Embeddings, Images, Models |
| Anthropic-compatible | `https://api.farsirouter.ir/anthropic` | Messages, token counting, Models. Give the SDK this URL without `/v1` |

Send the key as `Authorization: Bearer sk-fr-...` or as `x-api-key: sk-fr-...`. Both work on every endpoint. Keys are created at https://farsirouter.ir/keys and shown once.

Read the key from an environment variable (`FARSIROUTER_API_KEY`). Keep it on the server: a key in front-end code, a mobile app or a Git repository lets anyone spend the wallet. Use one key per project so usage is separate and a leak means revoking one key.

## Endpoints

| Endpoint | Use |
| --- | --- |
| `POST /v1/chat/completions` | Every text model. `messages`, `stream`, `tools`, `tool_choice`, `response_format`, `reasoning_effort`, `max_tokens` |
| `POST /v1/responses` | Responses API, used by Codex CLI. `input`, `instructions`, `tools` of type function, `max_output_tokens` |
| `POST /v1/embeddings` | `input` string or array, `encoding_format`, `dimensions` |
| `POST /v1/images/generations` | `prompt`, `n` from 1 to 10, `size`, `quality` (support depends on the model) |
| `GET /v1/models` | Public, no key: every callable model with its live price |
| `POST /anthropic/v1/messages` | Anthropic Messages format for every text model. `max_tokens` is required |
| `POST /anthropic/v1/messages/count_tokens` | Token counting |

Ready code for each SDK is in [references/sdk-examples.md](references/sdk-examples.md).

## Model ids and prices

Model ids are flat catalogue ids: `claude-sonnet-4.6`, `gpt-5.2`, `deepseek-v4-flash`. Dated provider names (`claude-sonnet-4-5-20250929`) and `vendor/model` ids are not in the catalogue and return 404.

Never write a model id or a price from memory. Get them from `GET https://api.farsirouter.ir/v1/models`, or from the `search_models`, `get_model` and `estimate_cost` tools when the FarsiRouter MCP server is connected. Each model in `/v1/models` has:

- `id`, `owned_by` (provider), `category` (`text`, `image`, `audio`, `video`), `context_length`, `max_output_tokens`, `input_modalities`, `supported_features` (for example `tools`, `vision`, `reasoning`, `json_mode`), `is_free`
- `pricing.input` and `pricing.output`: USD per 1M tokens
- `pricing.toman_input_per_1k` and `pricing.toman_output_per_1k`: Toman per 1,000 tokens
- `pricing.discount_percent`: how far the price is below the provider's official price (positive means cheaper)
- `pricing.per_unit` and `pricing.unit`: media models, USD per unit such as one image

For an agent or any code that calls functions, pick a model with `tools` in `supported_features`.

## What differs from the original APIs

- `n` is always 1. Send several requests for several answers.
- Responses API: `previous_response_id`, background mode and server-side storage are not supported. Send the whole conversation in `input`. A request with `previous_response_id` returns 400.
- Hosted and server-side tools (web search, code execution, file search, computer use) are not supported on either API. Function tools you define work.
- Anthropic Batches and Files are not supported. Thinking blocks come back only from Claude models.
- Only standard fields reach the provider. Other fields are ignored and named in the `x-ignored-params` response header.

Response headers worth logging: `x-request-id` (the row of this request on the usage page), `x-ratelimit-remaining` (requests left this minute for the key), `x-output-limit` (set when the wallet could not cover the full output reserve and the output was capped).

## Billing behaviour to design for

- The wallet is prepaid, held in USD and shown with its Toman equivalent. There is no subscription and no minimum top-up.
- Before a request runs, FarsiRouter reserves its maximum cost from the wallet, then charges the real token count and releases the rest. Send `max_tokens` (or `max_output_tokens`): without it the reserve assumes the model's maximum output, and a small balance may fail with 402 or get its output capped.
- A request that fails or that the provider rejects costs nothing.
- A stream cut by the client is charged for the input tokens and the tokens generated so far.
- Reasoning tokens count as output tokens and can exceed `max_tokens`. The real cost is what `usage` returns.
- Cached prompt tokens are charged at the model's cache price.

## Errors

`/v1/*` returns OpenAI-shaped errors, `/anthropic/*` Anthropic-shaped ones. Branch on the status code and the `type` field, never on the message text.

| Status | `/v1` type | `/anthropic` type | Meaning | Retry |
| --- | --- | --- | --- | --- |
| 400 | `invalid_request` | `invalid_request_error` | Bad body or parameter | No, fix the request |
| 401 | `auth_error` | `authentication_error` | Key missing, malformed or revoked | No |
| 402 | `billing_error` | `billing_error` | Balance cannot cover the reserve | No, top up or lower `max_tokens` |
| 403 | `permission_error` | `permission_error` | Blocked account, or key not allowed this model or IP. `code: minimum_discount_not_met` means the model's discount is below the key's floor | No |
| 404 | `model_not_found` | `not_found_error` | Model id not in the catalogue | No |
| 429 | `rate_limit_error` | `rate_limit_error` | Per-key requests per minute exceeded | Yes, after `retryAfter` seconds |
| 500 | `server_error` | `api_error` | Internal error | Yes, with backoff |
| 502 | `upstream_error` | `api_error` | Provider failed | Yes, or use another model |
| 503 | `service_unavailable` | `overloaded_error` | Temporarily unavailable, see `Retry-After` | Yes |
| 504 | `upstream_timeout` | `api_error` | Provider too slow | Yes |

Retry 429 and 5xx with exponential backoff (1, 2, 4 seconds). The OpenAI and Anthropic SDKs already do this. An error after a stream has started arrives as an event inside the stream with status 200.

## Reference

Full documentation, in Persian: https://farsirouter.ir/docs. With the FarsiRouter MCP server connected, `search_docs` and `read_doc` return the pages as Markdown.
