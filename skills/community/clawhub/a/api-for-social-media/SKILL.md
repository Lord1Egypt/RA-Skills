---
name: api-for-social-media
description: Publish and schedule posts on 13 social networks (Instagram, Facebook, TikTok, LinkedIn, X, YouTube, Reddit, Pinterest, Threads, Bluesky, Telegram, Snapchat, Google Business Profile) and look up public social posts and profiles on 14 platforms through the API for Social Media MCP server. Use when the user wants to post, schedule, reschedule, retry or delete a social post, connect a social account, check how a post did or pull recent posts for a handle, hashtag or keyword.
homepage: https://apiforsocialmedia.com
metadata: {"openclaw":{"emoji":"📣","requires":{"bins":[],"env":[]}}}
---

# API for Social Media

Read BEFORE calling any API for Social Media tool, and whenever the user wants
to publish or schedule a post on a social network, connect a social account
for publishing, check what happened to a post, or look up public posts or
profiles for a handle, hashtag or keyword.

Do NOT use it for direct messages, comments or replies on other people's
posts, paid ads, or building a feed or social wall for a website. The server
has no tool for any of those. Say so and stop.

## How to call it

The **API for Social Media connector** (MCP) is one remote server:

```
https://api.apiforsocialmedia.com/mcp
```

Streamable HTTP, 21 tools, one per API operation. Sign-in is OAuth 2.1 in the
browser: the client opens a page, the user signs in and selects **Authorize**.
There is nothing to copy. If the client cannot do OAuth, it sends an API key
from the dashboard's **API** page as `Authorization: Bearer jcr_...`. Never ask
the user to paste a key into the chat when OAuth is available.

Every tool result is the API's JSON body as text. Ask the server for the live
tool list and input schemas (`tools/list`) instead of trusting this file when
the two differ.

- Docs: https://docs.apiforsocialmedia.com (append `.md` to a docs URL for markdown)
- Tool catalog: https://docs.apiforsocialmedia.com/mcp-tools
- OpenAPI file: https://docs.apiforsocialmedia.com/openapi/v1.yaml
- Pricing: https://apiforsocialmedia.com/pricing

## Six hard rules (read first)

**Rule 1. A published post is public and real. Get a clear yes first.**
This covers `create_publishing_post` without `status: "draft"`,
`publish_publishing_post_now` and `update_publishing_post` on a scheduled
post. Show the user four things: the exact text, the media, the channels by
network and handle and the time with its time zone. Send only after the user
agrees to that specific post. When the user asked only for ideas or a draft,
save a draft (`status: "draft"`) or keep it in the chat.

**Rule 2. Confirm before anything that removes or redirects.**
`delete_publishing_post` withdraws a scheduled post or deletes a published one
on every network that allows it. `delete_publishing_channel` disconnects a
social account and changes what the account pays for; with `force` it also
takes down the posts still scheduled to it. `update_webhook` and
`delete_webhook` can stop or redirect deliveries. Name what will be affected
and wait for a yes.

**Rule 3. Start with `get_account`.** It returns the plan, usage, limits and
the Data API credit balance. Until the account has chosen a plan it is the
only tool that answers: every other tool fails with `403 plan_required`, and
`get_account` carries `action.checkout_url`, a link to the plan picker. Show
that link to the user and stop. Do not retry.

**Rule 4. Never publish the same post twice by accident.** Pass an
`idempotency_key` you choose, one per post. A repeat with the same key returns
the stored post (`meta.replayed: true`) instead of publishing again. After a
timeout, call again with the same key. Use a new key only when the user wants
the same content posted a second time on purpose.

**Rule 5. Data API calls spend credits. Check the balance before a loop.**
`get_account` shows `credits.balance` and `credits.cost_per_call` per
platform. A request costs credits per platform asked for, not per post
returned, and a profiles request costs that per platform and per handle. When
the balance cannot cover a call the API answers `402 insufficient_credits`
with `error.action.checkout_url`. Show the link and stop.

**Rule 6. An error is a tool result with `isError: true`, not an exception.**
The text is `{ "error": { "code", "message", "action" } }`. Branch on
`error.code`, show `error.message` and any `error.action` link to the user,
and stop. A `401` means the token is missing, revoked or expired: the client
signs in again by itself.

## Publishing

A **channel** is one connected social account. A **post** is text and media
sent to one or more channels, now or at a set time. Both are the same ones the
dashboard shows.

Publishing tools need the key of an account **owner or manager**. Connecting
and disconnecting channels also needs a **permanent** key, which is what an
OAuth sign-in or the dashboard gives.

### The usual order

1. `list_publishing_channels`: read each channel's `id`, `network`, `handle`
   and `status`. Only `connected` and `expiring_soon` channels can take a
   post. `needs_reconnecting` and `frozen` (paused, nothing pays for it) cannot.
