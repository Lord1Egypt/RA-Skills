# Media and posts

## Media

Upload a file once, then use its URL in posts and ads. Every media route takes the key and the customer token.

- **Up to 8 MB.** `POST /media` with the file in `multipart/form-data`, field `file`, and an `Idempotency-Key`. 201 returns the media with its `url`. Above the cap it answers `413 media_too_large_for_single_upload`.
- **In parts, up to 1 GB.** `POST /media/uploads` with `file_name` and `size`, and an `Idempotency-Key`, opens the upload and returns `upload` with the part size and count. Send each part with `PUT /media/uploads/{uuid}/parts/{part}`: the raw bytes as `application/octet-stream`, with the exact `Content-Length`, part 1 first and the others in any order. Finish with `POST /media/uploads/{uuid}/complete` before `upload.expires_at`. `GET /media/uploads/{uuid}` says which parts arrived, to resume an interrupted upload.
- **The type comes from the bytes**, not from the name: JPEG, PNG, WebP and GIF up to 30 MB, MP4 and MOV up to 1 GB. A file that isn't what its first bytes declare is refused with `422 media_content_invalid`.
- **30 days.** The `url` is valid until `expires_at`, 30 days after the media is ready, and then the file is deleted. Anyone with the URL can read the file, so only hand it to whoever publishes it.
- **Limits.** Up to 20 open uploads per customer, and a daily volume per account (`429 media_too_many_uploads` or `media_daily_limit`).
- `GET /media` lists the customer's media, and `GET /merchants/media` the media of all customers, with the key only.

## Posts

Posts go to Instagram, Facebook, Threads, LinkedIn, Pinterest, YouTube, TikTok and Google Business Profile. `POST /posts`, with the key, the customer token and an `Idempotency-Key`:

- **Which account.** Either `?customer_integration={uuid}` in the query, or `integration_slug` and `source_name` in the body, never both. The connection is checked before saving: missing, inactive or from another network is refused.
- **The body.** `external_reference` (the post's id in the product) and `format` (`feed`, `reels`, `story`, `shorts` or `photo`) are required. `media` is a list of `type` (`image`, `video` or `document`) and `url`, a public `https` address the network can download, such as the one from the media routes; it is required except for text feed posts on Facebook, Threads, LinkedIn and Google Business Profile. Each network has its own block (`instagram`, `facebook`, `threads`, `linkedin`, `pinterest`, `youtube`, `tiktok`, `google_my_business`), described in the spec.
- **Asynchronous.** It answers 202 with the post in `created`. `status` then moves to `publishing` and ends in `published`, with `permalink`, or `failed`, with `publishing.error`. Follow it through the webhook events `post.published`, `post.partially_published` and `post.failed` (see [webhooks.md](webhooks.md)), or poll `GET /posts/{uuid}` with backoff.
- **No duplicates.** The `Idempotency-Key` makes retries safe. `external_reference` stops the same post from being published twice in the account, even under another key: `409 post_in_progress` or `post_already_published`.
- **Before publishing:**
  - TikTok: `GET /posts/{integration_slug}/creator-info` returns the privacy levels the account allows, and what it turned off (comments, duet, stitch); `GET /posts/tiktok_business/music` lists the music a TikTok Business video can use.
  - Pinterest: `GET /posts/pinterest/boards` lists the boards, `POST /posts/pinterest/boards` creates one, and `GET /posts/pinterest/boards/{board_id}/sections` lists a board's sections.
  - YouTube: `GET /posts/youtube/categories` lists the categories a video accepts.
  - Instagram: `GET /posts/instagram/audios` searches licensed music for a Reel, on `instagram_business` connections only.
- `GET /posts` lists the customer's posts, filtered by `customer_integration`, `external_reference` or `status`. `GET /merchants/posts` lists the posts of all customers, with the key only.
