# twitch-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**22 endpoints across 1 platform group(s).**

## Twitch (22)

### `twitch_category_banner`

- **HTTP:** `GET /twitch/category-banner`
- **What:** Get a Twitch category's directory banner data. Returns the category directory banner: id, slug, name, display name, box art and cover URLs, description, current viewers and followers counts and the first live streams exactly as Twitch sends it (operation `Directory_DirectoryBanner`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown category slug is a 404.
- **Params:** `game` (string, **required**) — Twitch category slug (the lowercase URL slug, e.g. just-chatting)

### `twitch_category_directory`

- **HTTP:** `GET /twitch/category-directory`
- **What:** Get a Twitch category's directory identity. Returns the category directory root identity: id, name, display name and slug exactly as Twitch sends it (operation `DirectoryRoot_Directory`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown category slug is a 404.
- **Params:** `game` (string, **required**) — Twitch category slug (the lowercase URL slug, e.g. just-chatting)

### `twitch_channel`

- **HTTP:** `GET /twitch/channel`
- **What:** Get a Twitch channel's profile and live status. Returns a Twitch channel's profile (partner status, team, last broadcast title) plus its current live status (started time and game/category, when live).
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. caedrel for twitch.tv/caedrel)

### `twitch_channel_about`

- **HTTP:** `GET /twitch/channel-about`
- **What:** Get a Twitch channel's About tab data. Returns a Twitch channel's About tab payload exactly as Twitch sends it: the description (bio), display name, primary colour, profile image, follower total, partner and affiliate roles, channel id, last broadcast, primary team, social links, schedule and the latest videos. The payload is kept verbatim in data, so every field Twitch returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_badges`

- **HTTP:** `GET /twitch/channel-badges`
- **What:** List a Twitch channel's chat badge sets. Returns the channel's chat badge sets (global and channel badges with their image URLs and titles) as the chat list reads them; the payload is about 40 KB exactly as Twitch sends it (operation `ChatList_Badges`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_collaborators`

