---
name: booth6
description: Place real phone calls on behalf of the user with Booth6. Dial businesses, clinics, restaurants, and phone menus, talk in Hebrew, English, and other languages, ask the user or your agent mid-call when a decision is needed, and return a transcript plus a structured JSON outcome.
homepage: https://booth6.dev
mcp: https://booth6.dev/mcp
---

# Booth6: real phone calls for AI agents

Booth6 gives an AI agent a phone. The agent sends a phone number and a goal. Booth6 dials, gets through phone menus, waits on hold, talks to the person who answers, pauses to ask your agent when an unplanned choice comes up, and returns the result as JSON with the transcript.

Use this skill when the user asks you to call someone, book or move an appointment, check opening hours or availability, ask a business a question, or get through a phone menu.

- Website and signup: https://booth6.dev
- Remote MCP endpoint: `https://booth6.dev/mcp` (Streamable HTTP, JSON-RPC 2.0)
- REST API base: `https://booth6.dev/api/v1`
- Agent reference: https://booth6.dev/llms.txt

## 1. Get an API key

1. Sign up free at https://booth6.dev/#/signup. Verify your phone number to get $1.00 of free credit. No credit card.
2. Open the dashboard at https://booth6.dev/#/dashboard and create an API key.
3. Keep the key secret. Store it as the environment variable `BOOTH6_API_KEY`. Never paste it into a public file, repository, or chat that others can read.

Every request authenticates with the header:

```
Authorization: Bearer <BOOTH6_API_KEY>
```

## 2. Connect over MCP (recommended)

MCP client config (Cursor, Claude Desktop, Windsurf, and other clients that accept a remote URL):

```json
{
  "mcpServers": {
    "booth6": {
      "url": "https://booth6.dev/mcp",
      "headers": {
        "Authorization": "Bearer ${BOOTH6_API_KEY}"
      }
    }
  }
}
```

Claude Code:

```bash
claude mcp add --transport http booth6 https://booth6.dev/mcp \
  --header "Authorization: Bearer $BOOTH6_API_KEY"
```

If your client cannot send custom headers to a remote server, use the REST API below.

### MCP tools

| Tool | Purpose | Arguments |
| --- | --- | --- |
| `place_call` | Dial a number with a goal | `to` (E.164, required), `goal` (required), `context`, `mode` (`"hybrid"` default or `"autonomous"`), `language` (e.g. `"he"`, `"en"`, `"de"`), `max_duration_sec`, `caller_id`, `callee_name`, `callee_gender` (`"female"` or `"male"`), `requires_identification`, `identification`, `save_transcript` |
| `get_call` | Status, live transcript, pending `agent_question`, structured `outcome`, cost, billing | `call_id` |
| `list_calls` | Recent calls | `limit` (default 20) |
| `respond_to_call` | Answer a `waiting_for_agent` question so the call resumes | `call_id`, `answer` |
| `hangup_call` | End an active call now | `call_id` |
| `get_balance` | Balance, reserved balance, remaining minutes, `topup_url` | none |
| `verify_my_number` | Verify the user's own phone number. Follow the returned `method`: with `call`, Booth6 calls once and the user keys in the 6-digit `code`; with `text`, the user texts the `code` from that phone to `text_to` | `phone` (E.164, required) |
| `caller_id_status` | Check a verification and see which number calls go out from | `verification_id` |
| `set_caller_id_preference` | Choose the default: the user's own number or a Booth6 number | `pref` (`"user"` or `"anonymous"`, required) |
| `remove_my_number` | Remove a verified or confirmed number | `phone` |

## 3. Place a call

Example with the REST API:

```bash
curl -X POST https://booth6.dev/api/v1/calls \
  -H "Authorization: Bearer $BOOTH6_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "+9723XXXXXXX",
    "goal": "Ask whether they have a table for 4 on Thursday at 20:00, and book it if available.",
    "language": "he",
    "mode": "hybrid"
  }'
```

Replace the placeholder with the real destination in E.164 format (country code first, e.g. `+972...`, `+44...`, `+49...`).

Write a clear `goal`: what to find out or arrange, and what is acceptable. Put constraints, the name to give, and fallback rules in `context`.

