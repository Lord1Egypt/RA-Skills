# Analytics, usage, short links and audit logs

What went out and how it did. Read [SKILL.md](../SKILL.md) first: its
rules apply here unchanged. Each workspace stands alone: nothing gives a
figure across a person's workspaces.

## Analytics

The HTTP API has no analytics yet: read them on the command line, or with
the MCP tools named `analytics_*_ask`. Days are UTC days (`2026-11-01`),
both ends included, 366 at most. A count a platform does not give is null,
never zero.

```sh
peal analytics summary --from 2026-11-01 --to 2026-11-30
peal analytics comparison --from 2026-11-01 --to 2026-11-30
peal analytics posts --from 2026-11-01 --to 2026-11-30 --take 100
peal analytics post-snapshots --target-id <target-id>
peal analytics social-account-snapshots --social-account-id <social-account-id> --from 2026-11-01 --to 2026-11-30
peal analytics days --from 2026-11-01 --to 2026-11-30
peal analytics engagement --from 2026-11-01 --to 2026-11-30
peal analytics best-times --social-account-id <social-account-id> --days 90 --time-zone Europe/Paris
peal analytics counted-platforms
```

- `summary` sums each social account's posts published in the range;
  `comparison` puts it beside the range of as many days just before. Where
  `previousKept` is false, a platform no longer keeps that earlier range
  whole: show no change.
- `post-snapshots` reads one post on one social account by its target's id.
- `best-times` says when one social account's posts did best over the last
  30, 90 or 180 days, by weekday and hour in the time zone given. It
  describes the past and predicts nothing; never compare one social
  account's with another's, as platforms count differently.
- `counted-platforms` lists the platforms this server reads counts on: a
  post elsewhere gets none.

## Usage

A month's usage of the customer that pays for the workspace, meter by
meter, what it costs past what the plan includes (US dollar cents), the
bytes its files count and the plan's limits. Needs `billing:read` in the
workspace that pays.

```sh
curl "$PEAL_URL/api/v1/usage?month=2026-11" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

## Short links

Whether the server shortens links and the workspace's default, and each
link's clicks by UTC day, from `from` to `to` (92 days at most, the last
30 by default). Clicks from automated readers and prefetches are not
counted, so a figure is approximate. Reading clicks needs `analytics:read`.

```sh
curl "$PEAL_URL/api/v1/links/status" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/links?postId=<post-id>&from=2026-11-01&to=2026-11-30" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/links/<code>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

Setting the workspace's default for new posts (`organization:update`,
owners and admins) reaches only posts made after it, and only when the user
asks:

```sh
curl -X PUT "$PEAL_URL/api/v1/links/settings" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"byDefault":true}'
```

## Audit logs

Every command a member or a key sent through the API, the command line or
MCP: who sent it, through which surface, the action
(`<domain>.<command>`, such as `shortLinks.chooseDefault`), what it acted
on and how it ended. Reads are not kept. Kept 90 days. Needs
`audit-logs:read`, which owners hold.

```sh
curl "$PEAL_URL/api/v1/audit-logs?limit=20" \
  -H "Authorization: Bearer $PEAL_API_KEY"
curl "$PEAL_URL/api/v1/audit-logs?action=shortLinks.chooseDefault" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

`actor` keeps what one member (their user id) or one API key (its id) did.
