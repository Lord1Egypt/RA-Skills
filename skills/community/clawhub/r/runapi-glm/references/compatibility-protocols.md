# GLM compatibility protocols

Load this reference only for an existing OpenAI Responses, Anthropic Messages, or Gemini contents client.

`glm-5.3` supports OpenAI Responses (`POST /v1/responses`) and Anthropic
Messages (`POST /v1/messages`), and does not support Gemini `contents`. Select
another GLM model when Gemini `contents` is required.

For Responses, use base URL `https://runapi.ai/v1`, a RunAPI key, and a
supported exact model ID. Verify final output text, `status`, and `usage`;
streaming ends at `response.completed`.

For Messages, use base URL `https://runapi.ai`, a RunAPI key, a supported exact
model ID, `max_tokens`, and text messages. Verify final content, `stop_reason`,
and `usage`; streaming ends at `message_stop`.

For Gemini contents, set `RUNAPI_MODEL` to a supported exact model ID (excluding
`glm-5.3`) and use `https://runapi.ai/v1beta/models/$RUNAPI_MODEL:generateContent`
or `streamGenerateContent` with `x-goog-api-key`. Verify candidates,
`finishReason`, and `usageMetadata`.

Apply one evidence-backed shape correction, at most one safe pre-response
transport retry, and no automatic model or protocol hopping.

`glm-5.4` supports basic text Responses, Messages and Gemini contents through Chat compatibility bridges. Images and hosted tools are unavailable. Preserve the model ID and verify the target protocol completion and usage fields.
