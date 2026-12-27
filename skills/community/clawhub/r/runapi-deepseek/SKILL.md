---
name: deepseek
description: Call the DeepSeek API and DeepSeek Search through RunAPI using OpenAI-compatible clients. Use deepseek-flash for the current V4.1 Flash revision, deepseek-v4.1-flash-1214 for the pinned Flash revision across all four protocols, deepseek-v4.1-flash-1017 for the older revision through Chat Completions or Anthropic Messages, or deepseek-v4-pro-0813 for the pinned V4 Pro revision; other models retain their documented protocol support.
documentation: https://runapi.ai/models/deepseek.md
provider_page: https://runapi.ai/providers/deepseek.md
catalog: https://runapi.ai/models.md
metadata:
  openclaw:
    homepage: https://runapi.ai/models/deepseek
    primaryEnv: OPENAI_API_KEY
    requires:
      env: [OPENAI_API_KEY, OPENAI_BASE_URL]
    envVars:
    - {name: OPENAI_API_KEY, required: true, description: RunAPI API key used by OpenAI-compatible DeepSeek clients.}
    - {name: OPENAI_BASE_URL, required: true, description: Set to https://runapi.ai/v1 for DeepSeek on RunAPI.}
---

# DeepSeek on RunAPI

The current official revision is DeepSeek-V4.1-Flash-1214, updated on
2026-12-14. V4.1 Flash first launched on 2026-09-10. Use `deepseek-flash`;
`deepseek-v4-flash` and `deepseek-v4-flash-vision-exp` remain compatibility
names. The official upgrade does not establish the revision of every RunAPI
service option. Third-party versions remain unconfirmed unless separately
verified. See the [current model reference](https://runapi.ai/models/deepseek/v4.1-flash.md).

Use OpenAI-compatible endpoints at `https://runapi.ai/v1` as the primary protocol.

## Primary protocol recipe

### Authenticate

Set `OPENAI_API_KEY` to a RunAPI API key and `OPENAI_BASE_URL` to `https://runapi.ai/v1`.

### Send request

```python
from openai import OpenAI
client = OpenAI(api_key="YOUR_RUNAPI_TOKEN", base_url="https://runapi.ai/v1")
response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=[{"role": "user", "content": "Explain this decision."}],
)
print(response.choices[0].message.content)
print(response.usage)
```

For long output, set `stream=True` and
`stream_options={"include_usage": True}`; consume through `[DONE]`.
`deepseek-v4-flash` additionally supports one custom function on Responses;
keep automatic tool selection and one serial call/result lifecycle.

For image input, use `deepseek-flash` only where the current model contract
permits it. DeepSeek documents image input, but RunAPI has not tested vision
on every service option. The retired `deepseek-v4-flash-vision-exp` name is
a historical compatibility alias, not a separate recommended vision model.

### Verify result

For Chat, require final assistant content, `finish_reason`, and `usage`. For
Responses, require final output, one usage-bearing `response.completed`, and
`[DONE]` when streaming.

### Stop boundaries

Correct a rejected shape once using the structured error. Retry transport once
only before any response or Usage and when replay is safe. Record a terminal
error and stop without changing model or protocol. Add tools, reasoning,
storage, cache controls, documents, or multimodal input only when the current
RunAPI contract verifies the exact model/protocol shape.

## Web search

Run synchronous web search through `POST /v1/tools/search` with
`Authorization: Bearer $OPENAI_API_KEY` (no `model` field; the path selects
DeepSeek Search). Required: `query` (1–128 Unicode characters, non-blank).
Optional: `count` (integer 1–50), `ori_question` (1–128 characters or `null`),
`localization` (string), and `need_content` (boolean). Unknown fields are
ignored; streaming is not supported. Returns HTTP 200 with `{"results": [...]}`;
an empty `results` array is a valid response and incurs no charge.

## Compatibility protocols

Load [compatibility protocols](references/compatibility-protocols.md) only when an existing client requires Anthropic Messages or Gemini contents.

## Supported models

| Model ID | Use when |
|---|---|
| `deepseek-flash` | Current V4.1 Flash 1214 official revision for fast text and reasoning |
| `deepseek-v4-flash-vision-exp` | Historical compatibility alias, not a separate vision model |
| `deepseek-v4-pro` | Higher-quality verified text workloads |
| `deepseek-v4-flash` | Compatibility alias for Flash |
| `deepseek-v4.1-flash-1214` | Pinned V4.1 Flash 1214 revision; all four compatibility protocols |
| `deepseek-v4.1-flash-1017` | Pinned V4.1 Flash 1017 revision; Chat Completions and Messages only |
| `deepseek-v4-pro-0813` | Pinned V4 Pro 0813 revision |

## References

- <https://runapi.ai/models/deepseek.md>
- <https://runapi.ai/providers/deepseek.md>
- <https://runapi.ai/models.md>

The pinned `deepseek-v4.1-flash-1214` revision supports Chat Completions,
Anthropic Messages, Responses and Gemini generateContent (including streaming).
Use `deepseek-flash` for floating Flash revisions. See [Pricing](https://runapi.ai/models/deepseek/v4.1-flash-1214.md).
