# What a workspace saves to write posts with

Queues, tags, signatures and social account sets belong to the workspace.
Read them before naming one: never guess an id or a name. Each list answers
`{"items": [...]}`; a name is the workspace's only one of its kind,
whatever its case (`name_in_use`), and a workspace keeps a limited number
of each (`limit_reached`, with `maximum`). Change or remove one only when
the user asks: the others' posts use them too.

## Queues

A queue is a timetable: times of the week (`day`, `time` on the queue's
time zone's clock) for some social accounts. A post whose schedule
has `type` `nextSlot` and the queue's `queueId` takes its next free time; one
time holds one post (`held`).

```sh
curl "$PEAL_URL/api/v1/queues" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/queues/<queue-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X POST "$PEAL_URL/api/v1/queues" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"name":"Weekday mornings","week":[{"day":"monday","time":"09:00"},{"day":"thursday","time":"09:00"}],"timeZone":"Europe/Paris","socialAccountIds":["<social-account-id>"]}'
```

`PUT /api/v1/queues/<queue-id>` replaces a queue with the same body, and
`DELETE` removes it. A queue with no free time within a year refuses a post
(`queue_has_no_room`); a time another post holds is `slot_taken`.

## Tags

A tag files posts under a name and a colour (`gray`, `red`, `orange`,
`amber`, `green`, `teal`, `blue`, `purple`, `pink`). Tags say nothing to the
platforms.

```sh
curl "$PEAL_URL/api/v1/tags" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X POST "$PEAL_URL/api/v1/tags" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"name":"Spring launch","colour":"green"}'
```

A post takes 10 tags at most, with `PUT /api/v1/posts/<post-id>/tags`
([http.md](http.md)).

## Signatures

A signature is text to end posts with, for the whole workspace
(`{"type":"workspace"}`), one platform or one social account. It becomes
text of the post, counted against each platform's limits.

```sh
curl "$PEAL_URL/api/v1/signatures" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl -X POST "$PEAL_URL/api/v1/signatures" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"name":"Shop link","text":"Shop the catalogue at example.com","scope":{"type":"workspace"}}'
```

Over HTTP, add a signature's text to the last part yourself. The command
line's `peal publishing create-post` and `send-post` take
`--default-signatures`, which signs the post with the workspace's default
signatures.

## Social account sets

A set names 1 to 50 social accounts, with the options posts take on some of
them. Read one, then name its `socialAccountIds` as the post's targets,
with its options; a social account that is no longer connected is left
out, and the user is told.

```sh
curl "$PEAL_URL/api/v1/social-account-sets" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/social-account-sets/<social-account-set-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

## Options and lookups

A target's `options` hold what only its platform knows: a video's title, a
board, a privacy. Each platform's rules check them when the post gets a
time. Set an option only when the user chose it. What an option refers to
(a Pinterest board, a YouTube playlist or category, a LinkedIn page's
organization) is read from the social account's lookups:

```sh
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>/lookups" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/social-accounts/<social-account-id>/lookups/youtubePlaylists" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

A TikTok post shows the creator's settings first, as TikTok asks:
`GET /api/v1/social-accounts/<social-account-id>/tiktok-creator`.

## On the command line

A few of these have a command and no HTTP operation yet. Each takes
`--command-id` as its idempotency key:

```sh
peal publishing reshuffle-queue --command-id "$IDEMPOTENCY" --queue-id <queue-id>
peal publishing set-defaults --command-id "$IDEMPOTENCY" --workspace-id <workspace-id> --social-account-id <social-account-id> --options '{"platform":"youtube","privacy":"unlisted"}'
peal publishing clear-defaults --command-id "$IDEMPOTENCY" --workspace-id <workspace-id> --social-account-id <social-account-id>
```

`reshuffle-queue` moves a queue's waiting posts onto its times once its week
changed, and answers how many moved: only when the user asks.
`set-defaults` keeps the options new posts take on a social account when
they ask for its defaults; the options are tagged by `platform`, and the
platform's rules say which fields it takes.

## Left to the web app

Recurring posts and posts made from a feed have no HTTP operation, command
or tool: a person sets them up in the web app.
