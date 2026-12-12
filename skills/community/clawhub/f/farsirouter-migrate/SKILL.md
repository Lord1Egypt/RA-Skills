---
name: farsirouter-migrate
description: Move an existing project from OpenAI, Anthropic, OpenRouter or another OpenAI-compatible provider to FarsiRouter (farsirouter.ir). Use when the user asks to switch a codebase, service or tool to FarsiRouter, to replace an OpenAI or OpenRouter base URL and key, to map model names to FarsiRouter model ids, or to compare what the current models would cost on FarsiRouter.
---

# Migrate a project to FarsiRouter

A migration changes three things: the base URL, the API key and the model ids. The request and response shapes stay the same, because FarsiRouter speaks the OpenAI and Anthropic formats.

| From | To |
| --- | --- |
| `https://api.openai.com/v1`, `https://openrouter.ai/api/v1`, any OpenAI-compatible URL | `https://api.farsirouter.ir/v1` |
| `https://api.anthropic.com` | `https://api.farsirouter.ir/anthropic` |
| `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY` values | a key starting with `sk-fr-` from https://farsirouter.ir/keys |

## Steps

1. Find every place the project talks to a model provider. Search for the base URLs above, for `base_url`, `baseURL`, `api_base`, `OPENAI_BASE_URL`, `OPENAI_API_BASE`, `ANTHROPIC_BASE_URL`, for the key variable names, and for model strings (`gpt-`, `claude-`, `gemini-`, `deepseek`, and `vendor/model` ids). Include `.env.example`, deployment config, CI secrets lists, Docker and Helm files. List what you found before changing anything.

2. Map each model id. FarsiRouter ids are flat catalogue ids such as `claude-sonnet-4.6`, `gpt-5.2`, `deepseek-v4-flash`. Load `GET https://api.farsirouter.ir/v1/models` (public) or use `search_models` from the FarsiRouter MCP server, and look up every model the project uses:
   - OpenRouter `vendor/model` ids drop the vendor prefix and often differ in punctuation. Look the model up; do not derive the id by string editing.
   - Dated provider names (`claude-sonnet-4-5-20250929`, `gpt-4o-2024-08-06`) are not in the catalogue. Use the catalogue id of the same model.
   - When the exact model is not offered, show the user the closest ones with their prices and let them choose. Do not pick a substitute silently.

3. Check the features the project relies on against what FarsiRouter supports:

   | Feature | On FarsiRouter |
   | --- | --- |
   | Chat Completions, streaming, function tools, JSON mode, vision input | Supported, subject to the model's `supported_features` |
   | Responses API | Supported without `previous_response_id`, background mode or stored responses: send the whole conversation in `input` |
   | Hosted tools (web search, code interpreter, file search, computer use) | Not supported. Replace with function tools the project runs itself |
   | Anthropic Messages, token counting, prompt caching | Supported |
   | Anthropic Batches, Files, server-side tools | Not supported |
   | `n` greater than 1 | Not supported. Send separate requests |
   | Assistants, fine-tuning, audio and video endpoints | No endpoint. Leave that part on the current provider and tell the user |
   | OpenRouter routing fields (`provider`, `models`, `route`, `transforms`) | Ignored and reported in the `x-ignored-params` header. Remove them |

   Report anything unsupported before editing. A partial migration that keeps one feature on the old provider is a valid result.

4. Make the change in configuration first. Prefer a new `FARSIROUTER_API_KEY` variable and a configurable base URL over editing call sites, so the project can switch back. Update `.env.example` and the README's setup section. Never write a real key into a tracked file.

5. Set `max_tokens` (or `max_output_tokens`) where the code does not. FarsiRouter reserves a request's maximum cost before it runs, and a missing limit makes that reserve the model's full output size, which a small wallet balance may not cover.

6. Keep error handling keyed on status codes. FarsiRouter returns the same shapes as the API it mirrors, with `type` values such as `billing_error` (402, wallet balance) and `model_not_found` (404). Add handling for 402 if the project had none: on a prepaid wallet it is the error a production service will meet first.

7. Test with one cheap request per changed code path, then run the project's own tests. Each test request spends a little from the wallet, so say so first.

8. Report: the files changed, the model mapping table (old id, new id, price per 1M input and output tokens in USD and Toman), anything left on the old provider and why, and how to roll back.

## Cost comparison

When the user asks what the move saves, use live numbers only. `pricing.discount_percent` in `/v1/models` is how far FarsiRouter's price is below the provider's official price for that model. With the MCP server connected, `get_model` returns both prices and `estimate_cost` prices a workload. If a model has no discount, say so.

## Reference

Docs, in Persian: https://farsirouter.ir/docs. API details: the `farsirouter-api` skill. Tool setup (Claude Code, Cursor, Codex and others): the `farsirouter-setup` skill.
