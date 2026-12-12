# Take a live post down, or correct it

Deleting a live post removes it from its platform **for everyone**, every
part of a thread, the last first. It cannot be undone, from Peal or on the
platform. Editing replaces a part's text for everyone at once. Do either
only when the user asked for this very post, and say first which post and
which social accounts it changes.

Both need `post:publish` (or a sign-in that holds `workspace:publish`) and
act on one target, one social account. Whether its platform lets Peal edit
or delete a live post is a social account's abilities, read with the
command line or MCP (`publishing_Abilities_ask`):

```sh
peal publishing abilities --social-account-ids '["<social-account-id>"]'
```

## Delete it from a platform

```sh
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/targets/<target-id>/unpublish" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

The removal runs in the background: read the post until the target has
`removedAt`. A removal that failed may be asked again: it takes up the
parts left. The post stays `published` in Peal: it did go out.

## Correct a part's text

`part` is the part's place in the post, from 0. The text is checked as
scheduling checks it (`content_rejected`).

```sh
curl -X POST "$PEAL_URL/api/v1/posts/<post-id>/targets/<target-id>/edit" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"part":0,"text":"Our spring catalogue is out today."}'
```

The edit also runs in the background: read the post until the target has a
new `editedAt`.

## Refusals

Where it is refused, `not_changeable` says why in `reason`:

| `reason`           | What to do                                                        |
| ------------------ | ----------------------------------------------------------------- |
| `notPublished`     | It is not live on that social account.                            |
| `alreadyRemoved`   | Nothing left to do.                                               |
| `noPlatformId`     | Peal has no id for it there: the user changes it on the platform. |
| `changeInProgress` | Another change of it is under way: read the post, then wait.      |
| `boostRunning`     | A boost shows it: the user stops the boost first.                 |
| `approvalRequired` | The member's posts wait for an approval: an approver edits it.    |

## Leave out the rest of a thread

When the first part of a thread is live and a later part failed or is
unconfirmed, the command line can give up the parts left, so the target
counts as published with the parts that are live. Only when the user asks:

```sh
peal publishing leave-out-rest --command-id "$IDEMPOTENCY" --post-id <post-id> --target-id <target-id>
```
