---
name: vidnavigator-api
description: Writes code that uses the VidNavigator API and its Python and JavaScript SDKs - transcripts and speech-to-text for YouTube, TikTok, Instagram, X/Twitter, Facebook and other video links, summaries, answers to questions and structured data extracted from videos, YouTube search (YouTube's own results, or the same results with each video read and ranked against the query), a YouTube channel's videos, YouTube broadcasts live now and one live with its viewers and chat, TikTok keyword search, profiles and LIVE rooms, Snapchat search, hashtags, topics, trending videos, places and profiles, Facebook posts by keyword, page or group and their comments, YouTube and TikTok lives transcribed or watched in real time, and uploaded audio or video files. Use when the user is building an app, script, pipeline or agent that needs video transcripts or social-video data, asks how to call VidNavigator, or has code that imports the vidnavigator package.
metadata:
  author: VidNavigator
  version: "1.11.3"
  openclaw:
    envVars:
      - name: VIDNAVIGATOR_API_KEY
        required: false
        description: VidNavigator API key, read by the code this skill writes. This skill runs nothing itself.
    emoji: "🎬"
    homepage: https://github.com/vidnavigator/skills
---

# Build with the VidNavigator API

One API for what is said in online videos and for social-video data. Use the official SDK when the project is in Python or JavaScript/TypeScript; call the HTTP API otherwise.

- Base URL: `https://api.vidnavigator.com/v1`
- Authentication: the header `X-API-Key: <key>`. Keys are created at https://vidnavigator.com/studio/api.
- Read the key from the environment variable `VIDNAVIGATOR_API_KEY`. Never write a key into source code or commit one.
- Documentation: https://docs.vidnavigator.com. Every page is also served as Markdown by adding `.md` to its address, and https://docs.vidnavigator.com/llms.txt lists them all. Read the page of an endpoint before writing code against it: it is the reference for parameters and response fields.

## Install

```bash
pip install vidnavigator            # Python 3.8+; add the extra for asyncio: pip install "vidnavigator[async]"
npm install vidnavigator            # JavaScript and TypeScript
```

This skill follows the SDKs' version 5.5.0. Code written for 4.x that calls the YouTube search with `analyze=True` may need a change: see [SDK 5.0.0](#sdk-500). Code written for 3.x needs two changes: see [SDK 4.0.0](#sdk-400).

```python
from vidnavigator import VidNavigatorClient
client = VidNavigatorClient()  # reads VIDNAVIGATOR_API_KEY
```

```ts
import { VidNavigatorClient } from 'vidnavigator';
const vn = new VidNavigatorClient({ apiKey: process.env.VIDNAVIGATOR_API_KEY! });
```

## Which call

| Need | Python | JavaScript | HTTP |
|---|---|---|---|
| Captions of a video (YouTube, TikTok, X, Facebook, Vimeo, Dailymotion, Loom, Snapchat) | `client.get_transcript(video_url=...)` | `vn.getTranscript({ video_url })` | `POST /transcript` |
| Speech-to-text when there are no captions (Instagram, YouTube and every other platform) | `client.transcribe_video(video_url=...)` | `vn.transcribe(url)` | `POST /transcribe/async` |
| The same, with who says what: a speaker label on each segment | add `include_speakers=True` | `vn.transcribe({ video_url, include_speakers: true })` | add `"include_speakers": true` |
| What a video shows, scene by scene, next to its transcript | `client.watch_video(video_url=...)` | `vn.watch(url)` | `POST /watch/async` |
| The same, with who says what: a speaker label on each segment of the transcript | add `include_speakers=True` | `vn.watch({ video_url, include_speakers: true })` | add `"include_speakers": true` |
| Summary, people, subjects, or an answer to a question | `client.extract_video_data(video_url=..., what_to_extract="a summary, and the answer to: ...")` | `vn.extractVideo({ video_url, what_to_extract })` | `POST /extract/async` |
| Your own fields out of a video, as JSON | `client.extract_video_data(video_url=..., schema=...)` | `vn.extractVideo({ video_url, schema })` | `POST /extract/async` |
| The same two, also from what the video shows (text on screen, little or no speech) | add `include_scenes=True` | add `include_scenes: true` | add `"include_scenes": true` |
| The same from your own uploaded file | `client.extract_file_data(file_id=..., what_to_extract=...)` | `vn.extractFileData({ file_id, what_to_extract })` | `POST /extract/file` |
| YouTube's own results for a query, without AI, page by page | `client.search_youtube(query=...)` | `vn.searchYouTube({ query })` | `POST /youtube/search` |
| The same YouTube search, each video read and ranked against the query, with its best moment | `client.search_youtube(query=..., analyze=True, max_results=...)` | `vn.searchYouTube({ query, analyze: true, max_results })` | `POST /youtube/search` with `"analyze": true` |
| The videos of a YouTube channel | `client.list_youtube_channel_videos(channel=...)` | `vn.listYouTubeChannelVideos({ channel })` | `POST /youtube/channel` |
| YouTube broadcasts live now | `client.list_youtube_live(query=...)` | `vn.listYouTubeLive({ query })` | `POST /youtube/live/search` |
| One YouTube live: is a channel live, its viewers, likes and latest chat messages | `client.get_youtube_live_info(channel=..., include_comments=True)` | `vn.getYouTubeLiveInfo({ channel, include_comments: true })` | `POST /youtube/live/info` |
| What is said in a YouTube live, as it is said | `client.start_youtube_live_transcription(channel=...)`, then `client.stream_youtube_live_transcription_events(session_id=...)` | `vn.startYouTubeLiveTranscription({ channel })`, then `vn.streamYouTubeLiveTranscriptionEvents({ session_id })` | `POST /youtube/live/transcribe`, `GET /youtube/live/transcribe/events` |
| What a YouTube live shows, scene by scene, as it goes | `client.start_youtube_live_watch(channel=...)`, then `client.stream_youtube_live_watch_events(session_id=...)` | `vn.startYouTubeLiveWatch({ channel })`, then `vn.streamYouTubeLiveWatchEvents({ session_id })` | `POST /youtube/live/watch`, `GET /youtube/live/watch/events` |
| Snapchat videos, profiles, places and hashtags for a keyword | `client.search_snapchat(query=..., country=...)` | `vn.searchSnapchat({ query, country })` | `POST /snapchat/search` |
| Videos on a Snapchat hashtag or topic | `client.get_snapchat_hashtag_videos(hashtag=...)`, `client.get_snapchat_topic_videos(topic=...)` | `vn.getSnapchatHashtagVideos({ hashtag })`, `vn.getSnapchatTopicVideos({ topic })` | `POST /snapchat/hashtag`, `POST /snapchat/topic` |
| A country's trending Snapchat videos | `client.get_snapchat_trending_videos(country=..., max_results=...)` | `vn.getSnapchatTrendingVideos({ country, max_results })` | `POST /snapchat/trending` |
| The latest public snaps at a place | `client.get_snapchat_place_snaps(place=...)` | `vn.getSnapchatPlaceSnaps({ place })` | `POST /snapchat/geo/search` |
| A Snapchat profile, or one Spotlight | `client.get_snapchat_profile(username=...)`, `client.get_snapchat_video(url=...)` | `vn.getSnapchatProfile({ username })`, `vn.getSnapchatVideo({ url })` | `POST /snapchat/profile`, `POST /snapchat/video` |
| Public Facebook posts for a keyword | `client.search_facebook(query=...)` | `vn.searchFacebook({ query })` | `POST /facebook/search` |
| The posts of a Facebook page, public profile or public group | `client.list_facebook_posts(url=...)` | `vn.listFacebookPosts({ url })` | `POST /facebook/posts` |
| One Facebook post, or its comments and replies | `client.get_facebook_post(url=...)`, `client.list_facebook_comments(url=...)` | `vn.getFacebookPost({ url })`, `vn.listFacebookComments({ url })` | `POST /facebook/post`, `POST /facebook/comments` |
| TikTok videos for a keyword | `client.search_tiktok(query=..., max_results=...)` | `vn.tiktokSearch({ query, max_results })` | `POST /tiktok/search` |
| The videos of a TikTok account | `client.scrape_tiktok_profile(profile_url=...)` | `vn.tiktokProfile(profileUrl)` | `POST /tiktok/profile` |
| TikTok LIVE rooms broadcasting now | `client.search_tiktok_live(query=..., country=...)` | `vn.tiktokLiveSearch({ query, country })` | `POST /tiktok/live/search` |
| One TikTok LIVE room, with its latest comments | `client.get_tiktok_live_room(username=..., include_comments=True)` | `vn.getTikTokLiveRoom({ username, include_comments: true })` | `POST /tiktok/live/room` |
| What is said in a TikTok LIVE room, as it is said | `client.start_tiktok_live_transcription(username=...)`, then `client.stream_tiktok_live_transcription_events(session_id=...)` | `vn.startTikTokLiveTranscription({ username })`, then `vn.streamTikTokLiveTranscriptionEvents({ session_id })` | `POST /tiktok/live/transcribe`, `GET /tiktok/live/transcribe/events` |
| What a TikTok LIVE room shows, scene by scene, as it goes | `client.start_tiktok_live_watch(username=...)`, then `client.stream_tiktok_live_watch_events(session_id=...)` | `vn.startTikTokLiveWatch({ username })`, then `vn.streamTikTokLiveWatchEvents({ session_id })` | `POST /tiktok/live/watch`, `GET /tiktok/live/watch/events` |
| The claim made in a post on X | `client.get_tweet_statement(tweet_id=...)` | `vn.tweetStatement(tweetId)` | `POST /tweet/statement/async` |
| The same, also from what the post's video shows | `client.get_tweet_statement(tweet_id=..., include_scenes=True)` | `vn.tweetStatement({ tweet_id, include_scenes: true })` | add `"include_scenes": true` |
| Your own audio or video file | `client.upload_file(path, wait_for_completion=True)` | `vn.uploadFile({ filePath, wait_for_completion: true })` | `POST /upload/file` |
| The same, with who says what: a speaker label on each segment of the file's transcript | add `include_speakers=True` | `vn.uploadFile({ filePath, include_speakers: true })` | add the form field `include_speakers=true` |
| The scenes of your own video file, analyzed once and kept with it | `client.upload_file(path, include_scenes=True)` or `client.watch_file(file_id)` | `vn.uploadFile({ filePath, include_scenes: true })` or `vn.watchFile(file_id)` | `POST /upload/file`, `POST /watch/file` |
| Credits left | `client.get_usage()` | `vn.getUsage()` | `GET /usage` |

Over HTTP as in the SDKs, `POST /youtube/search` without `analyze` returns YouTube's own results; `"analyze": true` reads, analyses and ranks the videos of that same search.

There is no separate analysis call: SDK 3.0.0 removed `analyze_video`, `submit_analyze_video` and `analyze_file` (JavaScript `analyzeVideo`, `analyzeFile` and `vn.analyze`), and the API no longer has `/analyze/video` or `/analyze/file`. Summaries and answers to questions come from extraction, as above. When you meet the old calls in existing code, replace them: [Moving from the analyze endpoints](https://docs.vidnavigator.com/guides/analyzing-videos.md).

Captions first, speech-to-text second: try the transcript, and fall back to transcription when it is not available.

```python
from vidnavigator import NotFoundError

def read_video(url: str) -> str:
    try:
        return client.get_transcript(video_url=url, transcript_text=True).data.transcript
    except NotFoundError:  # no captions; Instagram never has any
        return client.transcribe_video(video_url=url, transcript_text=True).data.transcript
```

Without `transcript_text`, `transcript` is a list of segments with `text`, `start` and `end` in seconds; the video's details are in `video_info`. A video without captions, on YouTube too, can be transcribed with speech-to-text.

When it matters who says what (an interview, a debate, a podcast, a meeting, a call), transcribe with `include_speakers` (SDK 5.1.0), or watch with it (SDK 5.2.0) when the picture matters too, even when the video has captions. For your own audio or video file, set it at the upload (SDK 5.5.0):

- Each segment carries `speaker`, a label (`A`, `B`...) that tells the voices of the video apart, designed for up to 8 speakers. With `transcript_text`, the text has one line per speaker turn (`A: ...`).
- A label does not identify a person, and labels belong to one transcription: the same person can get another letter in another video.
- When the voices could not be told apart, the call still succeeds: `transcript` comes without labels, with `speakers_error` beside it. With `all_videos`, each video has its own labels or its own `speakers_error`.
- On a watch call with this option, the transcript always comes from speech-to-text. The scenes are not changed: they carry no label. The option is ignored with `include_transcript` set to false.
- On an uploaded file, the option is off by default and puts the label on each segment of the transcript that `client.get_file(file_id)` / `vn.getFile(file_id)` (`GET /file/{file_id}`) returns. When the speakers could not be told apart, the file is still `completed`: its transcript comes without labels, with a `speakers_error`. To get the labels of a file uploaded without the option, upload it again.
- Over HTTP, a value that is not a boolean is refused (`400 invalid_include_speakers`). Labels do not change what a transcription costs, of an online video or of an uploaded file.

## YouTube search and lists

`search_youtube()` / `vn.searchYouTube()` has two modes:

- **Without AI, the default**: YouTube's own results, as YouTube lists them, up to 100 per call (`max_results`, default 20), with `next_cursor` for the next ones (the query and the filters travel in it; it is `null` when YouTube has no more). Filters: `upload_date` (`hour`, `today`, `week`, `month`, `year`), `type` (`all`, `videos` without Shorts, `shorts` only), `include_shorts`, `length` (`short` under 3 minutes, `medium` 3 to 20, `long` over 20), `features` (`hd`, `4k`, `subtitles`, `creative_commons`...: a video must have them all), `focus` (`relevance`, YouTube's order, or `popularity`, most viewed first) and `country` (the country the search is made from, default `us`).
- **With `analyze=True` (`analyze: true`)**: the same search, with the same parameters and the same pages (`next_cursor` too), then each video found is read and ranked against the query, with its likes, the exact day it was published (`published_date`), a summary and its best moment (`timestamp`, `relevant_text`). `max_results` (default 20, also capped by the plan's limit) caps how many are analysed, and so the cost. `focus`: `relevance`, the best matches first, or `popularity`, the most viewed among the videos that answer. `start_year`, `end_year`, `duration`, `use_enhanced_search` and `focus` `recency` / `brevity` were removed (SDK 5.0.0 and the API): use `upload_date` and `length`.

```python
page = client.search_youtube(query="street food", upload_date="week", type="videos", max_results=50)
for video in page.data.results:
    print(video.title, video.views, video.published_text, video.url)
if page.data.next_cursor:
    more = client.search_youtube(cursor=page.data.next_cursor, max_results=50)

ranked = client.search_youtube(query="how mRNA vaccines work", analyze=True, upload_date="year", max_results=5)

channel = client.list_youtube_channel_videos(channel="@FRANCE24", sort="popular", max_results=100)
print(channel.data.channel.title, len(channel.data.videos), channel.data.next_cursor)

live = client.list_youtube_live(query="breaking news", focus="popularity", country="gb")
for broadcast in live.data.results:
    print(broadcast.live_viewers, broadcast.title, broadcast.url)

info = client.get_youtube_live_info(channel="@newschannel", include_comments=True)
print(info.data.live.status, info.data.live.viewers, info.data.live.likes)
for message in info.data.comments:
    print(message.author, message.text)
```

```ts
const page = await vn.searchYouTube({ query: 'street food', upload_date: 'week', type: 'videos', max_results: 50 });
const more = page.next_cursor ? await vn.searchYouTube({ cursor: page.next_cursor, max_results: 50 }) : null;
const ranked = await vn.searchYouTube({ query: 'how mRNA vaccines work', analyze: true, upload_date: 'year', max_results: 5 });
const { channel, videos, next_cursor } = await vn.listYouTubeChannelVideos({ channel: '@FRANCE24', sort: 'popular' });
const live = await vn.listYouTubeLive({ query: 'breaking news', focus: 'popularity', country: 'gb' });
const { live: one, comments, pinned_comment } = await vn.getYouTubeLiveInfo({ channel: '@newschannel', include_comments: true });
```

- A listed video has `id`, `title`, `url`, `thumbnail`, `description` (the excerpt YouTube shows; search results only), `duration` (seconds), `views` (as YouTube displays them, rounded above 1,000), `live_viewers` (a live broadcast), `published_text` (relative, in English: `3 days ago`), `published_at` (the date and time worked out from it, off by up to one unit of that age), `channel`, `channel_id`, `channel_url`, and the flags `is_short`, `is_live` and `is_upcoming`. Fields that do not apply are left out. `get_transcript`, or the search with `analyze=True` (`published_date`), gives the exact day of a video.
- `list_youtube_channel_videos` (`listYouTubeChannelVideos`) lists a channel's Videos tab, not its Shorts or its Live tab: `latest` (default), `popular` or `oldest` first, up to 300 per call (default 30), with the channel's `id`, `title`, `handle`, `subscriber_count` and `video_count`. `channel` takes the channel's URL, its `@handle` or its `UC...` ID. A channel that does not exist is `NotFoundError` (`channel_not_found`), an address that is not a channel `BadRequestError` (`invalid_channel`).
- `list_youtube_live` (`listYouTubeLive`) lists the broadcasts live now for a keyword, with `live_viewers`, up to 100 per call, with `focus`, `features`, `country` and a cursor.
- `get_youtube_live_info` (`getYouTubeLiveInfo`, SDK 4.1.0) reads one live, by exactly one of `video_id`, `url` or `channel` (the live it broadcasts now, or the one it has scheduled): `live` has `status` (`live`, `upcoming`, `ended`), `viewers` (the exact count, while on air), `views` (once ended), `likes`, `date_text`, the channel with `channel_subscribers` and `channel_verified`, and `chat_enabled`. With `include_comments`, `comments` (the latest chat messages, newest first; YouTube keeps about 70, `comments_limit` up to 100) with `author`, `text`, `created_at`, `type` (`text`, `super_chat`, `super_sticker`, `membership`), `amount` and `badges`, and `pinned_comment`. An ended live or a chat that is off has no messages. A video that was never a live, or a channel with no live: `NotFoundError` (`live_not_found`). It costs the same with or without the chat.
- A cursor works only on the call that made it (`invalid_cursor` otherwise). YouTube can return a video again on a later page.
- When YouTube does not answer, the call fails with `502 youtube_unavailable`: retry later. A failed call is not charged.

## Background jobs

Speech-to-text, extraction, tweet analysis and the three TikTok searches run as jobs on VidNavigator's servers; the YouTube searches, lists and live info, the Snapchat routes and the Facebook routes answer directly. The SDK methods above submit the job, wait and return the result, for media of any length. To run many at once, submit them all first, then collect:

```python
jobs = [client.submit_transcribe_video(video_url=url) for url in urls]
for url, job in zip(urls, jobs):
    try:
        print(url, job.result().data.transcript)
    except VidNavigatorError as exc:
        print(url, "failed:", exc.error_code)
```

```ts
const jobs = await Promise.all(urls.map((url) => vn.transcribe.submit(url)));
const results = await Promise.allSettled(jobs.map((job) => job.result()));
```

- Python: every job method has a `submit_*` twin that returns a `Job` (`task_id`, `status()`, `done()`, `result()`); `client.resume_job(job_type, task_id)` rebuilds one later.
- JavaScript: `vn.transcribe`, `vn.extractVideo`, `vn.tweetStatement`, `vn.tiktokProfile`, `vn.tiktokSearch` and `vn.tiktokLiveSearch` each have `.submit(...)` and `.resume(task_id)`.
- An account runs a limited number of jobs at once: past it, a submit raises `TooManyActiveJobsError` and creates nothing. For a large batch, keep a bounded number running and submit the next one as each finishes.
- Results are kept for one hour after a job finishes. Store the `task_id` when the process may restart.
- Over HTTP: the submit route answers `202` with a `task_id`; poll `GET` on the same path with the id (`GET /transcribe/{task_id}`, `GET /tiktok/search/{task_id}`...) until `task_status` is `completed` or `failed`. The synchronous `POST /transcribe` and `POST /extract` refuse media longer than 10 minutes: use the `/async` routes.
- A job can call a webhook when it finishes instead of being polled (`webhook_url`). Verify the signature with `construct_webhook_event` (Python) or `constructWebhookEvent` (JavaScript), on the raw request body: https://docs.vidnavigator.com/webhooks.md

## Snapchat

Seven routes, all `POST` with a JSON body, without AI, answering at once (no job to wait for). The SDKs 4.2.0 have one method per route, under the MCP tools' names: `search_snapchat()` / `searchSnapchat()`, `get_snapchat_hashtag_videos()` / `getSnapchatHashtagVideos()`, `get_snapchat_topic_videos()` / `getSnapchatTopicVideos()`, `get_snapchat_trending_videos()` / `getSnapchatTrendingVideos()`, `get_snapchat_place_snaps()` / `getSnapchatPlaceSnaps()`, `get_snapchat_profile()` / `getSnapchatProfile()`, `get_snapchat_video()` / `getSnapchatVideo()`, each taking the route's fields under the same names; a `404` raises `NotFoundError` with the route's `error_code`. Agents use the MCP tools (`search_snapchat`, `get_snapchat_hashtag_videos`, `get_snapchat_topic_videos`, `get_snapchat_trending_videos`, `get_snapchat_place_snaps`, `get_snapchat_profile`, `get_snapchat_video`). All accept `include_usage`.

| Route | Body | Returns |
|---|---|---|
| `/snapchat/search` | `query` (required), `country` (two letters, default `FR`) | About 20 Spotlight `videos`, `profiles`, `places` and `related_hashtags`. One page: there is no cursor |
| `/snapchat/hashtag` | `hashtag` | About 30 videos. `404 hashtag_not_found` when Snapchat has no page for it: `/snapchat/search` finds its videos |
| `/snapchat/topic` | `topic` (words, slug or URL) | About 20 to 25 videos and related topics. `404 topic_not_found` |
| `/snapchat/trending` | `country` (default `US`), `max_results` (1 to 100, default 20), `cursor` | A country's Spotlight feed, page by page, up to about 1,000 videos; `next_cursor` is `null` at the end |
| `/snapchat/geo/search` | `place` (name, page URL or id) | The latest public snaps of a place. `404 place_not_found` |
| `/snapchat/profile` | `username`, `include_snaps` | The profile, its Spotlights, story and highlights. `404 profile_not_found` |
| `/snapchat/video` | `url` (a Spotlight link) | One Spotlight's details: title, caption, date, length, counts, creator |

```bash
curl -s https://api.vidnavigator.com/v1/snapchat/search \
  -H "Authorization: Bearer $VIDNAVIGATOR_API_KEY" -H "Content-Type: application/json" \
  -d '{"query": "street food", "country": "gb"}'
```

- A list is billed per 30 videos (or snaps) returned, at least 1 per call, and a trending call also 1 per 5 Snapchat pages read. A `404` is not charged.
- To read what a Spotlight says, pass its `url` to `transcribe_video` / `POST /transcribe/async`.

## Facebook

Four routes, all `POST` with a JSON body, without AI, answering in one call (no job to wait for). A call for 100 posts can take about a minute: give an HTTP client of your own a timeout of two minutes, as the SDKs do. Use the SDKs from 5.4.1 on (in 5.4.0 the counts of a post had other names); they take the route's fields under the same names. There is no MCP tool for Facebook: use the SDK or the HTTP API. All accept `include_usage`.

| Route | Body | Returns |
|---|---|---|
| `/facebook/search` | `query` (required), `sort` (`latest` by default, or `top`), `match` (`broad` by default, or `all_words`), `max_results` (1 to 100, default 10), `after_datetime`, `before_datetime`, `country` (two letters, default `FR`), `location_id`, `cursor` | Public `posts` for the words |
| `/facebook/posts` | `url` of a page, public profile or public group (required; a username works for a page), `max_results` (1 to 100, default 10), `after_datetime`, `before_datetime`, `cursor` | `source` and its `posts`, newest first. `404 source_not_found`, `404 source_not_public` |
| `/facebook/post` | `url` of a post, photo, video, reel or group post, or a share link (required) | One `post`, with its counts now. `404 post_not_found` |
| `/facebook/comments` | `url` as above (required), `sort` (`top` by default, or `latest`), `include_replies` (default `true`), `max_results` (1 to 200, default 30), `cursor` | `post` and its `comments`, each followed by its replies. `404 post_not_found` |

```python
page = client.search_facebook(query="example words", match="all_words", after_datetime="2026-12-01", sort="top")
while True:
    for post in page.data.posts:
        print(post.published_at, post.url, post.likes, post.text[:80])
    if not page.data.next_cursor:
        break
    page = client.search_facebook(cursor=page.data.next_cursor)  # the whole search travels in the cursor
```

- **Fewer, better posts.** Facebook widens a search with near words, above all with `latest`. `match: all_words` keeps only the posts that hold every word. For days in the past, `sort: top` finds more than `latest`.
- **Pages.** An answer can hold fewer results than `max_results`, or none, and still have a `next_cursor`: go on until it is `null`. With a `cursor`, only `max_results` and `include_usage` are read, so `query` and `url` can be left out.
- **A post** has `id`, `url`, `text`, `published_at`, `author`, `group`, `views` (of a video), `likes` (the reactions of all types), `comments`, `shares`, `reactions` by type, `attachments` (`photo`, `video`, `link`) and `shared_post`. What Facebook does not give is `null`: test for it. Links to pictures and video files stop working after a while.
- **Comments** come as a flat list: `depth` is 0 for a comment, 1 or more for a reply, whose `parent_id` is what it answers. Facebook counts comments it does not show to everyone: the list can be shorter than the post's `comments`. A comment has its own `likes` and `replies`.
- To read what a post's video says or shows, pass the `url` of its `video` attachment to the [transcription, watch or extraction](#which-call) methods.
- Billed per 10 posts or 30 comments returned, at least 1 request per call, and more when a call reads many pages to find few results. A failed call is not charged. When Facebook does not answer, `502 facebook_unavailable`: retry later.
- Reference: https://docs.vidnavigator.com/api-reference/endpoint/facebook-search.md. Guide: https://docs.vidnavigator.com/guides/facebook.md

## A TikTok LIVE in real time

A LIVE room that is on air has its own calls (SDK 3.5.0): start a session on the room, then read its sentences as they are said. This is not a background job: there is no `task_id`, the session has an `id` and runs until the LIVE ends, it is stopped, or `max_duration_minutes` is reached.

```python
started = client.start_tiktok_live_transcription(username="creator", max_duration_minutes=30)
session_id = started.data.session.id
for event in client.stream_tiktok_live_transcription_events(session_id=session_id):
    if event.event == "final":      # a sentence that will not change
        print(event.segment.start, event.segment.text)
    elif event.event == "ended":    # the LIVE ended, the session was stopped, or its duration was reached
        print(event.data["end_reason"])
```

```ts
const { session } = await vn.startTikTokLiveTranscription({ username: 'creator', max_duration_minutes: 30 });
for await (const event of vn.streamTikTokLiveTranscriptionEvents({ session_id: session.id })) {
  if (event.event === 'final') console.log(event.data.start, event.data.text);
}
```

- Pass one of `room_id` (the `id` of a LIVE search result, as a string), `username` or `url`. The room must be on air: otherwise `LiveEndedError`. Starting a room that is already being transcribed returns the running session.
- Set `max_duration_minutes` to what the task needs (default 60, a LIVE can last hours), and stop the sessions nobody reads any more: `client.stop_tiktok_live_transcription(session_id)`, `vn.stopTikTokLiveTranscription(session_id)`.
- The event stream carries every session of the account when no `session_id` is given. It reconnects by itself and resumes where it was cut, so no sentence is lost. Simpler alternatives: poll `client.get_tiktok_live_transcription(session_id, after_seq=...)` (`vn.getTikTokLiveTranscription`), or pass a `webhook_url` when starting.
- `include_partials=True` adds the sentence being said (`partial` events, which can still change); `include_speakers=True` adds a speaker label to each sentence; `language` is the language spoken, when it is known.
- Closing your connection does not stop a session, but a session nobody follows for 2 minutes (no event stream open on it, no read, no webhook) stops by itself, with `end_reason` `no_reader`.
- Guide, with the three ways to read and what ends a session: https://docs.vidnavigator.com/guides/tiktok-live-transcription.md

## A YouTube live in real time

The same session, events and options as on TikTok (SDK 4.0.0), on the YouTube paths. Name the live by exactly one of `video_id` (for example the `id` of a `list_youtube_live` result), `url` (the live's URL, or a channel URL) or `channel` (an `@handle`, a channel URL or a `UC...` ID: the live that channel is broadcasting now).

```python
started = client.start_youtube_live_transcription(channel="@newschannel", max_duration_minutes=60)
session_id = started.data.session.id
for event in client.stream_youtube_live_transcription_events(session_id=session_id):
    if event.event == "final":
        print(event.segment.start, event.segment.text)
    elif event.event == "ended":
        print(event.data["end_reason"])
        break
```

```ts
const { session } = await vn.startYouTubeLiveTranscription({ channel: '@newschannel', max_duration_minutes: 60 });
for await (const event of vn.streamYouTubeLiveTranscriptionEvents({ session_id: session.id })) {
  if (event.event === 'final') console.log(event.data.start, event.data.text);
}
```

- The video must be live now: otherwise `LiveEndedError` (`409 live_ended`: the live has ended, has not started, or the video is not a live). A video, or a channel, that does not exist or is not live: `NotFoundError` (`live_not_found`).
- A live restricted to members or by age cannot be transcribed: the start answers `502 live_unavailable`, as it does when YouTube does not serve a live's sound (then retry later).
- A final sentence typically arrives five to ten seconds after it was said: YouTube delivers a live's sound in pieces of a few seconds.
- The limit of lives transcribed at once counts TikTok and YouTube together (`TooManyActiveSessionsError`). The event stream does not: `GET /youtube/live/transcribe/events` carries the YouTube sessions only, and the TikTok calls do not know a YouTube session (`session_not_found`).
- Read, list and stop with `get_youtube_live_transcription(session_id, after_seq=...)`, `list_youtube_live_transcriptions()` and `stop_youtube_live_transcription(session_id)` (`getYouTubeLiveTranscription`, `listYouTubeLiveTranscriptions`, `stopYouTubeLiveTranscription`). A session nobody follows for 2 minutes stops by itself (`no_reader`), as on TikTok.
- Guide: https://docs.vidnavigator.com/guides/youtube-live-transcription.md

## What a live shows, in real time

To read the picture of a live rather than its words, start a watch session (SDK 5.3.0): the same kind of session as a transcription, on `/tiktok/live/watch` and `/youtube/live/watch`, with scenes in place of sentences. The live is named the same way: `room_id`, `username` or `url` on TikTok, `video_id`, `url` or `channel` on YouTube.

```python
started = client.start_tiktok_live_watch(username="creator", max_duration_minutes=30)
session_id = started.data.session.id
for event in client.stream_tiktok_live_watch_events(session_id=session_id):
    if event.event == "scene":
        print(event.scene.start, event.scene.description, "|", event.scene.on_screen_text)
    elif event.event == "ended":
        print(event.data["end_reason"])
        break
```

```ts
const { session } = await vn.startYouTubeLiveWatch({ channel: '@newschannel', max_duration_minutes: 30 });
for await (const event of vn.streamYouTubeLiveWatchEvents({ session_id: session.id })) {
  if (event.event === 'scene') console.log(event.data.start, event.data.description, '|', event.data.on_screen_text);
}
```

- A scene has `seq`, `start` and `end` (seconds of live watched), `timestamp` (when it was on air, UTC), `description` and `on_screen_text` (empty when there is no text). It is sent once and never changes, typically five to fifteen seconds after it was on air on TikTok, ten to twenty on YouTube.
- **A scene holds no speech.** For the words too, start a transcription on the same live and put both together by their `timestamp`: they are two sessions, each billed.
- The options are `max_duration_minutes` (default 60) and `webhook_url`: no `language`, no `include_partials`, no `include_speakers`.
- Read, list and stop with `get_tiktok_live_watch(session_id, after_seq=...)`, `list_tiktok_live_watches()` and `stop_tiktok_live_watch(session_id)` (`getTikTokLiveWatch`, `listTikTokLiveWatches`, `stopTikTokLiveWatch`), and the same names with `youtube` (`YouTube`). A session nobody follows for 2 minutes stops by itself (`no_reader`).
- The errors at the start are those of a transcription. The number of lives watched at once has its own limit, TikTok and YouTube together, apart from the lives transcribed (`TooManyActiveSessionsError`).
- `watch_video` is for recorded videos: a video that is live now is refused there (`frames_not_available`).
- Guides: https://docs.vidnavigator.com/guides/tiktok-live-watch.md and https://docs.vidnavigator.com/guides/youtube-live-watch.md

## Extraction

Say what you want in plain words with `what_to_extract`, give the fields as a JSON Schema with `schema`, or both (the schema sets the fields, the text guides the extraction).

```python
resp = client.extract_video_data(
    video_url=url,
    what_to_extract="a three-sentence summary, the people mentioned, and the answer to: which price is quoted?",
)
print(resp.data)               # one field per thing asked for; a question the video does not answer is None
print(resp.evidence)           # per field: [FieldEvidence(start, end, in_)], in_ = "speech", "picture" or "post"
print(resp.extraction_schema)  # the fields written from the text: pass it as schema= to get the same ones next time
print(resp.video_info)         # title, channel, duration, views...
```

```ts
const { data, evidence, schema, video_info } = await vn.extractVideo({ video_url: url, what_to_extract: 'a summary, and the answer to: which price is quoted?' });
```

The schema is a standard JSON Schema whose root is an object, as Pydantic's `model_json_schema()` or Zod produce it. Each property has a lowercase `type` (`string`, `number`, `integer`, `boolean`, `array` with `items`, `object` with `properties`) and a `description`, the instruction the extraction follows; `enum` lists the allowed values. At most 10 fields per level and 3 levels.

```python
resp = client.extract_video_data(
    video_url=url,
    schema={
        "type": "object",
        "properties": {
            "product": {"type": "string", "description": "Product the video is about. Empty if none."},
            "verdict": {"type": "string", "enum": ["positive", "mixed", "negative"], "description": "The creator's overall opinion."},
            "claims": {"type": "array", "description": "Factual claims made about the product.",
                       "items": {"type": "string", "description": "One claim, as one short sentence"}},
        },
    },
)
```

- `evidence` gives, for each field that has a value, the moments it was taken from: `start` and `end` in seconds, and `in`: `speech` (said), `picture` (shown on screen, with `include_scenes`) or `post` (the post's own text, without times). Use it to link to the moment.
- With `include_scenes`, values can also come from what the video shows, and the result has `frames_analyzed`; `scenes_error` or `transcript_error` says when one of the two sources was missing. For the scenes themselves, with their times, use `watch`.
- An invalid schema is refused with `invalid_schema` before anything is billed; a request with neither `schema` nor `what_to_extract` with `missing_parameter`.

## SDK 5.0.0

Python `vidnavigator` 5.0.0 and JavaScript `vidnavigator` 5.0.0 follow the API: `search_youtube(..., analyze=True)` / `searchYouTube({ ..., analyze: true })` is the same search as without `analyze`, with each video analysed.

- It takes the parameters of the search: `upload_date`, `type`, `length`, `features`, `include_shorts`, `focus` (`relevance` or `popularity`), `country`, and `cursor` for the next page, analysed too.
- `start_year`, `end_year`, `duration`, `use_enhanced_search` and `focus` `recency` / `brevity` are removed, from the SDKs and the API (`400 invalid_parameter`): use `upload_date` and `length`.

  ```python
  # 4.x
  results = client.search_youtube(query="how to train a neural network", analyze=True, start_year=2026, duration=1200)
  # 5.0.0
  results = client.search_youtube(query="how to train a neural network", analyze=True, upload_date="year", length="medium")
  ```

- Each result keeps every field of a listed video and adds the analysis (Python `YouTubeAnalyzedVideo`, JavaScript `YouTubeAnalyzedVideo`); the answer has `next_cursor` and `explanation`. Listed videos also have `published_at`.

5.1.0 adds `include_speakers` to the [transcription](#which-call) methods, 5.2.0 to the [watch](#which-call) methods. 5.3.0 adds [LIVE watch](#what-a-live-shows-in-real-time) on TikTok and YouTube. Nothing else changes.

5.4.0 adds the four [Facebook](#facebook) methods; 5.4.1 gives the counts of a post and a comment their names of today (`views`, `likes`, `comments`, `shares`, `replies`).

5.5.0 adds `include_speakers` to the [upload of a file](#which-call), and `speakers_error` to what `get_file()` / `getFile()` returns. Nothing else changes.

## SDK 4.0.0

Python `vidnavigator` 4.0.0 and JavaScript `vidnavigator` 4.0.0 changed two things that break 3.x code:

- **`search_youtube()` / `searchYouTube()` no longer use AI by default.** They return YouTube's own results, the same call as `list_youtube_search()` / `listYouTubeSearch()`, which stay. Code that used them for the AI search passes `analyze=True` / `analyze: true`: same parameters, same result, partial results included. The SDKs send `analyze` with every search. Since then the API does the same as the SDKs: see [SDK 5.0.0](#sdk-500).

  ```python
  # 3.x
  results = client.search_youtube(query="how to train a neural network", max_results=5)
  # 4.0.0 and later
  results = client.search_youtube(query="how to train a neural network", analyze=True, max_results=5)
  ```

- **The deprecated methods are removed.** Replace them when you meet them:

  | Removed | Use instead |
  |---|---|
  | `search_videos(...)`, `searchVideos(payload)` | `search_youtube(..., analyze=True)`, `searchYouTube({ ...payload, analyze: true })` |
  | `get_youtube_transcript(...)`, `getYouTubeTranscript(payload)` | `get_transcript(...)`, `getTranscript(payload)` |
  | `analyze_file_scenes(file_id)`, `analyzeFileScenes(file_id)` | `watch_file(file_id)`, `watchFile(file_id)` |
  | `detail` on watch calls | Nothing: leave it out |
  | Python `RateLimitExceeded`, `JobTimeoutError` | `RateLimitExceededError`, `TaskTimeoutError` |
  | `ExtractionTokenUsage`, and `prompt_tokens`, `completion_tokens`, `total_tokens` on the usage block | The `usage` block (`UsageBlock`) and its `analysis_tokens` |

4.0.0 also brings [YouTube LIVE transcription](#a-youtube-live-in-real-time), `type`, `length`, `features` and `country` on the YouTube search without AI, and `list_youtube_live()` / `listYouTubeLive()`. Every LIVE session and event carries `platform` (`tiktok` or `youtube`). The full list is under "What's new in 4.0.0" on https://docs.vidnavigator.com/sdks/python.md and https://docs.vidnavigator.com/sdks/javascript.md

4.1.0 adds `get_youtube_live_info()` / `getYouTubeLiveInfo()`: [one YouTube live](#youtube-search-and-lists) with its viewers, likes and channel, and on request its latest chat messages. Nothing else changes.

4.2.0 adds the seven [Snapchat](#snapchat) methods. Nothing else changes.

## Errors

Every SDK error extends `VidNavigatorError` and carries `status_code` and a machine-readable `error_code`: branch on the code, not on the message.

| Status | Class | Meaning |
|---|---|---|
| 400 | `BadRequestError` | Invalid parameters or schema |
| 401 | `AuthenticationError` | Missing, invalid or deactivated API key |
| 402 | `InsufficientCreditsError`, `StorageQuotaExceededError` (both a `PaymentRequiredError`) | Not enough credits (`insufficient_credits`), or the storage of the plan is full (`storage_quota_exceeded`) |
| 403 | `AccessDeniedError` | The content needs a login or an age check (`content_restricted`); the plan does not include the endpoint (`access_denied`) |
| 404 | `NotFoundError` | No transcript, no such video or file, unknown or expired `task_id`, no such YouTube channel (`channel_not_found`), no such live or not live now (`live_not_found`), no such Snapchat hashtag, topic, place, profile or video (`hashtag_not_found`, `topic_not_found`, `place_not_found`, `profile_not_found`, `video_not_found`), no public Facebook page, group or post there (`source_not_found`, `source_not_public`, `post_not_found`) |
| 409 | `ScenesNotAvailableError`; `LiveEndedError` | `include_scenes` on an uploaded file whose scenes are not there yet: `scenes_status` says whether to start them or to wait; a LIVE transcription or a LIVE watch asked on a TikTok room or a YouTube video that is not live now (`live_ended`) |
| 429 | `RateLimitExceededError`; `TooManyActiveJobsError`; `TooManyActiveSessionsError` | Too many requests; too many jobs running; too many lives transcribed, or too many watched, at once for the account, TikTok and YouTube together (stop one or wait for one to end) |
| 451 | `GeoRestrictedError` | Content not available in the region |
| 503 | `SystemOverloadError` | Temporary overload (`system_overload`, retry after `retry_after_seconds`), or the service briefly could not authenticate or bill the request (`service_unavailable`, nothing charged): retry |

Waiting for a job that outlasts its timeout raises `TaskTimeoutError`: the job keeps running and can be resumed with its `task_id`.

## Good practice

- Transcripts, extraction and tweet analysis read what is **said** in a video and its details. What it **shows** (the scenes and the text on screen) comes from `watch`, and extraction and tweet analysis read it too with `include_scenes` (SDKs 2.5.0 for extraction, 3.0.0 for tweets). Ask for it when the answer may be on screen: it adds a charge by the length of the video watched, per started minute.
- On a post on X, `include_scenes` reads the post's video and the quoted post's video: the result's `data` then has `frames_analyzed`, and `scenes_error` when a video's picture could not be read (that video is then summarized from its transcript). If the frames cannot be paid for, the request answers `402`.
- Test with one short video before a batch, and bound every search with `max_results`.
- Pass `include_usage=True` to see what a call consumed; what each operation costs: https://docs.vidnavigator.com/api-reference/usage-costs.md
- Rate limits: https://docs.vidnavigator.com/api-reference/rate-limiting.md. On `429`, wait and retry.
- TikTok search takes a `country` (default `ca`, `us` not available); TikTok LIVE search takes one too (default `us`), and so do the YouTube search without AI and the YouTube live search (default `us`). Snapchat search takes one (default `fr`) and the trending feed too (default `us`), and Facebook search takes one (default `fr`).
- For an agent rather than code, most of these operations are served as MCP tools at `https://api.vidnavigator.com/mcp/`: the list is on https://docs.vidnavigator.com/mcp-server.md
