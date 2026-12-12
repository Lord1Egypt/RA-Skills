# Gemini compatibility protocols

Load this reference only when an existing application already requires an
OpenAI Chat Completions, OpenAI Responses, or Anthropic Messages client. New
Gemini integrations use Gemini `contents` from the main skill.

`gemini-4-hydrogen`, `gemini-4-carbon`, and `gemini-3.7-flash` support OpenAI
Chat Completions (`POST /v1/chat/completions`) in addition to Gemini `contents`,
and do not support OpenAI Responses (`POST /v1/responses`) or Anthropic Messages
(`POST /v1/messages`). All other callable Gemini models support Chat
Completions, Responses, and Messages.

For Chat Completions, set `OPENAI_API_KEY` to a RunAPI key and the OpenAI client
base URL to `https://runapi.ai/v1`. Call `client.chat.completions.create` with a
supported exact Gemini model ID and `messages`. For streaming, set `stream=True`
and request terminal Usage with `stream_options.include_usage`. Verify final
assistant content, `finish_reason`, terminal `usage`, and `[DONE]` for SSE.

For `gemini-4-hydrogen`, send nonempty `messages`. JSON is the default;
`stream: true` selects SSE. `reasoning_effort` accepts `low`, `medium`, `high`,
and `xhigh`, defaulting to `high`; `include_thoughts` is optional. Images,
audio, video, and PDF files all use `image_url` content parts, with at most
10 files per request. Single-turn custom function declarations are supported.
Hosted search, including a function named `googleSearch`, tool-result history,
continuation, and agent workflows are unsupported.

For OpenAI Responses, set base URL `https://runapi.ai/v1`, a RunAPI key, and a
supported exact Gemini model ID (excluding `gemini-4-hydrogen`,
`gemini-4-carbon`, and `gemini-3.7-flash`). Verify final output text, `status`,
and `usage`; streaming ends at `response.completed` followed by `[DONE]`.

For Anthropic Messages, use base URL `https://runapi.ai`, a RunAPI key, a
supported exact Gemini model ID (excluding `gemini-4-hydrogen`,
`gemini-4-carbon`, and `gemini-3.7-flash`), `max_tokens`, and `messages`. Verify
final content, `stop_reason`, and `usage`; streaming ends at `message_stop`.

Apply one evidence-backed shape correction, at most one safe pre-response
transport retry, and no automatic model or protocol hopping.
