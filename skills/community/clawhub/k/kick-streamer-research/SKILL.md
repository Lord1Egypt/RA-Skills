---
name: kick-streamer-research
description: Discover Kick channels and compare timestamped live status, category presence, recent VOD metadata, and a bounded sample of public clips through Crawlora. Use for channel discovery or a small content snapshot, not for viewer analytics, outreach, or growth and revenue forecasts.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Kick streamer research

Build a concise, source-linked snapshot of Kick channels or categories. Crawlora
returns public channel and content metadata; it does not provide chat history,
viewer identities, or playable livestream or video URLs.

## Platform limits

- Kick's [Terms of Service](https://kick.com/terms-of-service) restricts
  automated access and commercial solicitation. This skill does not grant
  permission or change those terms. Use only the documented Crawlora service,
  within applicable authorization; never crawl Kick pages directly or use
  these results to solicit creators.
- Several Kick responses include an `extras` object. It can contain account
  identifiers, clip creators, or tokenized playback URLs. Do not call
  `/kick/channel`, `/kick/channel-videos`, or any clip/video detail or list route
  as a raw MCP tool. Use the bundled helper and pipe it through `jq` projections
  that keep only the documented fields needed for the answer. Use the helper
  with a projection for every Kick request, including the directory routes that
  do not return `extras`, so the result stays intentionally small.
- Do not retrieve, reproduce, or infer chat messages, viewer identities, clip
  creators, or playable media. Channel handles and URLs may be included only to
  identify the public source.

## Find a channel or live category

1. If the user gives a Kick URL, take its channel slug from the URL. Otherwise
   use `kick_search_channels` with the user's query. Search results may include
   similarly named channels; show the returned candidates and ask which one if
   the intended channel is unclear. `live=true` narrows this search to channels
   that are live at retrieval time.
2. Use `/kick/channel` through the helper with a `jq` projection for a selected
   channel's public profile and current live state. `followers` is a profile
   count; `live.viewers` is a concurrent count observed during this request.
   Keep them separate and timestamp both.
3. To browse live streams in a category, resolve the category through
   `kick_search_categories` or `kick_subcategories`, then use the returned
   numeric `id` as `category_id` in `kick_livestreams`. The subcategory directory
   is capped at 20 pages of at most 32 entries; use category search for items
   beyond that browse window. Keep the category and language filters fixed
   across comparisons.
4. `kick_livestreams` returns a ranked, paginated sample (at most 100 per
   request). Continue only as far as the requested sample needs. A page or its
   viewer subtotal is not the whole platform or category.

## Review a channel's recent output

- `kick_channel_videos` gives a fixed recent window of past broadcasts with
  titles, start times, duration, views, language, and categories. It has no
  pagination; state that coverage is limited to the returned window.
- `kick_channel_clips` returns 20 clips per page, newest first. Use the returned
  cursor for another page only when needed. Clip views, likes, duration, and
  category describe those clips, not the channel's total audience or typical
  content quality.
- For discovery across the site, `kick_clips` can rank a bounded clip sample by
  date or views within a selected time window (`day`, `week`, `month`, or
  `all`). Use `kick_category_clips` for a category's newest clips, or
  `kick_clip` / `kick_video` to resolve one returned public ID.

## Compare and report

- Record the retrieval time, exact channel/category, language, requested limits,
  page count, and returned sample size. Preserve Kick URLs for the channels,
  clips, or videos discussed.
- Keep followers, live viewers, past-broadcast views, clip views, and clip likes
  as separate measures. A live viewer count is a momentary snapshot; it does
  not establish unique audience, retention, or growth.
- Compare live channels only from the same or closely timed requests with the
  same category, language, sort, and sample limit. Do not add page counts or
  viewers from mismatched filters.
- A small clip or VOD sample is illustrative. Do not infer future performance,
  income, sponsorship value, demographic composition, or best times to stream.
- Kick's public pages can include mature content. Note `mature` where returned
  and keep the result within the user's stated scope.

## Examples

```sh
scripts/crawlora.sh /kick/search-channels query="xQc" limit=10 \
  | jq '.data | {channels: [.channels[] | {slug, followers, live, verified, url}]}'
scripts/crawlora.sh /kick/channel slug=xqc \
  | jq '.data | {slug, url, followers, verified, recent_categories: [.recent_categories[]? | {name, slug}], live: (if .live then {title: .live.title, viewers: .live.viewers, started_at: .live.started_at, language: .live.language, categories: [.live.categories[]? | {name, slug}]} else null end)}'
scripts/crawlora.sh /kick/search-categories query="Just Chatting" limit=10 \
  | jq '.data | {categories: [.categories[] | {id, name, slug, viewers, url}]}'
scripts/crawlora.sh /kick/livestreams category_id=15 language=en limit=20 \
  | jq '.data | {sort, livestreams: [.livestreams[] | {title, viewers, started_at, language, category: {name: .category.name, slug: .category.slug}, channel: {slug: .channel.slug, url: .channel.url}}], next_cursor}'
scripts/crawlora.sh /kick/channel-videos slug=xqc \
  | jq '.data | {slug, videos: [.videos[] | {title, started_at, duration_ms, views, language, categories, url}]}'
scripts/crawlora.sh /kick/channel-clips slug=xqc \
  | jq '.data | {slug, clips: [.clips[] | {id, title, url, views, duration_seconds, created_at, mature, category: {name: .category.name, slug: .category.slug}, channel: {slug: .channel.slug, url: .channel.url}}], next_cursor}'
```

Use the bundled helper with `jq` projections for Kick requests. Do not call raw
Kick tools whose responses can include `extras`, and do not print an unfiltered
response.