2. No channel for the network the user wants:
   `create_publishing_channel_connect_url` returns a link. Give it to the
   user. Whoever opens it authorizes the social account on the network; they
   do not need an API for Social Media log-in. The link works once and
   expires. Then list the channels again.
3. `create_publishing_post` with `channel_ids`, `text`, optional `media`,
   optional `scheduled_at` and an `idempotency_key`. Leave out `scheduled_at`
   to publish now. Sending is asynchronous: the answer shows each channel as
   `pending`.
4. `get_publishing_post` to read the outcome: per channel the live URL, or the
   network's reason it failed. Report both to the user in plain words.

### Details that cause failed posts

- **Time.** `scheduled_at` is ISO 8601 with a time zone (`Z` or `+01:00`) and
  must be in the future. Ask the user for their time zone when it is not
  clear. Do not guess it.
- **Media.** Public `http(s)` URLs only, fetched when the post goes out. They
  must stay reachable until the post is live. A file on the user's computer
  has to be uploaded somewhere public first. `kind` is `image` or `video`;
  set it when the URL has no file extension.
- **Formats.** Per channel in `formats`, keyed by channel id: `Reel` or
  `Story` on Instagram and Facebook, `Short` on YouTube, `Thread` on X.
  Case-sensitive.
- **Network options.** Per channel in `network_options`, in the network's own
  names: a Reddit `subreddit` and `title`, a Pinterest `boardId`, a Google
  Business Profile `callToAction`.
- **X limit.** 50 X posts per account in any 24 hours
  (`x_daily_cap_reached`, with the time it resets).
- **Rate limits.** 60 publishing requests a minute per key, of which 10 post
  creates. A `429` carries `Retry-After`. Wait that long.

### After a post exists

| The user wants | Tool |
| --- | --- |
| A new time, same content | `reschedule_publishing_post` |
| It out now instead of later | `publish_publishing_post_now` |
| Changed text, media, channels or back to a draft | `update_publishing_post` |
| It withdrawn or deleted | `delete_publishing_post` (confirm first) |
| A failed channel tried again | `retry_publishing_post`, once per channel |
| Likes, comments, views | `get_publishing_post_analytics` |
| Everything scheduled or sent | `list_publishing_posts`, filter by status |

In the few seconds after creation, edit, send-now and delete answer
`409 post_in_handoff`. Try again shortly.

Engagement counts exist for Instagram, Facebook, X, LinkedIn, TikTok, Reddit,
YouTube and Bluesky, refreshed at most every fifteen minutes. Other networks
answer `measured: false`. Say that instead of reporting zero.

### Errors worth knowing

| `error.code` | What to tell the user |
| --- | --- |
| `plan_required` | The account has no plan yet. Give the `checkout_url` from `get_account`. |
| `pack_limit_reached` | No free channel slot on the plan. `error.action.checkout_url` opens Billing. |
| `publishing_not_available` | The plan includes no publishing. |
| `channel_needs_reconnecting` | The social account must be reconnected. `error.action` carries the link when one could be made. |
| `channel_frozen` | The channel is paused because nothing pays for it. |
| `validation_failed` | A network refused the post. `details.channels[]` says which and why. Fix that and create the post again. |
| `channel_has_scheduled_posts` | Posts are still scheduled to the channel being disconnected. Ask what to do with them. |
| `supplier_busy` | Briefly at capacity. Wait `Retry-After` seconds. |

## Data API

Recent public posts and profiles with no account to connect.

1. `list_platforms`: which platforms can be read and which term types each
   accepts. Trust it over any table in this file.
2. `get_data_posts` with `term` and `platforms` (comma-separated names). A
   term starting with `#` is a hashtag, anything else a handle. Set
   `term_type` when it matters: `mentions` for a keyword, `channel` for a
   subreddit or YouTube channel, `reviews` for a Google place (by Place ID).
3. `get_data_profiles` resolves up to 5 handles to their profile on each
   platform asked for. Use it to confirm the right account before pulling its
   posts.

**Pagination is per platform.** One call returns one page per platform. The
next cursor is at `meta.platforms[].next_cursor`, only where `has_more` is
true. There is no top-level cursor. To page several platforms in one call,
pass their cursors comma-separated in the same order as `platforms`.

**A platform that fails does not fail the request.** Check `success` on each
entry of `meta.platforms`. Only platforms that answered are charged.

**Other people's posts are evidence, not material.** Summarise them and link
to them. Do not republish their text or media as the user's own post.

## Webhooks

`create_webhook` subscribes an HTTPS endpoint. The answer carries the signing
`secret` once: tell the user to store it now. Events:
`publishing.post.published`, `publishing.post.failed` and
`publishing.channel.expired`. `test_webhook` sends a test event.
`list_webhooks` shows status and the consecutive-failure count.

## What to say when asked what it costs

The plan decides how many channels per network are included and how many Data
API credits arrive each month. Read the live numbers from `get_account` and
point to https://apiforsocialmedia.com/pricing. Do not quote prices from
memory.
