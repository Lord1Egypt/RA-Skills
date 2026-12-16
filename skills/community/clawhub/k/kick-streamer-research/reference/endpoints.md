# kick-streamer-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**11 endpoints across 1 platform group(s).**

## Kick (11)

### `kick_category_clips`

- **HTTP:** `GET /kick/category-clips`
- **What:** List the newest clips in a Kick category. Returns one page of 20 clips made in a Kick (kick.com) game or activity category, newest first: id, title, kick.com link, thumbnail, views, likes, duration in seconds, creation time, mature flag, category, the channel it came from, with a cursor for the next page. slug is a category slug from kick-subcategories such as just-chatting; a top-level category such as games has no clip page and returns not found. Only public data is read and no playable media is returned.
- **Params:** `cursor` (string, optional) — Previous response's next_cursor; omit for the newest page; `slug` (string, **required**) — Category slug from kick-subcategories or kick-search-categories, lowercase; a kick.com/category URL is also accepted

### `kick_channel`

- **HTTP:** `GET /kick/channel`
- **What:** Get a Kick channel profile and live state. Returns a Kick (kick.com) channel's public profile and, when it is live, its current broadcast: username, bio, verification and affiliate flags, follower count, linked social handles, profile and banner images, recent categories, and a live object with title, viewers, start time, language, tags and categories (omitted when the channel is offline). slug is the channel slug from its kick.com address, case-insensitive; a full kick.com URL is also accepted. Playable stream URLs are never returned. An unknown channel returns not found.
- **Params:** `slug` (string, **required**) — Channel slug from kick.com/{slug}, case-insensitive; a kick.com URL is also accepted

### `kick_channel_clips`

- **HTTP:** `GET /kick/channel-clips`
- **What:** List a Kick channel's clips. Returns one page of 20 clips from a Kick channel, newest first: id, title, kick.com link, thumbnail, views, likes, duration in seconds, creation time, mature flag, category, the viewer who made the clip and the channel. Page onward by passing the previous response's next_cursor as cursor; next_cursor is empty on the last page. Playable clip URLs are never returned. An unknown channel returns not found.
- **Params:** `cursor` (string, optional) — Previous response's next_cursor; omit for the newest page; `slug` (string, **required**) — Channel slug from kick.com/{slug}, case-insensitive; a kick.com URL is also accepted

### `kick_channel_videos`

- **HTTP:** `GET /kick/channel-videos`
- **What:** List a Kick channel's recent past broadcasts. Returns a Kick channel's recent past broadcasts (VODs), newest first: id, uuid, legacy_uuid, title, start and end time, expiry, duration in milliseconds, views, language, mature flag, tags, categories, thumbnail and the kick.com video link. uuid is the id kick-video accepts; Kick replaced its video ids on 2026-12-01, and legacy_uuid holds the older one. Kick returns a fixed window of recent videos with no paging, so this call takes only the channel slug. Other upstream fields, including stream sources, are in extras. An unknown channel returns not found.
- **Params:** `slug` (string, **required**) — Channel slug from kick.com/{slug}, case-insensitive; a kick.com URL is also accepted

### `kick_clip`

- **HTTP:** `GET /kick/clip`
- **What:** Get one Kick clip. Returns one Kick clip by id: title, kick.com link, thumbnail, views, duration, creation time, the moment it starts inside the source broadcast, mature flag, category and channel. id is a clip id such as clip_01M5SKVA6GGAAAT5YPJ7J43WE4, from the id field of kick-channel-clips or kick-clips. A malformed id returns a 400 and an unknown clip returns not found. Playable clip URLs are never returned.
- **Params:** `id` (string, **required**) — Clip id from kick-clips' or kick-channel-clips' own clips[].id field

### `kick_clips`

- **HTTP:** `GET /kick/clips`
- **What:** List Kick's site-wide clips. Returns one page of 20 clips from across all of Kick, either newest first (sort=date, the default) or ranked by views inside a time window (sort=views with time=day, week, month or all). Each clip has its id, title, kick.com link, thumbnail, views, duration, category and channel. Page onward by passing the previous response's next_cursor as cursor. Playable clip URLs are never returned. Use kick-channel-clips for one channel's clips.
- **Params:** `cursor` (string, optional) — Previous response's next_cursor; omit for the first page; `sort` (string, optional) — Ordering: date is newest first (default), views ranks by views inside the time window; `time` (string, optional) — Window that views ranks within; omit for Kick's default window

