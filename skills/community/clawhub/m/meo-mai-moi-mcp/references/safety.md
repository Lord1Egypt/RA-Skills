# Safety and error handling

## Consequential operations

Before writing, identify the exact resource and current state. Do not infer an ID from a name when a discovery tool can resolve it.

For high-impact actions—deleting a pet or record, changing access, sending a message, finalizing placement, changing finance data, or creating/revoking an invitation—read the target immediately before the action. Supply every expected field and version required by the schema. Let Meo reject stale or mismatched state instead of guessing.

Read/preview before an action that can affect another person, long-lived access, health history, finances, or a real-world handover. After a write, verify the reported state through a read tool before summarizing it to the user.

## Structured failures

Use the stable error `code`, `retryable`, and any `upstream_status` in a tool's structured error result. Do not branch on prose alone.

- `authorization_inactive` or upstream `401`: reconnect through OAuth.
- `insufficient_scope`: request only the missing domain scopes unless the user explicitly changes preset; then reauthorize.
- `target_mismatch` or `upstream_conflict`: re-read; the target changed or the agent's assumptions are stale.
- `duplicate_candidate`: inspect the existing candidate and ask whether the user intended a separate record.
- retryable upstream or rate-limit errors: back off and retry later; do not repeat a write with a new idempotency key.

Keep connection failures distinct from tool failures:

- Expired OpenClaw authorization code → start a new login; never reuse the code.
- Failed MCP probe → fix configuration, or start OAuth if it was never completed; do not claim readiness.
- Successful probe → the gateway is reachable, nothing more. It lists tools without a token, so a probe is not proof of sign-in.
- Native Meo tools missing in the current chat → ask for `/new` or `/reset`; do not authorize again.
- `list_pets` (or any tool) returns `Authentication required`, `401`, or a sign-in prompt → OAuth has not completed or the token was rejected; start the client's OAuth action. Readiness means a successful authenticated call, not a passing probe or a visible tool list.

Never paste access tokens, refresh tokens, personal API tokens, invitation URLs/codes, authorization headers, or full personal records into chat, prompts, issues, or logs. The only connection exception is OpenClaw's short-lived, PKCE-bound authorization URL and single-use code (or a private paste of the bare code, `code&state=...` tail, or localhost callback URL) in the same private one-to-one conversation. Parse only the `code`, exchange it immediately, never repeat it, and never use this exception in a group, public channel, issue, screenshot, or durable log.
