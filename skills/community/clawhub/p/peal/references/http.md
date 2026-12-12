# Peal over HTTP

Every operation of Peal's public API, with curl. Read [SKILL.md](../SKILL.md)
first: its rules about publishing, idempotency and unconfirmed posts apply
here unchanged.

Every route is under `/api/v1`. The API describes itself, as OpenAPI, at
`/api/v1/openapi.json`; `/api/health` answers when the server is up and
`/api/ready` when its database answers too.

## Set up

```sh
export PEAL_URL=https://app.peal.social
export PEAL_API_KEY=peal_your_key
```

Send the key as a bearer token, on a line of its own. Never print it, and
never put it in a URL. A key acts in its own workspace, so no request needs
to name one; an OAuth token that may act in several names it in the
`Peal-Workspace` header. Send `Idempotency-Key` with every request that
changes something (SKILL.md, "Idempotency"):

```sh
export IDEMPOTENCY="$(uuidgen)"
```

A list answers `{"items": [...], "nextCursor": ...}`: send `nextCursor`
back as `cursor` until it is null, and `limit` for the page's size.

## The workspace

```sh
curl "$PEAL_URL/api/v1/workspace" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/members" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/usage?month=2026-11" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

## Social accounts

List them, read one, name one (`label`, null to take it back), turn one off
and on, and disconnect one:

```sh
curl "$PEAL_URL/api/v1/social-accounts" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X PATCH "$PEAL_URL/api/v1/social-accounts/<social-account-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"label":"Studio, main account"}'
curl -X POST "$PEAL_URL/api/v1/social-accounts/<social-account-id>/disable" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
curl -X POST "$PEAL_URL/api/v1/social-accounts/<social-account-id>/enable" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

Disconnecting deletes the account's token and takes it out of the plan:
only when the user asks.

```sh
curl -X DELETE "$PEAL_URL/api/v1/social-accounts/<social-account-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

What a platform asks of a post (boards, playlists, categories, a LinkedIn
page's organizations, a TikTok creator's settings):

```sh
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>/lookups" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>/lookups/pinterestBoards" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>/tiktok-creator" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

## Connect links

A connect link lets someone without a Peal account connect theirs to the
workspace, for 1 to 720 hours (a week by default). Its answer holds the
address, shown once: it works like a password, so give it only to the
account's owner. Connecting one's own account happens in the web app.

```sh
curl "$PEAL_URL/api/v1/connect-links" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X POST "$PEAL_URL/api/v1/connect-links" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"platforms":["mastodon"]}'
curl "$PEAL_URL/api/v1/connect-links/<connect-link-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X DELETE "$PEAL_URL/api/v1/connect-links/<connect-link-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

## Media

[media.md](media.md) has the whole upload. In short:

```sh
curl "$PEAL_URL/api/v1/media?status=ready" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X POST "$PEAL_URL/api/v1/media/import" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"url":"https://example.com/cover.png","altText":"The spring catalogue cover"}'
curl "$PEAL_URL/api/v1/media/<media-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

## Posts

Create a draft, or a post with its time (`schedule`, SKILL.md):

```sh
curl -X POST "$PEAL_URL/api/v1/posts" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{
    "content": {"parts": [{"text": "Our spring catalogue is out.", "media": ["<media-id>"]}]},
    "targets": [{"socialAccountId": "<social-account-id>"}],
    "schedule": {"type": "at", "at": "2026-11-20T09:00:00Z"}
  }'
```

Read, list, edit a draft, delete:

```sh
curl "$PEAL_URL/api/v1/posts/<post-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/posts?status=finished&limit=50" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X PUT "$PEAL_URL/api/v1/posts/<post-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"content":{"parts":[{"text":"Our spring catalogue is out today."}]},"targets":[{"socialAccountId":"<social-account-id>"}]}'
curl -X DELETE "$PEAL_URL/api/v1/posts/<post-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

Deleting removes the post from Peal only: what is live stays on the
platforms.

Give a time, send now, take back to draft, cancel:

```sh
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/schedule" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"schedule":{"type":"nextSlot","queueId":"<queue-id>"}}'
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/send" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/unschedule" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/cancel" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

A target: take one social account off a post that waits, retry a failed
one, confirm an unconfirmed one:

```sh
curl -X DELETE "$PEAL_URL/api/v1/posts/<post-id>/targets/<target-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/targets/<target-id>/retry" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/targets/<target-id>/confirm" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"found":false}'
```

Live posts (editing, deleting from a platform): [live-posts.md](live-posts.md).

Tags of a post, 10 at most (an empty list takes them all off):

```sh
curl "$PEAL_URL/api/v1/posts/<post-id>/tags" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X PUT "$PEAL_URL/api/v1/posts/<post-id>/tags" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"tagIds":["<tag-id>"]}'
```

## Approvals

Which posts wait for an approval (`never`, `contributorsAndApplications`,
`always`), and the posts waiting:

```sh
curl "$PEAL_URL/api/v1/approval-settings" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/approvals" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

Approving or rejecting (`POST /api/v1/posts/<post-id>/approve` and
`/reject`, with the `requestId` and `subjectHash` of the post's `approval`)
is a person's decision. An API key approves only what a member asked for in
person: never approve on your own.

## Queues, tags, signatures and social account sets

[saved.md](saved.md).

## Short links and audit logs

[analytics.md](analytics.md).

## Errors and limits

Errors share one envelope, `_tag`, `code`, `message`, `requestId`, and
their own fields: SKILL.md, "Errors". Past the rate limit the API answers
429 `rate_limited` with `Retry-After`: wait, then send the same request
once.
