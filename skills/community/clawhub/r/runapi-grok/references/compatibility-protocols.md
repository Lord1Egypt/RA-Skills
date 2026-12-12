# Grok compatibility protocols

Load this reference only for an existing Anthropic Messages or Gemini contents client.

Protocol boundaries by model:
- `grok-4.6` does not support Anthropic Messages or Gemini `contents` (use Chat Completions or Responses).
- `grok-4.20-0309-non-reasoning` supports Anthropic Messages (text-only) and does not support Gemini `contents`.
- `grok-4.5` and `grok-4.7` (plain text only) support both Anthropic Messages and Gemini `contents`.

For Messages, use base URL `https://runapi.ai`, a RunAPI key, a supported exact
model ID (`grok-4.5`, `grok-4.7`, or `grok-4.20-0309-non-reasoning`),
`max_tokens`, and messages. Verify final content, `stop_reason`, and `usage`;
streaming ends at `message_stop`.

For Gemini contents, set `RUNAPI_MODEL` to a supported exact model ID
(`grok-4.5` or `grok-4.7`) and use
`https://runapi.ai/v1beta/models/$RUNAPI_MODEL:generateContent`
or `streamGenerateContent` with `x-goog-api-key`. Verify candidates,
`finishReason`, and `usageMetadata`.

Apply one evidence-backed shape correction, at most one safe pre-response
transport retry, and no automatic model or protocol hopping.
