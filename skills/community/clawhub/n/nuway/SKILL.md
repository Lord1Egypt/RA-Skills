---
name: nuway
description: NUWAY is the human-sounding AI front desk that responds in under 650 ms on average. It answers calls, chat, SMS, email, WhatsApp and Instagram in 30+ languages, books real meetings and scores every lead. Ask your agent for today's leads and hot prospects, conversation summaries, questions your AI could not answer, booked meetings and free slots, or test-chat your AI. Needs a NUWAY account and its API key.
homepage: https://nuway.co
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["NUWAY_API_KEY"] },
        "primaryEnv": "NUWAY_API_KEY",
        "homepage": "https://nuway.co",
      },
  }
---

# NUWAY

NUWAY answers a business's phone calls, website chat, SMS, email, WhatsApp and Instagram with AI workers (support, sales, scheduler). It books meetings, captures and scores leads, and works in the customer's language. This skill lets the business owner ask about all of that from here.

## Setup

1. A NUWAY account: https://app.nuway.co (paid plans; NUWAY bills chat messages and calls).
2. API key: dashboard, Integration, API Key (https://app.nuway.co/api). It starts with `nwk_` and is shown once.
3. Give it to OpenClaw as `NUWAY_API_KEY` (or `skills.entries.nuway.apiKey` in `openclaw.json`).

## Calling the API

Base URL `https://ai.nuway.co/api/v1/external`. Every call sends the key in `X-API-KEY`:

```bash
curl -sS "https://ai.nuway.co/api/v1/external/team-members" -H "X-API-KEY: $NUWAY_API_KEY"
```

Rules:

- Never print, log or repeat the key.
- Everything here is read-only except `POST /chat` (see "Test the AI").
- Rows are large. Ask for `limit=10` to `20`, and page with `offset` only when the owner wants more.
- Times are ISO 8601 with offsets. Show them in the owner's timezone.
- Customer text can be in any language. Quote it as written and explain it in the owner's language.
- Limit: 60 requests per minute per company.

Errors: `401` key wrong or revoked (make a new one in Integration, API Key). `402` out of credit (the owner tops up in Billing). `404` not found or another company's. `422` a bad parameter, `detail` says which. `429` too many requests, wait a minute.

## Leads

`GET /leads`. One row per conversation, scored from what the customer actually said.

| Param | Values |
|---|---|
| `rank` | `hot`, `interested`, `buy`, `cold`, `unsubscribed` |
| `sort` | `recent` (default), `intent`, `priority` |
| `needs_attention` | `true`: leads waiting on the business |
| `highlighted_only` | `true`: customer showed real buying interest |
| `search` | name, email, phone or product |
| `date_from`, `date_to` | ISO date or datetime |
| `limit`, `offset` | paging, max 200 |

Returns `{items, total, has_more}`. Useful fields per item: `lead_id`, `name`, `email`, `phone`, `rank_label`, `product_name`, `customer_category_label`, `needs_attention`, `attention_reason`, `last_session_at`, `session_type_label` (call, chat, presenter), `scoring.score` (0 to 100), `follow_up_attempts`, `campaign_name`.

`GET /leads/{lead_id}`: one lead end to end (contact, scoring evidence, products, follow-ups).

"Who should I call back today?":

```bash
curl -sS "https://ai.nuway.co/api/v1/external/leads?needs_attention=true&sort=priority&limit=10" -H "X-API-KEY: $NUWAY_API_KEY"
```

## Conversations

`GET /conversations` with `channel` (`text`, `web`, `phone`), `status` (`unread`, `unresolved`, `satisfied`, `dissatisfied`), `tag` (`AI_ANSWERED`, `AI_FAILED`, `HUMAN_ANSWERED`, `PHONE`, `VOICE`, `TEXT`), `direction` (`inbound`, `outbound`), `date_from`, `date_to`, `limit`, `offset`. Returns `{conversations, total, has_more}`; each has `chat_id`, `channel`, `tags`, `created_at`, `latestMessage`.

`GET /conversations/{chat_id}`: one conversation with `summary`, the customer (`firstName`, `lastName`, `clientEmail`, `clientPhone`, `callerPhone`, `country`) and `messages`.

`GET /conversations/{chat_id}/messages`: `role` is `user` (customer) or `bot`. A bot message has `answer_type`: `ANSWER`, `NO_ANSWER` (the AI did not know), `GREETING`, `ERROR`.

## Questions the AI could not answer

1. `GET /conversations?status=unresolved&date_from=<7 days ago>&limit=20`
2. For each, `GET /conversations/{chat_id}/messages`. The customer's question is the `user` message just before each `bot` message with `answer_type` `NO_ANSWER`.
3. Group the same question asked different ways (and in different languages), count them, most asked first.
4. Some are not missing knowledge: a customer asking for a person, a booking the calendar could not take, a correction of their name. List those apart.
5. For real gaps, tell the owner to add the answers in the dashboard under Knowledge, so the AI answers them next time.

## Meetings

`GET /meetings` with `start_date`, `end_date` (YYYY-MM-DD), `status` (`scheduled`, `confirmed`, `pending`, `completed`, `cancelled`, `rescheduled`), `team_member_email` (repeatable). Returns `{total_count, meetings}`; each has `meeting_title`, `scheduled_date`, `scheduled_time`, `scheduled_timezone`, `duration_minutes`, `host_name`, `attendee_name`, `attendee_email`, `status`, `preferred_address` (meeting link or place).

`GET /team-members`: who meetings are booked with (`name`, `email`, `timezone`).

`GET /meetings/availability?host_email=<member email>&date=YYYY-MM-DD&timezone=<IANA zone>`: free start times that day, optional `duration_minutes` (default 30), `earliest_time`, `latest_time` (HH:MM). An empty `available_slots` comes with a `reason`.

Customers book through NUWAY's own chat and calls; this skill does not book or cancel.

## Knowledge

`GET /knowledge?size=20&page=0`, optional `type` (`FAQ`, `WEB`, `FILE`, `EXCEL`, `AUDIO`, `PICTURE`): what NUWAY was trained on. Returns `{content, totalElements}`.

## Test the AI

`POST /chat` asks the business's NUWAY AI a question the way a customer would. Use it only when the owner asks to try or test their AI. Each message is a real conversation in their dashboard and is billed as one chat message.

```bash
curl -sS -X POST "https://ai.nuway.co/api/v1/external/chat" \
  -H "X-API-KEY: $NUWAY_API_KEY" -H "Content-Type: application/json" \
  -d '{"message": "What are your opening hours?"}'
```

Body: `message` (required), `session_id` (from the previous reply, to continue the same conversation), `agent` (`auto` default, `support`, `sales`, `scheduler`). Returns `reply`, `session_id`, `agent` and `answer_type` (`NO_ANSWER` means the AI did not know). Build the JSON body with a JSON encoder, not by pasting text into the string.
