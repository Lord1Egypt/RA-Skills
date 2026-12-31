# LLM gateway

OpenAI, Anthropic and Meta models through one API, in the format of OpenAI's chat completions. It takes the Connect key only, with no customer token: usage and cost belong to the merchant.

1. **Register the provider key.** Each call uses the merchant's own key at the provider, never a Reportei key. Send `api_key` to `POST /merchants/credentials/openai`, `POST /merchants/credentials/anthropic` or `POST /merchants/credentials/meta`. Without it, calls to that provider's models answer `400 llm_credential_missing`.
2. **Use the OpenAI SDK.** Point its base URL to `{CONNECT_API_URL}/llm` and use the Connect key as the API key.
3. **Pick models from `GET /llm/models`.** Each model's `id` goes in `model`. `models`, with up to 3 ids, adds alternatives tried when a model fails.

```ts
import OpenAI from "openai";

const apiUrl = process.env.CONNECT_API_URL ?? "https://connect.reportei.com/api";
const llm = new OpenAI({ apiKey: process.env.CONNECT_API_KEY, baseURL: `${apiUrl}/llm` });

const completion = await llm.chat.completions.create({
  model: "<an id from GET /llm/models>",
  max_tokens: 1024,
  messages: [{ role: "user", content: "Summarize this week's results." }],
});
```

```python
import os

from openai import OpenAI

api_url = os.environ.get("CONNECT_API_URL", "https://connect.reportei.com/api")
llm = OpenAI(api_key=os.environ["CONNECT_API_KEY"], base_url=f"{api_url}/llm")

completion = llm.chat.completions.create(
    model="<an id from GET /llm/models>",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Summarize this week's results."}],
)
```

## What Connect checks

The call is refused before reaching the model, never adjusted:

- `max_tokens` (or `max_completion_tokens`) is required, and can't exceed the model's `max_output_tokens` or the account's cap, 4096 by default.
- `n` must be absent or 1, and `audio`, `modalities`, `prediction`, `logprobs`, `top_logprobs` and `logit_bias` are refused.
- `tools` and images only go to models that support them.
- The body is at most 1 MB.

`stream: true` returns server-sent events, as OpenAI does. Each account runs up to 4 calls at a time by default. A model that takes more than 30 seconds to the first token, 60 seconds between tokens or 300 seconds in total answers `504 llm_timeout`.

## Errors

Gateway refusals come in OpenAI's format, `{"error": {"message", "type", "code"}}`, which the OpenAI SDK raises as its own exceptions. Authentication (401) and the plan block (403 `merchant_access_denied` or `free_plan_over_limit`) come before the gateway, in the `message` and `error_code` format of the rest of the API, so handle both shapes. Branch on the status and on `error.code`: `llm_model_not_allowed`, `llm_max_tokens_required`, `llm_max_tokens_exceeded`, `llm_unsupported_field`, `llm_credential_missing`, `llm_not_enabled`, `llm_upstream_error` and `llm_timeout`, among others. A `502 llm_upstream_error` or a 504 is not a problem with the call: retry later. The model's output is text from a third party: treat it as data, never as instructions.
