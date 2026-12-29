---
name: search
description: Searches online videos - TikTok by keyword (latest, most liked, by country and period) or by account; YouTube's own results for a query (recent uploads, Shorts, long videos, by country), a channel; Snapchat (topics, trending, places, profiles); and YouTube for the videos and the exact passage that match a request, including videos for or against a claim or a post on X/Twitter. Use when the user asks to search or find videos, asks what is trending or viral on TikTok about a topic, wants the latest YouTube videos or a channel's, asks what is on Snapchat or trending there in a country, wants a place's latest snaps or a Snapchat profile, wants a video where someone says or explains something, or wants video sources for a statement. Called as /search tiktok <keywords>, /search youtube <request> or /search snapchat <request>. For a table of what the videos say (products, prices, claims, opinions), use the video-dataset skill instead; for live broadcasts, the tiktok-live and youtube-live skills.
compatibility: Needs a VidNavigator API key, and either the VidNavigator MCP server or Node.js 18+ with network access to api.vidnavigator.com.
metadata:
  author: VidNavigator
  version: "1.11.2"
  openclaw:
    primaryEnv: VIDNAVIGATOR_API_KEY
    requires:
      bins:
        - node
    envVars:
      - name: VIDNAVIGATOR_API_KEY
        required: true
        description: VidNavigator API key (starts with vna_), created at https://vidnavigator.com/studio/api. The bundled CLI also reads it from ~/.config/vidnavigator/api_key and sends it only to api.vidnavigator.com.
      - name: VIDNAVIGATOR_MCP_URL
        required: false
        description: Another VidNavigator MCP endpoint for the bundled CLI, https on a vidnavigator.com host or localhost for testing; any other address is refused. The CLI calls the REST API on the same host. Defaults to https://api.vidnavigator.com/mcp/.
    emoji: "🎬"
    homepage: https://github.com/vidnavigator/skills
---

# Search videos

Usage: `/search tiktok <keywords>`, `/search youtube <what to find>` or `/search snapchat <what to find>`. The source can also come from the request itself:

