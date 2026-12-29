---
name: tiktok-live
description: Finds the TikTok LIVE rooms broadcasting right now for a keyword, in a given country, reads one LIVE room - whether a creator is live, how many people are watching, and the latest comments of the chat - listens to a LIVE, transcribing what is said as it is said, and watches a LIVE, describing what it shows scene by scene, with the text on screen. Use when the user asks who is live on TikTok about a topic, which LIVEs are selling or showing something right now, whether a TikTok creator is live, what viewers are saying in a TikTok LIVE, what is being said in a LIVE, or what a LIVE is showing or has written on screen. Called as /tiktok-live <keywords> or /tiktok-live @username.
compatibility: Needs a VidNavigator API key, and either the VidNavigator MCP server or Node.js 18+ with network access to api.vidnavigator.com. When the MCP server does not list start_tiktok_live_watch, watching what a LIVE shows needs Node.js 18+ and the API key in VIDNAVIGATOR_API_KEY or ~/.config/vidnavigator/api_key.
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

# TikTok LIVE, right now

Usage: `/tiktok-live <keywords>` for the rooms that are live, `/tiktok-live @username` for one creator's room, `/tiktok-live @username what are they saying` to listen to it, `/tiktok-live @username what are they showing` to watch it.

Four questions: which rooms are live for a keyword (`search_tiktok_live`), how one room is doing (`get_tiktok_live_room`), what is being said in it (`start_tiktok_live_transcription`, then `get_tiktok_live_transcription`), and what it is showing (`start_tiktok_live_watch`, then `get_tiktok_live_watch`). The first two describe this moment: say when you looked.

## Calling VidNavigator

Each step names a VidNavigator tool and its arguments. Call it in whichever way this session offers:

- **MCP tools.** If tools such as `search_tiktok_live` are in your tool list (their names may carry a prefix, for example `mcp__vidnavigator__search_tiktok_live`), call them directly. The search starts a background task and returns a `task_id` and a `task_type`: call `get_task_status` with both until `task_status` is `completed` or `failed`. That call waits for the task, so make it again whenever it still answers `processing`.
- **The bundled CLI.** For a tool that is not in your tool list, run the script that sits beside this file, where `SKILL_DIR` is the directory containing this SKILL.md. Look for each tool by its name: a session can have `search_tiktok_live` and not `start_tiktok_live_watch`. The CLI has every tool of this skill:

  ```bash
  node "$SKILL_DIR/scripts/vn.mjs" search_tiktok_live query=skincare country=gb max_results=20 --out live.json
  node "$SKILL_DIR/scripts/vn.mjs" get_tiktok_live_room username=nasa include_comments=true
  node "$SKILL_DIR/scripts/vn.mjs" start_tiktok_live_transcription username=nasa max_duration_minutes=3
  node "$SKILL_DIR/scripts/vn.mjs" get_tiktok_live_transcription session_id=<id> after_seq=0
  node "$SKILL_DIR/scripts/vn.mjs" start_tiktok_live_watch username=creator max_duration_minutes=3
  node "$SKILL_DIR/scripts/vn.mjs" get_tiktok_live_watch session_id=<id> after_seq=0
  node "$SKILL_DIR/scripts/vn.mjs" stop_tiktok_live_watch session_id=<id>
  ```

  Same tools, same arguments, written `key=value`. Quote a value that holds spaces, `&` or `?`. The CLI waits for the search itself. `--out FILE` writes the full result to a file and prints what it holds. It needs Node.js 18+ and the user's API key, in the `VIDNAVIGATOR_API_KEY` environment variable or in the file `~/.config/vidnavigator/api_key`: it does not see a key or a sign-in given to the MCP server. When it reports that no key was found, give the user its instructions and stop. `node "$SKILL_DIR/scripts/vn.mjs" help <tool>` lists a tool's arguments.

Read and stop a session the way you started it, with the MCP tools or with the CLI. When a tool is not in your list and you cannot run a command either, say that this step cannot be done in this session.

## Who is live: `search_tiktok_live`

- `query`: 1 to 3 keywords, as a TikTok user types them, in the country's language.
- `country`: two letters, about 110 countries, default `us`. Results are the rooms TikTok shows to that country.
- `max_results`: what the request needs. TikTok serves about 50 rooms for a keyword.
- Leave `include_stream_urls` off unless the user wants to play or record a stream.

Each room has `id`, `title`, `url`, `started_at`, `author` (`unique_id`, `nickname`, followers), `stats` (`viewers` now, `total_viewers`, `likes`, `comments`, `shares`), `hashtags`, `category` and `game_tags`. Rooms come in TikTok's own order: sort them by `stats.viewers` when the user asks for the biggest.

Zero rooms is a valid answer: nobody is live for that keyword in that country at this moment. Say so, and offer another keyword or country rather than retrying the same search.

## One room: `get_tiktok_live_room`

Pass exactly one of `username` (with or without `@`), `url` (`https://www.tiktok.com/@username/live`) or `room_id` (the `id` of a search result). It answers at once, with no task.