- `mode: "hybrid"` (default): the call pauses and asks your agent when a decision is needed.
- `mode: "autonomous"`: the voice agent handles the call end to end.
- If you know who will answer, pass `callee_name`. If you know how to address them, pass `callee_gender` as `"female"` or `"male"`, so the agent uses the right wording from the first sentence in languages such as Hebrew. Leave both out if unknown.

## 4. Follow the call and read the transcript

Poll `get_call` (MCP) or `GET /api/v1/calls/:id` (REST) every few seconds.

```bash
curl https://booth6.dev/api/v1/calls/CALL_ID \
  -H "Authorization: Bearer $BOOTH6_API_KEY"
```

Statuses you will see: `dialing`, `speaking`, `on_hold`, `waiting_for_agent`, `completed`, `failed`.

When `status` is `waiting_for_agent`, read `agent_question.question`, decide from the goal or ask the user, then answer:

```bash
curl -X POST https://booth6.dev/api/v1/calls/CALL_ID/respond \
  -H "Authorization: Bearer $BOOTH6_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"answer": "Yes, 20:30 works."}'
```

When the call ends, report to the user: the outcome and key facts (confirmation, time, price), the transcript highlights, duration, and cost.

### REST endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/calls` | Start a call |
| GET | `/api/v1/calls` | List recent calls |
| GET | `/api/v1/calls/:id` | Status, transcript, pending question, outcome, billing |
| POST | `/api/v1/calls/:id/respond` | Answer a `waiting_for_agent` question (`{"answer": "..."}`) |
| POST | `/api/v1/calls/:id/hangup` | Hang up an active call |
| GET | `/api/v1/balance` | Balance, reserved credit, remaining minutes, billing |

## 5. Caller ID, identification, and privacy

- Calls go out from the user's own number by default, so people know who is calling. The user verifies it once, at signup, while connecting Booth6 to Claude, or in chat with `verify_my_number`: follow the returned `method` (`call`: read them the 6-digit `code` and ask them to answer the call and key it in; `text`: ask them to text the `code` to `text_to`, and calls then go out from a Booth6 number), then check `caller_id_status`.
- Pass `caller_id: "booth6"` to use a Booth6 number for one call, or `set_caller_id_preference` with `"anonymous"` for every call.
- If the service may ask for identification (health fund, insurer, bank, carrier), set `requires_identification: true` and pass only the details the user gave for this call in `identification`. If a one-time code is sent to the user mid-call, the call pauses with `waiting_for_agent`; get the code from the user and send it with `respond_to_call`.
- Pass `save_transcript: false` to delete the transcript, outcome, and goal after the final result is returned.
- Only call numbers the user asked you to call. Do not use Booth6 for spam, robocalls, or calls the recipient did not agree to receive where the law requires consent.

## 6. Pricing

Pay as you go. No monthly subscription.

| | Price | Included |
| --- | --- | --- |
| Free trial | $0 to start | $1.00 credit when you verify your phone |
| Credit packs | $10, $25, or $50, one time | Prepaid calling credit. Credits never expire. |

Rates: $0.45/min talk, $0.25/min while on hold. Calls are billed per whole minute, talk and hold counted separately. Top up at https://booth6.dev/#billing.

## 7. Handle billing responses

Every call tool and `get_balance` returns a `billing` object:

```json
{
  "balance_usd": 1.0,
  "available_usd": 1.0,
  "remaining_minutes_il_eu": 2,
  "low_balance": false,
  "topup_url": "https://booth6.dev/#billing"
}
```

- If `billing.low_balance` is `true`, tell the user how many minutes remain and share `billing.topup_url`.
- If `place_call` fails with `insufficient_balance`, do not retry. Tell the user the balance and point them to https://booth6.dev/#billing.
- If `place_call` fails with `concurrent_call_limit`, wait for the active call to finish.

## Setup guides

- Claude Code: https://booth6.dev/setup/claude-code
- Cursor: https://booth6.dev/setup/cursor
- ChatGPT and other MCP clients: https://booth6.dev/setup/chatgpt
- OpenClaw and autonomous agents: https://booth6.dev/setup/openclaw