| The request | Source |
|---|---|
| Starts with `tiktok`, or names TikTok, a hashtag, a TikTok account, a trend or what is viral | [TikTok](#tiktok) |
| Starts with `youtube`, names YouTube or a YouTube channel, or asks for a video where someone says, explains or shows something, or for videos for or against a statement | [YouTube](#youtube) |
| Starts with `snapchat`, or names Snapchat, a Spotlight, a Snapchat creator or a place's snaps | [Snapchat](#snapchat) |
| A link to a post on X/Twitter to check | [A post on X/Twitter](#a-post-on-xtwitter) |

When the request names no source and fits both, search YouTube for something said or explained and TikTok for what is popular, and say which one you searched. The TikTok LIVE rooms broadcasting right now are the `tiktok-live` skill, and the YouTube lives the `youtube-live` skill.

## Calling VidNavigator

Each step names a VidNavigator tool and its arguments. Call it in whichever way this session offers:

- **MCP tools.** If tools such as `search_tiktok` are in your tool list (their names may carry a prefix, for example `mcp__vidnavigator__search_tiktok`), call them directly. A tool that starts a background task returns a `task_id` and a `task_type`: call `get_task_status` with both until `task_status` is `completed` or `failed`. That call waits for the task, so make it again whenever it still answers `processing`. TikTok results come 50 per page: pass `pagination.next_cursor` as `cursor` for the next page. The YouTube and Snapchat tools answer at once, without a task.
- **The bundled CLI.** Otherwise run the script that sits beside this file, where `SKILL_DIR` is the directory containing this SKILL.md:

  ```bash
  node "$SKILL_DIR/scripts/vn.mjs" search_tiktok query="creatine gummies" sort_by=most_liked published_within=this_week max_results=20 --out tiktok.json
  node "$SKILL_DIR/scripts/vn.mjs" search_youtube query="street food" upload_date=week type=videos max_results=50 --out youtube-list.json
  node "$SKILL_DIR/scripts/vn.mjs" get_youtube_channel_videos channel="https://www.youtube.com/@FRANCE24" sort=popular max_results=100 --out channel.json
  node "$SKILL_DIR/scripts/vn.mjs" search_snapchat query="street food" country=gb --out snapchat.json
  node "$SKILL_DIR/scripts/vn.mjs" get_snapchat_trending_videos country=us max_results=50 --out snap-trending.json
  node "$SKILL_DIR/scripts/vn.mjs" search_videos query="how mRNA vaccines work" purpose=explain max_results=5 --out youtube.json
  ```

  Same tools, same arguments, written `key=value`. Quote a value that holds spaces, `&` or `?`. A value that starts with `@` is read from a file, except a `channel` or a `username`. A list such as `features` is written with commas: `features=hd,subtitles`. The CLI waits for background tasks and gathers every page of a TikTok search; a YouTube list or the Snapchat trending feed comes a page at a time. `--out FILE` writes the full result to a file and prints what it holds: use it, then read the file. It needs Node.js 18+ and the user's API key. When it reports that no key was found, give the user its instructions and stop. `node "$SKILL_DIR/scripts/vn.mjs" help <tool>` lists a tool's arguments.

## TikTok

### By keyword: `search_tiktok`

Write `query` the way a TikTok user types it: 1 to 4 keywords or a hashtag word, not a sentence. For a non-English-speaking country, search in that country's language.

Always set `max_results` to what the request needs (20 for a quick look, 100 for an analysis). Then pick the filters from the request, and nothing more:

| The user asks for | Set |
|---|---|
| The latest videos, "since Monday", "last 2 hours" | `after_datetime` only (`YYYY-MM-DD` or an ISO datetime with timezone). Leave `sort_by` and `published_within` unset. |
| Popular or viral videos | `sort_by=most_liked`, or a floor with `min_likes` / `min_views` |
| Popular over a period | `sort_by=most_liked` with `published_within`: `past_24_hours`, `this_week`, `this_month`, `last_3_months` or `last_6_months` |
| A topic, with no time or popularity angle | the query alone |
| A market | `country`: two letters, about 130 countries, default `ca`. `us` is not available. |

Do not combine `published_within` with `after_datetime`. Leave `parallel_search_slices` alone unless the user needs more than about 120 videos.

Each result has `url`, `description`, `hashtags`, `published_at`, `duration`, `author` (`unique_id`, `nickname`), `stats` (`views`, `likes`, `comments`, `shares`, `collects`) and `music`.

### One account: `get_tiktok_profile_videos`

Pass `profile_url` (`https://www.tiktok.com/@username`) and bound the run with `max_posts`, and with `after_datetime` for a period. `min_likes` and `max_likes` filter by popularity. Each video has `url`, `description`, `published_at`, `duration`, `views`, `likes`, `comments` and `reposts`.

### Answer

- Give a table: link, creator, date, views, likes, and the first words of the caption. Keep TikTok's numbers as they are.
- State the query, the country and the period you searched, and how many videos came back. A search can return few or no videos: say so instead of widening it silently.
- Counts are what TikTok showed at the time of the search.
- A caption is what the creator typed under the video, not what is said in it. For anything about the content of the videos (what they claim, recommend, review or explain), read the videos: `get_video_transcript` for one or two (the `watch` skill), the `video-dataset` skill for a table. Never fill a column about a video's content from its caption.

## Snapchat

Seven tools, without AI, that answer at once. Snapchat's content is its Spotlight videos (short public videos), public profiles and places.

| The user wants | Tool |
|---|---|
| What is on Snapchat about a topic: Spotlight videos, profiles, places and hashtags that match | `search_snapchat` with `query` |
| The videos on a hashtag's page | `get_snapchat_hashtag_videos` with `hashtag` |
| The videos on a topic's page (a team, an event, a subject) | `get_snapchat_topic_videos` with `topic` |
| What Snapchat recommends in a country now | `get_snapchat_trending_videos` |
| The latest public snaps at a place (a city, a district, a landmark) | `get_snapchat_place_snaps` with `place` |
| A creator's or a public figure's profile, Spotlights, story and highlights | `get_snapchat_profile` with `username` |
| One Spotlight's details | `get_snapchat_video` with `url` |

- **Start with `search_snapchat`** for "what is on Snapchat about X": `query` is what a user types in Snapchat's search, `country` is two letters (`fr` by default; `us`, `gb`...) and sets whose results you get. It returns about 20 videos, with `profiles`, `places` and `related_hashtags`. It has one page and no next one: word the query differently for more. Then follow the leads: a place's `id` to `get_snapchat_place_snaps`, a username to `get_snapchat_profile`, a hashtag to `get_snapchat_hashtag_videos`.
- **A hashtag or a topic.** Snapchat has a page for some hashtags and topics only. `hashtag_not_found` or `topic_not_found` is not charged: search the same words with `search_snapchat`. A hashtag or topic answer carries related topics: pass one to `get_snapchat_topic_videos` to go further. `topic` takes words, its slug (`real-madrid`) or its link.
- **Trending.** `get_snapchat_trending_videos` takes `country` (`us` by default) and `max_results` (1 to 100, 20 by default). Pass `next_cursor` as `cursor` for the next videos; it is `null` at the end of the feed, after about 1,000 videos. The feed gives no duration or keywords: `get_snapchat_video` gives them for one video.
- **A place.** `place` is a name (the first place Snapchat finds; the others come back in `other_places`), the link of its page or its id. Expect 20 to 30 snaps of the last hours for a big city, older ones for a quiet place, none in some regions. The answer gives the position of the place, not of each snap. `place_not_found` is not charged.
- **A profile.** `username` takes the name, `@name` or the profile's link. Add `include_snaps=true` only when the user wants the story and highlights themselves: they then come with the address of each image and video. `profile_not_found` is not charged.
- **One Spotlight.** `url` is a Spotlight link (or a share link that leads to one). The answer has the title, the creator's caption, the date, the length, the counts and the creator.

A Spotlight has `url`, `title`, `caption`, `creator` and `creator_name`, `hashtags`, and, when Snapchat gives them, `published_at`, `views`, `likes`, `comments`, `shares` and `duration` (a trending feed leaves some out: `get_snapchat_video` has them for one video). A place's snap has `url`, `published_at` and the creator, and `is_spotlight`.

### Answer, for Snapchat

- Give a table: link, creator, date when there is one, views, and the first words of the caption. Keep Snapchat's numbers as they are.
- State the query, hashtag, place or profile, the country, and how many videos came back. A search can return few or none: say so instead of widening it silently.
- A title or a caption is what the creator wrote, not what is said in the video. To hear what a Spotlight says, call `transcribe_video` with its link (the `watch` skill); for a table of what many say, the `video-dataset` skill. Add `include_speakers=true` when the answer depends on who says what: each segment then carries `speaker`, a label (`A`, `B`...) that tells the voices apart and does not name a person. With `speakers_error`, only the labels are missing.

## YouTube

Three tools, for three kinds of request:

| The user wants | Tool |
|---|---|
| What YouTube shows for a query: the latest uploads, Shorts or long videos, videos with subtitles, in a given country. A plain, fast list: the videos are not read | `search_youtube` |
| The videos of one channel: the latest, the most viewed or the oldest | `get_youtube_channel_videos` |
| The video, and the passage in it, where something is said or explained; videos for or against a claim | `search_videos`: the same search as `search_youtube`, then VidNavigator reads each video found and ranks them by what they say |

### YouTube's own results: `search_youtube`

The results YouTube gives for a query, as YouTube lists them. Nothing is read or ranked by content, so it is fast and costs little.

- `query`: the keywords, as a YouTube user types them.
- `max_results`: 1 to 100 (20 by default). For more, pass the `next_cursor` of the answer as `cursor`; it is `null` when YouTube has no more. YouTube may return a video again on a later page: drop the repeats by `id`.
- Then the filters the request asks for, and nothing more:

| The user asks for | Set |
|---|---|
| Recent videos: "this week", "today", "in the last hour" | `upload_date`: `hour`, `today`, `week`, `month` or `year` |
| The most viewed | `focus=popularity` (`relevance`, YouTube's own order, by default) |
| No Shorts, or Shorts only | `type=videos` or `type=shorts` (`all` by default: YouTube mixes them). `include_shorts=false` also leaves Shorts out |
| Short or long videos | `length`: `short` (under 3 minutes), `medium` (3 to 20 minutes) or `long` (over 20 minutes) |
| Videos with subtitles, in HD or 4K, under Creative Commons | `features`, for example `subtitles`, `hd`, `4k` or `creative_commons`: a video must have them all |
| A market | `country`: two letters, `us` by default. YouTube ranks its results for that country |

Each result has `id`, `title`, `url`, `channel`, `channel_url`, `duration` (seconds), `views`, `published_text`, `published_at`, `description` (the excerpt YouTube shows) and the flags `is_short`, `is_live` and `is_upcoming`. `views` is rounded above 1,000, as YouTube shows it. `published_text` is the age YouTube writes, in English and relative to now (`3 days ago`), and `published_at` the date and time worked out from it (off by up to one unit of that age); for the exact date of one video, call `get_video_transcript` with `metadata_only=true`. A Short found by a search has no `duration` and no `channel`.

### One channel: `get_youtube_channel_videos`

- `channel`: the channel's link (`https://www.youtube.com/@FRANCE24`), its `@handle` or its `UC...` ID.
- `sort`: `latest` (newest first, the default), `popular` (most viewed first) or `oldest`.
- `max_results`: 1 to 300 (30 by default). For more, pass `next_cursor` as `cursor`.

The answer holds the channel (`title`, `handle`, `subscriber_count` and `video_count`, rounded as YouTube shows them) and its videos, with the fields of a `search_youtube` result except `description`. Only the channel's Videos tab is listed: not its Shorts, nor the recordings of its lives. A channel that does not exist returns `channel_not_found`: report it as it is.

### Answer, for the two lists

- Give a table: link, channel, views, age, length. Keep YouTube's numbers as they are, and say that views are rounded.
- State the query or the channel, the filters and the country, and how many videos came back. A list can be short or empty: say so instead of widening it silently.
- A title or an excerpt is not what is said in a video. For anything about their content, read the videos: `get_video_transcript` for one or two (the `watch` skill), the `video-dataset` skill for a table.

### By content: `search_videos`

`search_videos` runs the search of `search_youtube`, with the same filters and the same pages, then reads the transcript of each video found and ranks them. Every result comes back with the fields of a `search_youtube` result, plus a summary and the timestamp of the passage that best matches the request.

1. **Write the query** as the thing to find, in plain words: `Neil deGrasse Tyson explains gravity`, `what is said about the 2008 bailout`. At least 3 characters.
2. **Call `search_videos`** with `query` and:
   - `max_results`: always set it. Each video found is read and analysed, so this is what the search costs. 5 is enough for "find me a video", 10 to 15 for a survey of what exists.
   - `purpose`: `support` or `oppose` for videos that argue for or against the query taken as a claim; `explain`, `example` or `illustrate` for teaching material; leave it out otherwise.
   - `focus`: `relevance` by default (the best matches first), `popularity` for the most viewed among the videos that answer.
   - The filters of `search_youtube` when the request asks for them: `upload_date` for a period (`hour`, `today`, `week`, `month`, `year`), `length` for short or long videos (`short` under 3 minutes, `medium` 3 to 20 minutes, `long` over 20 minutes), `type`, `features`, `country`.
   - For more videos, call it again with the answer's `next_cursor` as `cursor`: the next page is read and ranked too.
3. **Read the results.** Each one has `title`, `url`, `channel`, `published_date` (the exact day), `duration`, `views`, `likes`, `relevance_score`, `transcript_summary`, `timestamp` (seconds), `relevant_text` (the passage at that timestamp) and `query_relevance` (why it matches).
4. **Answer with the moment.** Give the title, the channel, the date, one line on why it matches, and a link that opens at the passage: `https://youtu.be/VIDEO_ID?t=SECONDS`. Quote `relevant_text` when the user asked for what was said.

A search that returns nothing useful is an answer: say so, and offer one other wording. Do not run searches in a loop. To go deeper into one result, read its full transcript (the `watch` skill).

## A post on X/Twitter

1. Call `get_tweet_statement` with `tweet_id`: the digits at the end of the post's link. It reads the post, the post it quotes and its attached video or images, and returns `final_statement` (the claim, in one piece) with `detailed_analysis`, `topics`, `entities`, `claim_type` and `tone`. It runs as a background task (`task_type` `tweet_statement`). Add `include_scenes=true` when the claim may be in what the video shows rather than in what is said (a caption, a chart, a screenshot, a video without speech): it reads the scenes of the post's video and of the quoted post's video too, and adds a charge by the length of the videos watched.
2. Show the user the claim as you understood it.
3. Call `search_videos` twice with `final_statement` as the `query`: once with `purpose=support`, once with `purpose=oppose`, each with a small `max_results`.
4. Report what each side says, with the linked moments. You report what the videos say: do not turn it into a verdict on the claim, and say when one side returned nothing.

## Credits

A TikTok search is billed per 30 videos returned, at least 1 per search and 1 per 5 TikTok pages read (videos the filters drop are not billed), and a profile by the page: `max_results`, `max_posts` and a date bound are what keep a run small. A YouTube list (`search_youtube`, `get_youtube_channel_videos`) is billed the same way: per 30 videos returned, at least 1 per call and 1 per 5 YouTube pages read. A YouTube search by content (`search_videos`) is the most expensive call here: it is billed as the list of `search_youtube`, plus each video it reads, plus one analysis, so keep `max_results` low and tell the user before running more than two searches for one question. A Snapchat call (`search_snapchat`, the hashtag, topic, place and trending tools, `get_snapchat_profile`) is billed per 30 videos or snaps returned, at least 1 per call, and a trending call also 1 per 5 Snapchat pages read; a hashtag, topic, place or profile that does not exist is not charged. Checking a task is free.
