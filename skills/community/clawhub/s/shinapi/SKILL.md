---
name: shinapi
description: "Use for facts about Japan, or anything Japanese sources cover, that may be newer than your training, whatever language the user asks in. Searches Japanese web pages and returns their URLs, each with a short excerpt. Write the query in Japanese."
metadata:
  openclaw:
    requires:
      env:
        - SHINAPI_KEY
      bins:
        - curl
    primaryEnv: SHINAPI_KEY
    homepage: https://docs.shinapi.com
---

# ShinAPI

Search Japanese web pages. Write the query in Japanese whatever language the user asks in.

## Ask

Every search takes a key, sent as `Authorization: Bearer $SHINAPI_KEY`, and costs $0.001.
A search that answers with an error costs nothing.

As an MCP tool: `japanese_web_search` at `https://api.shinapi.com/mcp`, over Streamable HTTP, with the same header.

Over HTTP:

```sh
curl https://api.shinapi.com/v1/search \
  -H "Authorization: Bearer $SHINAPI_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": "最新の消費者物価指数"}'
```

## Request

| Field | Type | Required | What it is |
| --- | --- | --- | --- |
| `query` | `string` | yes | Search query in Japanese. Translate the user's question; keep names such as NISA or iPhone as written. |
| `max_results` | `integer` | no | The most results to return, one a document. |
| `include_domains` | `string[]` | no | Sites to search alone, each a host such as nta.go.jp: only pages of that host or of a host under it are returned. A suffix many sites share, such as go.jp or co.jp, names no one site and is refused. Where a site holds more passages than one search reads of it, the search says it is incomplete. |
| `exclude_domains` | `string[]` | no | Sites to leave out, each a host such as example.co.jp: no page of that host or of a host under it is returned. |
| `include_text` | `string[]` | no | Exact phrases to find: only passages whose title, heading or text holds every one, word for word, are returned, whatever its width or case. A phrase is a whole word, or two or more Japanese characters in a row. The excerpt may show another part of the passage. Where a phrase is in more passages than one search reads, the search says it is incomplete. |
| `exclude_text` | `string[]` | no | Phrases to leave out: no passage whose title or text holds one is returned, whatever its width or case. |
| `start_date` | `string` | no | The first day to search, as YYYY-MM-DD: only pages published on it or later are returned. Many pages give no date, and are left out. |
| `end_date` | `string` | no | The last day to search, as YYYY-MM-DD: only pages published on it or earlier are returned. Many pages give no date, and are left out. |

A query holds at most 512 characters.
`max_results` is 8 when left out and at most 32.
A passage left out by `exclude_domains` or `exclude_text` is passed over for the next, so a search may return fewer.
With `include_domains`, a search reads the passages of the sites named alone, and returns no result where they hold nothing on it.
Give `start_date` or `end_date` only where the user asks about a time: many pages give no date, and are left out.

## Response

| Field | Type | Required | What it is |
| --- | --- | --- | --- |
| `results` | `object[]` | yes | One result a document, the best first, or none where nothing answers the query. |
| `hint` | `"ask_in_japanese" \| null` | yes | How to ask again where the search found nothing and can tell why, or null. ask_in_japanese: the query is a sentence in another language, and only pages written in Japanese are indexed: ask again in Japanese. |
| `incomplete` | `boolean` | yes | True when a part of the index was not read, so a result may be missing: it did not answer in time, and asking again may find it, or a site or phrase named is in more passages than one search reads. |
| `request_id` | `string` | yes | This request's id. Name it when you write to us about a search. |

## A result

| Field | Type | Required | What it is |
| --- | --- | --- | --- |
| `title` | `string` | yes | The document's title. |
| `url` | `string (uri)` | yes | Where the publisher serves the document. |
| `publisher` | `string` | yes | Who published it, as the publisher names its own site, or its host where it does not. |
| `published_date` | `string (date) \| null` | yes | The date the publisher gives the document, or null when it gives none. |
| `author` | `string \| null` | yes | Who wrote the document, as the publisher names them, or null when it names no one. |
| `image` | `string (uri) \| null` | yes | The image the publisher shows the document by, or null when it gives none. |
| `favicon` | `string (uri) \| null` | yes | The icon of the publisher's site, or null where it was not read. |
| `score` | `number \| null` | yes | How far the passage content is taken from answers the question, from 0 to 1, or null where it was not scored. |
| `content` | `string` | yes | A short excerpt of the page, as published, in Markdown, where it answers best: at most 256 characters. |

## Errors

| Field | Type | Required | What it is |
| --- | --- | --- | --- |
| `error` | `string` | yes | What went wrong, in English. |
| `code` | `"invalid_request" \| "unauthorized" \| "payment_required" \| "forbidden" \| "rate_limited" \| "not_found" \| "internal" \| "unavailable"` | yes | The same fact as a fixed word a program can branch on. |
| `request_id` | `string` | yes | This request's id. Name it when you write to us about a search. |

| Status | `code` | When |
| --- | --- | --- |
| 400 | `invalid_request` | The body is not JSON, a field is missing or out of range, or what is asked cannot be done. The error says which. |
| 401 | `unauthorized` | The key is missing, unknown, revoked or past its expiry. |
| 402 | `payment_required` | The workspace's balance is spent, or the workspace or the key has spent its cap for the month. Top up or raise the cap in the console. |
| 403 | `forbidden` | The workspace is suspended, or keeps no data and asks for a monitor. |
| 429 | `rate_limited` | Too many searches at once. Retry-After says how many seconds to wait. |
| 404 | `not_found` | The path is not served, or the workspace has no monitor or run of that id. |
| 500 | `internal` | The search failed on our side. |
| 503 | `unavailable` | No part of the index could be reached. Ask again. |

## Gotchas

- Only pages written in Japanese are indexed: write the query in Japanese whatever language the user asks in,
  keep a name such as NISA or iPhone as it is written, and answer the user in their own language.
- The order of `results` is the ranking. A `score` is null where no model read the passage, and says how
  far a passage reads like an answer, not that it is one.
- ShinAPI writes no answer of its own: every `content` is a short excerpt of the publisher's page.

## Resources

- Docs: https://docs.shinapi.com
- OpenAPI: https://docs.shinapi.com/openapi.json
- llms.txt: https://docs.shinapi.com/llms.txt