- **HTTP:** `GET /twitch/channel-collaborators`
- **What:** Get a Twitch channel's collaboration list. Returns the channel's collaboration (shared-stream) list: the channel id and `collaboration`, null when the channel has none. The login is resolved to the numeric user id first exactly as Twitch sends it (operation `CollaboratorListQuery`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_drops`

- **HTTP:** `GET /twitch/channel-drops`
- **What:** List the drop campaigns of a Twitch channel. Returns the drop campaigns tied to the channel (`channelDropCampaigns`, null when none are running). The login is resolved to the numeric user id first exactly as Twitch sends it (operation `ChannelDropsCampaigns`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_goals`

- **HTTP:** `GET /twitch/channel-goals`
- **What:** List a Twitch channel's active goals. Returns the channel's active goals (follower, subscriber and similar goals with progress), as the edges list the site reads; a channel with no goal returns an empty edges list exactly as Twitch sends it (operation `ActiveGoals`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_guests`

- **HTTP:** `GET /twitch/channel-guests`
- **What:** Get a Twitch channel's guest-star session. Returns the channel's guest-star session call (`guestStarSessionCall`, null when no session is running). The login is resolved to the numeric user id first exactly as Twitch sends it (operation `GuestListQuery`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_home_carousel`

- **HTTP:** `GET /twitch/channel-home-carousel`
- **What:** Get a Twitch channel's home page carousel data. Returns the channel home page's offline carousel payload: the user id, login, display name, description and the channel's `home` card and social media links exactly as Twitch sends it (operation `HomeOfflineCarousel`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_leaderboards`

- **HTTP:** `GET /twitch/channel-leaderboards`
- **What:** Get a Twitch channel's weekly supporter leaderboards. Returns the channel's weekly leaderboards (bits and gifted subs, the top 10 items with rank context 2) with the time period, seconds remaining and each leaderboard id; the leaderboards are null for a channel that has none. The login is resolved to the numeric user id first exactly as Twitch sends it (operation `ChannelLeaderboards`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_panels`

- **HTTP:** `GET /twitch/channel-panels`
- **What:** List a Twitch channel's info panels. Returns the info panels shown under a Twitch channel's stream exactly as Twitch sends them: each panel has its id, type, title, image URL, link URL, description (markdown) and alt text, plus the channel's cheer info. count is the number of panels; a channel with none returns an empty list. The login is resolved to the numeric user id first. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_shell`

- **HTTP:** `GET /twitch/channel-shell`
- **What:** Get a Twitch channel's page header data. Returns the channel page header: id, login, display name, primary colour, profile image, banner image, current stream (null when offline), roles and the channel's own settings exactly as Twitch sends it (operation `ChannelShell`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_channel_support_buttons`

- **HTTP:** `GET /twitch/channel-support-buttons`
- **What:** Get a Twitch channel's support button state. Returns the channel's support-button state (subscribe, gift and bits entry points) for an anonymous visitor: the user id, display name and the viewer-relative `self` edge, which is null when logged out exactly as Twitch sends it (operation `ChannelSupportButtons`); the payload is kept verbatim in data, so every field the selection returns is preserved. An unknown login is a 404.
- **Params:** `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. xqc for twitch.tv/xqc)

### `twitch_clips`

- **HTTP:** `GET /twitch/clips`
- **What:** Get a Twitch channel's clips. Returns a Twitch channel's clips for a window (last 7 days by default; filter selects last_day, last_week, last_month or all_time), most-viewed first: title, view count, duration, curator, the game it was recorded under, and in each clip's extras every other key Twitch returns (slug, embed URL, language, broadcaster, assets, comment counts, flags). The response extras carry the page info. Twitch rejects a paging cursor from an anonymous reader, so one page of up to 100 clips is the most a call returns.
- **Params:** `filter` (string, optional) — Clip window: last_day, last_week (default), last_month or all_time; `limit` (integer, optional) — Number of clips to return (default 20, max 100); `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. caedrel for twitch.tv/caedrel)

### `twitch_schedule`

- **HTTP:** `GET /twitch/schedule`
- **What:** Get a Twitch channel's broadcast schedule. Returns a Twitch channel's upcoming broadcast schedule -- planned segments with title, start/end time, and game/category -- starting today. A channel with no schedule configured returns an empty segments list, not an error.
- **Params:** `channel` (string, **required**) — Twitch channel login (the lowercase URL slug); `weeks` (integer, optional) — Number of weeks ahead to return, starting today (default 1, max 4)

### `twitch_search`

- **HTTP:** `GET /twitch/search`
- **What:** Search Twitch channels and games/categories. Returns mixed category and channel matches for a query -- live channels include current viewer count and stream title. Sourced from Twitch's own search-typeahead surface (a capped suggestion list, not a fully paginated results page).
- **Params:** `limit` (integer, optional) — Number of results to return (default 10, max 30); `query` (string, **required**) — Search text (category/game name or channel name)

### `twitch_streams`

- **HTTP:** `GET /twitch/streams`
- **What:** Get the top live streams for a Twitch game/category. Returns the top currently-live streams for a Twitch game/category, ranked by viewer count: title, viewer count, broadcaster, and tags.
- **Params:** `game` (string, **required**) — Twitch game/category slug (the lowercase URL slug from twitch.tv/directory/category/{slug}); `limit` (integer, optional) — Number of streams to return (default 20, max 100)

### `twitch_team`

- **HTTP:** `GET /twitch/team`
- **What:** Get a Twitch team's roster. Returns a Twitch team's full member roster, with live status and viewer count for whoever is currently live, plus team-level metadata (banner, logo, description, owner).
- **Params:** `team` (string, **required**) — Twitch team slug (the lowercase URL slug from twitch.tv/team/{slug})

### `twitch_top_games`

- **HTTP:** `GET /twitch/top-games`
- **What:** Get Twitch's top games/categories. Returns the top games/categories site-wide, ranked by total current viewers across all live streams under each one.
- **Params:** `limit` (integer, optional) — Number of games to return (default 20, max 100)

### `twitch_videos`

- **HTTP:** `GET /twitch/videos`
- **What:** Get a Twitch channel's videos (VODs). Returns a Twitch channel's past-broadcast videos (VODs), ranked by view count: title, view count, length, publish date, and the game it was recorded under.
- **Params:** `limit` (integer, optional) — Number of videos to return (default 20, max 100); `login` (string, **required**) — Twitch channel login (the lowercase URL slug, e.g. lck for twitch.tv/lck)

### `twitch_vod_comments`

- **HTTP:** `GET /twitch/vod-comments`
- **What:** Get a Twitch VOD's chat replay. Returns one page of a Twitch VOD's chat replay (past-broadcast chat messages), starting at a given point in the video's timeline. Paginate forward by re-requesting with the last returned comment's offset_seconds.
- **Params:** `offset` (integer, optional) — Start the page from this point in the VOD's timeline, in seconds (default 0); `video` (string, **required**) — Twitch VOD/video id (the numeric id from twitch.tv/videos/{id})
