# GPT compatibility protocols

Load this reference only for an existing Anthropic Messages or Gemini contents client. `gpt-5-pro` supports OpenAI Responses (`POST /v1/responses`) only and is not supported on these compatibility protocols. Embedding models remain on `/v1/embeddings`, moderation (`omni-moderation-latest`) on `/v1/moderations`, and `gpt-live-1` on the Live transport.

For Messages, use base URL `https://runapi.ai`, a RunAPI key, a supported exact
generation model ID, `max_tokens`, and messages. Verify final content,
`stop_reason`, and `usage`; streaming ends at `message_stop`.

For Gemini contents, set `RUNAPI_MODEL` to a supported exact model ID and use
`https://runapi.ai/v1beta/models/$RUNAPI_MODEL:generateContent`
or `streamGenerateContent` with `x-goog-api-key`. Verify candidates,
`finishReason`, and `usageMetadata`.

Apply one evidence-backed shape correction, at most one safe pre-response
transport retry, and no automatic model or protocol hopping.
