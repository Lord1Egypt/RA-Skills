# Media

A post shows the workspace's files by id. Store a file first, wait until
its `status` is `ready`, then name its id in a part's `media`.

## From a public address

Peal fetches the file once, from its own servers, and stores it. It
answers the file, `uploaded` while it is checked, then `ready`:

```sh
curl -X POST "$PEAL_URL/api/v1/media/import" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"url":"https://example.com/cover.png","altText":"The spring catalogue cover"}'
```

Only public HTTPS addresses work; `import_failed` says why one did not
(`reason`: `refused`, `unreachable` or `tooLarge`).

## From a local file

1. Declare it, with its content type and exact size in bytes. The answer
   holds the file (`pending`) and `upload.requests`: one signed request,
   or one per part for a large file, each with its `byteSize`.

```sh
curl -X POST "$PEAL_URL/api/v1/media" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"contentType":"image/png","byteSize":48213,"fileName":"cover.png","altText":"The spring catalogue cover"}'
```

2. Send the bytes to each signed request as it is: its `method` (`PUT`), its
   `url` and every header of its `headers`, the part's bytes as the body.
   The address is the bucket's, not Peal's, and needs no API key. Send the
   requests before their `expiresAt`; `GET /api/v1/media/<media-id>/upload`
   signs fresh ones while the file is `pending`.
3. Complete it. Peal checks that the bucket holds the declared size and
   type, then probes the file. Safe to send again.

```sh
curl -X POST "$PEAL_URL/api/v1/media/<media-id>/complete" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

4. Read it until its `status` is `ready`, or `rejected` (`rejection` says
   why, and the file is gone).

```sh
curl "$PEAL_URL/api/v1/media/<media-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY"
```

An upload not completed by `upload.completeBy` expires (`upload_expired`):
declare the file again. A type Peal does not store is
`unsupported_media_type`, a file too large for its kind `media_too_large`,
and a workspace without room `storage_full`.

## Describe or delete one

The description is the text platforms show people who cannot see the file
(2,000 characters at most; empty text clears it). A post can also give its
own, for that post only, in a part's `altTexts`.

```sh
curl -X PATCH "$PEAL_URL/api/v1/media/<media-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY" \
  --json '{"altText":"The spring catalogue cover, a fern on a blue background"}'
```

Deleting removes the file and its bytes, and is refused (`media_in_use`)
while a post scheduled or publishing shows it; drafts that show it lose
it. Only when the user asks:

```sh
curl -X DELETE "$PEAL_URL/api/v1/media/<media-id>" \
  -H "Authorization: Bearer $PEAL_API_KEY" \
  -H "Idempotency-Key: $IDEMPOTENCY"
```

## Over MCP

The MCP tools read files (`media_List_ask`, `media_Details_get`) and
describe them (`media_DescribeAsset_send`). Uploading and deleting are not
tools: use the HTTP API, or ask the person to add the file in the web app.