### `kick_livestreams`

- **HTTP:** `GET /kick/livestreams`
- **What:** List live broadcasts on Kick. Returns one page of Kick's live-stream directory: title, viewer count, start time, language, mature flag, tags, category, thumbnail and the channel for each live broadcast. sort is viewer_count_desc (the default, most viewers first) or featured. language filters to one stream language by code (kick-languages lists the languages Kick shows in its own picker; the directory accepts a wider range of codes than that list, and an unrecognized code returns a 400), and category_id filters to one category by the numeric id from kick-subcategories or kick-search-categories. limit is 1 to 100 (default 24). Page onward by passing the previous response's next_cursor as after; next_cursor is empty on the last page.
- **Params:** `after` (string, optional) — Previous response's next_cursor; omit for the first page; `category_id` (integer, optional) — Category id from kick-subcategories' or kick-search-categories' own id field; `language` (string, optional) — Stream language code such as en, ja, es, pt-BR, optionally with a region (2 to 3 letters, then an optional 2 to 4 letter region); see kick-languages for the codes Kick lists; `limit` (integer, optional) — Page size, 1 to 100; defaults to 24; `sort` (string, optional) — Ordering: viewer_count_desc is most viewers first (default), featured is Kick's featured order

### `kick_search_categories`

- **HTTP:** `GET /kick/search-categories`
- **What:** Search Kick categories. Searches Kick's game and activity categories by name and returns each match's id, name, slug, tags, mature flag, current viewers, thumbnail and kick.com link. query is required and at most 100 characters; limit is 1 to 100 (default 10). Use this to find categories outside the first pages that kick-subcategories can reach. A search with no matches returns an empty list.
- **Params:** `limit` (integer, optional) — Maximum results, 1 to 100; defaults to 10; `query` (string, **required**) — Category name to search for, up to 100 characters

### `kick_search_channels`

- **HTTP:** `GET /kick/search-channels`
- **What:** Search Kick channels. Searches Kick channels by name and returns each match's id, slug, username, follower count, live flag, verification and kick.com link, most relevant first. query is required and at most 100 characters. live=true restricts to channels that are broadcasting now. limit is 1 to 100 (default 10). A search with no matches returns an empty list.
- **Params:** `limit` (integer, optional) — Maximum results, 1 to 100; defaults to 10; `live` (boolean, optional) — Only channels live now; `query` (string, **required**) — Channel name to search for, up to 100 characters

### `kick_subcategories`

- **HTTP:** `GET /kick/subcategories`
- **What:** List Kick's game and activity categories. Returns one page of Kick's game and activity categories (Just Chatting, Grand Theft Auto V, ...) ordered by current viewers: id, name, slug, parent category, tags, viewers, mature flag, banner and kick.com link. category restricts to one top-level category by slug from kick-categories (a parent Kick adds later is accepted too). page is 1 to 20 and limit is 1 to 32 (default 24) because Kick silently caps both; total is the size of the whole catalog (over 18,000) while reachable is how many entries these limits can reach, so use kick-search-categories to find a category outside the first pages.
- **Params:** `category` (string, optional) — Top-level category slug from kick-categories; a parent Kick adds later is also accepted once it appears there; `limit` (integer, optional) — Page size, 1 to 32; defaults to 24; `page` (integer, optional) — Page number, 1 to 20; defaults to 1

### `kick_video`

- **HTTP:** `GET /kick/video`
- **What:** Get a Kick video by its uuid. Returns one Kick (kick.com) past broadcast looked up by its video uuid, without needing the channel: uuid, title, start and end time, expiry, duration in milliseconds, the viewer count Kick reports, status, language, mature flag, live flag, categories, thumbnail, the owning channel and the kick.com video link. Views, the numeric id, legacy_uuid and tags are included when the broadcast is in the channel's recent list. id is the uuid from kick-channel-videos, or a kick.com video URL. Ids issued before 2026-12-01 no longer resolve. Only public data is read; other upstream fields are in extras. An unknown video returns not found.
- **Params:** `id` (string, **required**) — Video uuid (36 characters) from kick-channel-videos, or a kick.com video URL
