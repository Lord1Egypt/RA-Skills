# Ads

The ads routes create and change campaigns in the customers' real ad accounts, and those campaigns spend the customers' money. Treat every write as a financial operation.

Integrations: `facebook_ads` (Meta), `google_adwords` (Google Ads, Demand Gen and Performance Max campaigns) and `tiktok_ads` (TikTok, Traffic, Reach and Video views campaigns). Every customer route takes the key, the customer token and the connection in `?customer_integration={uuid}`, always in the query.

## Rules

- **Never turn spending on without explicit confirmation from a person** in the product: activating (`status: active`), creating something active or raising a budget. Build that confirmation into the interface; code and automations must not decide it alone.
- **Everything is created paused.** `POST /ads` builds the whole tree, campaign, ad set and ad, using an existing level (`{"id": ...}`) or describing a new one, and applies the requested `status` only in the last step, so a failure midway never leaves anything spending. What was created is undone, and what couldn't be undone comes back in `created`.
- **Validate first.** `POST /ads/validate` takes the same body as `POST /ads` and checks every level without creating anything. TikTok has no dry run: the check reads the account without writing and answers `integration_dry_run: false`.
- **`Idempotency-Key` is required** on every creation, boost, duplicate and delivery of a file to an ad account, always in the header. A retry with the same key resumes where the operation stopped instead of creating everything again. `409 operation_in_progress` means the same key is still running: wait for `Retry-After`.
- **Vocabulary comes from the API.** `GET /ads/options?integration_slug=facebook_ads` returns the accepted values, level by level. Fields every integration has sit at the top of each level (`name`, `status`, `budget`, `schedule`, `targeting`), and the fields of one integration go in a block named after its slug (`facebook_ads`, `google_adwords`, `tiktok_ads`).
- **Ids.** Every ads route accepts the platform's numeric `id`, which works for any object in the account, or Connect's `uuid`, which works for the objects Connect stores. Responses carry both.
- **Budget level.** The budget lives either on the campaign or on its ad sets. A budget sent to the other level answers `409 budget_level_mismatch`.
- **Videos.** A video still processing answers `409 ads_video_not_ready`: repeat the call with the same key.
- **Platform errors** keep the platform's status, with its code in `integration_error`; when the platform doesn't answer, it is a 502. What an integration doesn't support answers `422 ads_unsupported_operation`.

## Routes

- **Read.** `GET /ads/campaigns`, `GET /ads/adsets` and `GET /ads` read what Connect created or changed (`source=connect`, the default). `source=external` reads the account live, including what was created elsewhere, and `refresh=true` rereads status and issues.
- **Write.** `POST /ads/campaigns`, `POST /ads/adsets`, `POST /ads` and `POST /ads/boost`, which promotes an existing post. `PATCH` and `DELETE` on `/ads/campaigns/{id}`, `/ads/adsets/{id}` and `/ads/{id}`; deleting a campaign takes its ad sets and ads with it. Duplicates are created paused: `POST /ads/campaigns/{id}/duplicate`, `POST /ads/adsets/{id}/duplicate` and `POST /ads/{id}/duplicate`.
- **Discover.** `GET /ads/targeting/search` turns a term into the ids that `targeting` expects. On Meta: `GET /ads/facebook_ads/pages`, `GET /ads/facebook_ads/instagram-accounts`, `GET /ads/facebook_ads/posts`, `GET /ads/facebook_ads/pixels`, `GET /ads/facebook_ads/custom-conversions` and `GET /ads/audiences`. On Google: `GET /ads/google_adwords/conversion-actions`. On TikTok: `GET /ads/tiktok_ads/identities`.
- **Creatives.** Upload the file with the media routes (see [posts-media.md](posts-media.md)), deliver it to the ad account with `POST /ads/facebook_ads/media`, `POST /ads/google_adwords/media` or `POST /ads/tiktok_ads/media`, and store the returned reference yourself. A video is usable once `GET /ads/facebook_ads/videos/{id}` (or the `google_adwords` and `tiktok_ads` equivalents) reports it ready.
- **Overview of all customers**, with the key only: `GET /merchants/ads/campaigns`, `GET /merchants/ads/adsets` and `GET /merchants/ads`.