- **Is this creator live?** `room.status` is `live` or `ended`. A `username` returns the current LIVE, or the last one, with `ended_at`, when the creator is offline.
- **How is it going?** `room.stats.viewers`, `total_viewers` and `new_followers`, with `title`, `started_at`, `chat_enabled`, `subscribers_only` and `products` (the number of products on sale).
- **What is the chat saying?** Add `include_comments=true`: the latest comments (up to 50, newest first), the pinned comment, the intro text and the top viewers. TikTok keeps no older comments, and a room that has ended has none.

The likes, comment count and share count of a room come from the search, not from this call.

An account that does not exist, or has never been live, returns `live_not_found`: report it as it is.

## What is said: `start_tiktok_live_transcription`

To hear a room, start a transcription session on it, read its sentences as they come, then stop it.

1. `start_tiktok_live_transcription` with exactly one of `username`, `url` or `room_id`. The room must be on air (`live_ended` otherwise). Set `max_duration_minutes` to what the user asked for (10 by default): the session stops by itself then. Add `language` when you know it (`en`, `fr`...), `include_speakers=true` to tell the voices apart. It answers at once with the session: keep its `id`.
2. `get_tiktok_live_transcription` with that `session_id` and `after_seq=0`. It waits up to 20 seconds for new sentences and returns them in order, each with `seq`, `start` and `end` (seconds from the start of the session), `text` and `language`. Call it again with `after_seq` set to `pagination.next_after_seq` to follow the LIVE. When `session.status` is `ended` or `failed`, nothing more will come.
3. `stop_tiktok_live_transcription` with the `session_id` as soon as you have what the user needs. A session nobody reads for a couple of minutes stops by itself (`end_reason` `no_reader`): keep calling step 2 while you listen, without long pauses. `list_tiktok_live_transcriptions` finds a session again.

The sentences are what was said after the start: nothing from before. A room the user already transcribes returns its running session. `too_many_active_sessions` means the account transcribes as many rooms at once as its plan allows: stop one first. `system_overload` means no room is free right now: try again a little later.

## What is shown: `start_tiktok_live_watch`

To see a room, start a watch session on it, read its scenes as they come, then stop it. Use it for what is on the picture: the products held up, the prices or titles written on screen, what the streamer is doing, a LIVE where little is said.

1. `start_tiktok_live_watch` with exactly one of `username`, `url` or `room_id`. The room must be on air (`live_ended` otherwise). Set `max_duration_minutes` to what the user asked for (10 by default): the session stops by itself then. It answers with the session, usually within a few seconds: keep its `id`.
2. `get_tiktok_live_watch` with that `session_id` and `after_seq=0`. It returns the scenes written so far, or waits up to 20 seconds for the next one (`wait_seconds`, 0 to 50). They come in order, each with `seq`, `start` and `end` (seconds of LIVE watched), `timestamp` (when it was on air, UTC), `description` (what the picture shows) and `on_screen_text` (the text readable on screen, empty when there is none). A scene typically arrives five to fifteen seconds after it was on air. Call it again with `after_seq` set to `pagination.next_after_seq` to follow the LIVE. When `session.status` is `ended` or `failed` and `pagination.has_more` is false, nothing more will come.
3. `stop_tiktok_live_watch` with the `session_id` as soon as you have what the user needs. The scenes under way are written first, so the session ends within a few seconds, sometimes half a minute: read it once more when the last moments matter. As for a transcription, a session nobody reads for a couple of minutes stops by itself. `list_tiktok_live_watches` finds a session again.

What to know when you answer from scenes:

- They hold **no speech**. When the user needs both, start a transcription and a watch on the same room, and put sentences and scenes together by their `timestamp`. They are two sessions, each billed.
- A room whose picture does not change gives few scenes: an empty answer with `session.status` `watching` is not an error.
- Something shown for an instant, or a small text, can be missed: say that it does not appear in the scenes, not that it was not there.

A watch reads the picture from its start, nothing from before. `too_many_active_sessions` means the account watches as many lives at once as its plan allows, TikTok and YouTube together (transcriptions are counted apart): stop one first. `system_overload` and `live_room_unavailable` (TikTok did not serve the room) are temporary: try once more a little later. A recorded TikTok is watched with the `watch` skill.

## Answer

Give the room's link with every room you mention, and the time of your reading. For what was said, quote the sentences with their time in the session, and say how long you listened. For what was shown, describe it from the scenes with their time, quote the text on screen as written, and say how long you watched.

A program that follows many rooms for hours uses the API's event streams instead of these tools: https://docs.vidnavigator.com/guides/tiktok-live-transcription.md for what is said, https://docs.vidnavigator.com/guides/tiktok-live-watch.md for what is shown.

## Credits

The search is billed per 30 rooms returned, at least 1 per search and 1 per 5 TikTok pages read; a room is billed once, with or without its comments. A transcription session is billed for the time it runs, a watch session for the time of LIVE described, each plus one room lookup when it starts: stop them as soon as you have what you need. A session that does not start is not billed. Checking a task and reading a session are free.
