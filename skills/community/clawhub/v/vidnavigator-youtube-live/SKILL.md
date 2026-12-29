---
name: youtube-live
description: Finds the YouTube broadcasts that are live right now for a keyword, in YouTube's order or most watched first, reads one YouTube live - whether a channel is live now or has a live scheduled, how many people are watching, its likes, the channel and its subscribers, the latest chat messages and the pinned one - listens to a live, transcribing what is said as it is said, and watches a live, describing what it shows scene by scene, with the text on screen. Use when the user asks what is live on YouTube about a topic, which YouTube live streams have the most viewers right now, whether a YouTube channel is live, how many people watch a YouTube live, what viewers are saying in its chat, or what is being said or shown in a YouTube live stream or in a channel's live. Called as /youtube-live <keywords>, /youtube-live @channel or /youtube-live <link>.
compatibility: Needs a VidNavigator API key, and either the VidNavigator MCP server or Node.js 18+ with network access to api.vidnavigator.com. When the MCP server does not list start_youtube_live_watch, watching what a live shows needs Node.js 18+ and the API key in VIDNAVIGATOR_API_KEY or ~/.config/vidnavigator/api_key.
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

# YouTube lives, right now

Usage: `/youtube-live <keywords>` for the broadcasts that are live now, `/youtube-live @channel` or `/youtube-live <link>` for one live (is it on air, its viewers, its chat), `/youtube-live @channel what are they saying` to listen to it and answer, `/youtube-live @channel what is on screen` to watch it.

Four questions: which lives are on air for a keyword (`search_youtube_live`), how one live is doing (`get_youtube_live_info`), what is being said in it (`start_youtube_live_transcription`, then `get_youtube_live_transcription`), and what it is showing (`start_youtube_live_watch`, then `get_youtube_live_watch`). The first two describe this moment: say when you looked.

## Calling VidNavigator

Each step names a VidNavigator tool and its arguments. Call it in whichever way this session offers:

- **MCP tools.** If tools such as `search_youtube_live` are in your tool list (their names may carry a prefix, for example `mcp__vidnavigator__search_youtube_live`), call them directly. They answer at once: there is no task to wait for.
- **The bundled CLI.** For a tool that is not in your tool list, run the script that sits beside this file, where `SKILL_DIR` is the directory containing this SKILL.md. Look for each tool by its name: a session can have `search_youtube_live` and not `start_youtube_live_watch`. The CLI has every tool of this skill:

  ```bash
  node "$SKILL_DIR/scripts/vn.mjs" search_youtube_live query="breaking news" focus=popularity max_results=20 --out lives.json
  node "$SKILL_DIR/scripts/vn.mjs" get_youtube_live_info channel="https://www.youtube.com/@NASA" include_comments=true
  node "$SKILL_DIR/scripts/vn.mjs" start_youtube_live_transcription channel="https://www.youtube.com/@NASA" max_duration_minutes=3
  node "$SKILL_DIR/scripts/vn.mjs" get_youtube_live_transcription session_id=<id> after_seq=0
  node "$SKILL_DIR/scripts/vn.mjs" stop_youtube_live_transcription session_id=<id>
  node "$SKILL_DIR/scripts/vn.mjs" start_youtube_live_watch channel=@newschannel max_duration_minutes=3
  node "$SKILL_DIR/scripts/vn.mjs" get_youtube_live_watch session_id=<id> after_seq=0
  node "$SKILL_DIR/scripts/vn.mjs" stop_youtube_live_watch session_id=<id>
  ```

  Same tools, same arguments, written `key=value`. Quote a value that holds spaces, `&` or `?`. A list such as `features` is written with commas: `features=hd,subtitles`. `--out FILE` writes the full result to a file and prints what it holds. It needs Node.js 18+ and the user's API key, in the `VIDNAVIGATOR_API_KEY` environment variable or in the file `~/.config/vidnavigator/api_key`: it does not see a key or a sign-in given to the MCP server. When it reports that no key was found, give the user its instructions and stop. `node "$SKILL_DIR/scripts/vn.mjs" help <tool>` lists a tool's arguments.

Read and stop a session the way you started it, with the MCP tools or with the CLI. When a tool is not in your list and you cannot run a command either, say that this step cannot be done in this session.

## Who is live: `search_youtube_live`

- `query`: the keywords, as a YouTube user types them, in the language of the lives wanted.
- `max_results`: what the request needs, 1 to 100 (20 by default).
- `focus`: `relevance` (YouTube's order, the default) or `popularity` (the most watched first). Use `popularity` when the user asks for the biggest lives.
- `country`: two letters, `us` by default. YouTube ranks its results for that country: set it when the user names a market.
- `features`: only the broadcasts with all these features, for example `hd` or `subtitles`. Leave it out unless the user asks.
- More results: pass the `next_cursor` of the answer as `cursor`. It is `null` when YouTube has no more.

Each broadcast has `id` (its video ID), `title`, `url`, `channel`, `channel_url`, `live_viewers` (the people watching now), `thumbnail` and `description` (the excerpt YouTube shows). It has no `duration`, `views` or `published_text`: a broadcast has none yet. `live_viewers` is what YouTube showed at the time of the search.

Zero broadcasts is a valid answer: nothing is live for that keyword at this moment. Say so, and offer another keyword or country rather than retrying the same search.

This tool finds lives by keyword. The recorded videos of a channel and YouTube's search results are the `search` skill.

## One live: `get_youtube_live_info`

Pass exactly one of `channel` (its `@handle`, its link or its `UC...` ID: the live it broadcasts now or, when it is not live, the one it has scheduled), `url` (the live's link, or a channel's link) or `video_id` (the `id` of a `search_youtube_live` result). It answers at once, with no task. Use it when the question is about the live itself rather than what is said or shown in it.

- **Is this channel live?** `live.status` is `live` (on air), `upcoming` (scheduled, not started) or `ended`. `date_text` is YouTube's own line: `Started streaming 5 hours ago`, `Scheduled for Dec 10, 2026`.
- **How is it going?** `viewers` (the people watching now, the exact count; only while on air), `likes`, `title`, `description`, and the channel: `channel`, `channel_url`, `channel_subscribers` (rounded above 1,000, as YouTube shows it) and `channel_verified`. `views` comes only once the live has ended.
- **What is the chat saying?** Add `include_comments=true`: the latest messages, newest first (YouTube keeps about 70; `comments_limit` caps them, 100 by default), each with `author`, `text`, `created_at`, `type` (`text`, `super_chat`, `super_sticker` or `membership`), `amount` (what a Super Chat or Super Sticker paid) and `badges` (`owner`, `moderator`, `member`, `verified`), plus `pinned_comment` (`author`, `text`). A live that has ended, or whose chat is off (`chat_enabled` false), has no messages. The call costs the same with or without the chat.

When a channel broadcasts several lives at once, `channel` gives the one YouTube shows at its `/live` address: pass a `video_id` for another.

A video that was never a live (a premiere included), or a channel with no live now or scheduled, returns `live_not_found`: report it as it is. `youtube_unavailable` means YouTube did not answer: one try a little later is enough.

## What is said: `start_youtube_live_transcription`

To hear a live, start a transcription session on it, read its sentences as they come, then stop it.

1. `start_youtube_live_transcription` with exactly one of:
   - `channel`: the channel's `@handle`, its link or its `UC...` ID. The session listens to the live that channel is broadcasting now.
   - `url`: the live's link (`youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/live/...`), or a channel's link.
   - `video_id`: the `id` of a `search_youtube_live` result.

   The video must be live now (`live_ended` otherwise: the live has ended, has not started yet, or the video is not a live). Set `max_duration_minutes` to what the user asked for (10 by default): the session stops by itself then. Add `language` when you know it (`en`, `fr`...), `include_speakers=true` to tell the voices apart. It answers at once with the session: keep its `id`. Its `room` is the live: `id` (the video ID), `title`, `url` and `author.nickname` (the channel's name).
2. `get_youtube_live_transcription` with that `session_id` and `after_seq=0`. It waits up to 20 seconds for new sentences and returns them in order, each with `seq`, `start` and `end` (seconds from the start of the session), `text` and `language`. YouTube delivers the sound of a live in pieces of a few seconds, so a sentence typically arrives five to ten seconds after it was said. Call it again with `after_seq` set to `pagination.next_after_seq` to follow the live. When `session.status` is `ended` or `failed`, nothing more will come.
3. `stop_youtube_live_transcription` with the `session_id` as soon as you have what the user needs. A session nobody reads for a couple of minutes stops by itself (`end_reason` `no_reader`): keep calling step 2 while you listen, without long pauses. `list_youtube_live_transcriptions` finds a session again.

The sentences are what was said after the start: nothing from before. A live the user already transcribes returns its running session.

When the start fails, report it as it is:

- `live_not_found`: the video does not exist or is private, or the channel does not exist or is not live now.
- `live_unavailable`: YouTube did not serve the live or its sound. A live restricted to members or by age cannot be transcribed: say so rather than retrying. Otherwise, one try a little later is enough.
- `too_many_active_sessions`: the account transcribes as many lives at once as its plan allows, TikTok and YouTube together: stop one first.
- `system_overload`: the service is full right now: try again a little later.

A video that is not live now, a live that has ended included, is read from its transcript instead: the `watch` skill.

## What is shown: `start_youtube_live_watch`

To see a live, start a watch session on it, read its scenes as they come, then stop it. Use it for what is on the picture: who and what is visible, the banner of a news channel, the slide being presented, a live where little is said.

1. `start_youtube_live_watch` with exactly one of `channel`, `url` or `video_id`, as for a transcription. The video must be live now (`live_ended` otherwise). Set `max_duration_minutes` to what the user asked for (10 by default): the session stops by itself then. It answers with the session, usually within a few seconds: keep its `id`.
2. `get_youtube_live_watch` with that `session_id` and `after_seq=0`. It returns the scenes written so far, or waits up to 20 seconds for the next one (`wait_seconds`, 0 to 50). They come in order, each with `seq`, `start` and `end` (seconds of live watched), `timestamp` (when it was on air, UTC), `description` (what the picture shows) and `on_screen_text` (the text readable on screen, empty when there is none). A scene typically arrives ten to twenty seconds after it was on air. Call it again with `after_seq` set to `pagination.next_after_seq` to follow the live. When `session.status` is `ended` or `failed` and `pagination.has_more` is false, nothing more will come.
3. `stop_youtube_live_watch` with the `session_id` as soon as you have what the user needs. The scenes under way are written first, so the session ends within a few seconds, sometimes half a minute: read it once more when the last moments matter. As for a transcription, a session nobody reads for a couple of minutes stops by itself. `list_youtube_live_watches` finds a session again.

What to know when you answer from scenes:

- They hold **no speech**. When the user needs both, start a transcription and a watch on the same live, and put sentences and scenes together by their `timestamp`. They are two sessions, each billed.
- A live whose picture does not change gives few scenes: an empty answer with `session.status` `watching` is not an error.
- Large text (titles, banners) is read best. A small or dense one (a scoreboard, a table, a game's interface) can be missed or partly read, and so can something shown for an instant: say that it does not appear in the scenes, not that it was not there.

The scenes start with the session: nothing from before. A start fails with the same errors as a transcription. The lives watched at once have their own limit (`too_many_active_sessions`), TikTok and YouTube together, apart from the lives transcribed. A live that has ended is watched with the `watch` skill, once YouTube serves its recording.

## Answer

Give the live's link and its channel with every broadcast you mention, its viewers, and the time of your reading. For the chat, quote the messages with their author and time, and say that only the latest ones can be read. For what was said, quote the sentences with their time in the session, and say how long you listened. For what was shown, describe it from the scenes with their time, quote the text on screen as written, and say how long you watched.

A program that follows many lives for hours uses the API's event streams instead of these tools: https://docs.vidnavigator.com/guides/youtube-live-transcription.md for what is said, https://docs.vidnavigator.com/guides/youtube-live-watch.md for what is shown.

## Credits

The search is billed per 30 broadcasts returned, at least 1 per call and 1 per 5 YouTube pages read. Reading one live is billed once, with or without its chat, and not when the live is not found. A transcription session is billed for the time it runs, a watch session for the time of live described, each plus one lookup of the live when it starts: stop them as soon as you have what you need. A session that does not start is not billed. Reading a session is free.
