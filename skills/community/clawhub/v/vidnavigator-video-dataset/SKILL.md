---
name: video-dataset
description: Builds a spreadsheet from many online videos - finds them (a TikTok search, a TikTok profile, a YouTube search, a YouTube channel, a Snapchat search or trending feed, or a list of links), extracts the same fields from what is said in each one, and from what is shown when asked, and writes a CSV or JSON file with one row per video. Use when the user asks for a CSV, a table, a spreadsheet or a dataset built from several videos, for example the product, the price, the claims or the creator's opinion in the most liked TikToks about a topic, or wants to compare what creators say, track mentions of a brand or product, or collect structured data from videos at volume.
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

# Build a dataset from videos

Find the videos, extract the same fields from each one, write one row per video. The fields come from what is said in each video and, with `include_scenes`, from what it shows, read by `extract_video_data`: a search result's caption is not a source for them.

## Calling VidNavigator

Each step names a VidNavigator tool and its arguments. Call it in whichever way this session offers:

- **MCP tools.** If tools such as `extract_video_data` are in your tool list (their names may carry a prefix, for example `mcp__vidnavigator__extract_video_data`), call them directly. A tool that starts a background task returns a `task_id` and a `task_type`: call `get_task_status` with both until `task_status` is `completed` or `failed`. That call waits for the task, so make it again whenever it still answers `processing`. TikTok results come 50 per page: pass `pagination.next_cursor` as `cursor` for the next page. The YouTube lists and the Snapchat tools answer at once, a page at a time where there are pages: pass `next_cursor` as `cursor` for the next page.
- **The bundled CLI.** Otherwise run the script that sits beside this file, where `SKILL_DIR` is the directory containing this SKILL.md:

  ```bash
  node "$SKILL_DIR/scripts/vn.mjs" get_youtube_channel_videos channel="https://www.youtube.com/@FRANCE24" max_results=100 --out channel.json
  node "$SKILL_DIR/scripts/vn.mjs" extract_video_data video_url="https://www.tiktok.com/@user/video/123" schema=@schema.json --out rows/123.json
  ```

  Same tools, same arguments, written `key=value`. Quote a value that holds spaces, `&` or `?`. An object such as `schema` is read from a file: `schema=@schema.json`; so is any value that starts with `@`, except a `channel` or a `username`. The CLI waits for background tasks and gathers every page of a TikTok search. `--out FILE` writes the full result to a file and prints what it holds. It needs Node.js 18+ and the user's API key. When it reports that no key was found, give the user its instructions and stop. `node "$SKILL_DIR/scripts/vn.mjs" help <tool>` lists a tool's arguments.

## 1. Settle the scope

You need three things. Ask only for what the request leaves open, and propose the columns yourself from the user's goal.

- **Source**: a TikTok keyword search, a TikTok profile, a YouTube search, a YouTube channel, Snapchat (a search, a hashtag, a country's trending videos or a profile), or links the user already has.
- **Size**: how many videos. Above 50 videos, state the size of the run and wait for a go-ahead: every video uses credits.
- **Columns**: the fields to extract, and the file format (CSV by default).

## 2. Find the videos

- **TikTok, by keyword**: `search_tiktok`. Write the query as a TikTok user would (1 to 4 keywords). Always set `max_results`. Popular videos: `sort_by=most_liked`, with `published_within` for a period. Recent videos: `after_datetime` alone. Set `country` (two letters; `us` is not available) when the user names a market.
- **TikTok, one creator**: `get_tiktok_profile_videos` with `profile_url` and `max_posts`.
- **YouTube, by query**: `search_youtube` with `query` and `max_results` (up to 100 per call; pass `next_cursor` as `cursor` for more). It lists YouTube's own results, fast and without reading them. Set `upload_date` (`hour`, `today`, `week`, `month`, `year`), `focus=popularity` (the most viewed first), `type` (`videos` without Shorts, `shorts` only), `length` (`short`, `medium`, `long`) and `country` (two letters, default `us`) when the request asks for them. YouTube may return a video again on a later page: drop the repeats by `id`.
- **YouTube, one channel**: `get_youtube_channel_videos` with `channel` (its link, `@handle` or `UC...` ID), `sort` (`latest`, `popular` or `oldest`) and `max_results` (up to 300 per call; `next_cursor` as `cursor` for more). Only the channel's Videos tab is listed: not its Shorts, nor the recordings of its lives.
- **Snapchat**: `search_snapchat` with `query` and `country` (two letters, `fr` by default) lists about 20 Spotlight videos, with no next page; `get_snapchat_hashtag_videos` with `hashtag` about 30; `get_snapchat_trending_videos` with `country` (`us` by default), `max_results` (up to 100) and `cursor` for the next ones; `get_snapchat_profile` with `username` lists a creator's Spotlights. A hashtag or profile Snapchat has no page for is not charged: search the same words instead. `extract_video_data` works on a Spotlight's link.
- **YouTube, the videos that match by what they say**: `search_videos` with `query` and `max_results`, and the filters of `search_youtube` when the request asks for them. It runs the same search, then reads and ranks each video found, and each result already carries a summary and its best moment. It costs more per video: use it when choosing the videos depends on their content, and a list otherwise.
- **Links from the user**: nothing to search.

Search results already hold facts to keep as columns: the link, the creator, the publication date, views and likes. A YouTube list gives the age of a video as YouTube writes it (`3 days ago`) and its views rounded above 1,000; the exact date comes back in the `video_info` of the extraction.

## 3. Write the schema once

`extract_video_data` takes a `schema`: a standard JSON Schema whose root is an object, `{"type": "object", "properties": {...}}`. Each property has a lowercase `type` (`string`, `number`, `integer`, `boolean`, `array` with `items`, `object` with `properties`) and a `description`; `enum` lists the allowed values. At most 10 fields per level and 3 levels. The description is what the extraction follows, so make it precise, and say what to return when the video does not give the information.

```json
{
  "type": "object",
  "properties": {
    "product": { "type": "string", "description": "Product the video is about. Empty if none." },
    "price_usd": { "type": "number", "description": "Price stated in the video, in US dollars. Null if no price is said." },
    "verdict": { "type": "string", "enum": ["positive", "mixed", "negative"], "description": "The creator's overall opinion of the product." },
    "claims": { "type": "array", "description": "Each factual claim made about the product.", "items": { "type": "string", "description": "One claim, as one short sentence" } }
  }
}
```

When the user describes the columns in words rather than fields, `what_to_extract` alone (for example "the product, its price in US dollars and the creator's verdict") writes the schema: it comes back as `schema` beside the result, to pass as `schema` for the other videos.

Use the same schema for every video of the run.

## 4. Extract

1. Run **one** video first: `extract_video_data` with `video_url`, `schema` and, when useful, `what_to_extract` (one sentence of guidance). It runs as a background task (`task_type` `extract_video`) and returns the fields under `result`, with the video's details under `video_info`. Check that the fields come back as intended, and adjust the schema now if they do not.
2. Then run the rest, at most 10 at a time. The first call with a new schema prepares it for the following ones, so do not start the batch before the first video has finished.

Videos without captions are transcribed automatically, YouTube included. A video that still fails (private, removed, no speech): record the failure and move on.

### When a field is on screen, not said

Add `include_scenes=true` when a column can only be read from the picture: a price or a product name shown but never spoken, a text overlay, a recipe's quantities, or videos with music and no speech (frequent on TikTok). The extraction then also reads what each video shows, scene by scene, with the text on screen, and the task's result carries `frames_analyzed`.

It costs more per video (see Credits), so decide it on the first video: run it once without and once with `include_scenes`, compare the fields, and keep it only if it fills columns that stay empty otherwise. Tell the user which you chose and why.

## 5. Write the file

- One row per video: the facts from the search (link, creator, date, views, likes), then the extracted fields.
- An `error` column for the videos that failed, with the message. Never fill a missing value with a guess: leave it empty.
- CSV: quote fields that contain commas, quotes or line breaks; join array values with ` | `.
- Save it in the working directory under a name that says what it is (`creatine-gummies-tiktok.csv`), and tell the user where it is, how many videos succeeded and how many failed.

For more than a few dozen videos, write a short script that loops over the links and appends each row as it arrives, rather than holding every result in the conversation.

## What the fields come from

By default extraction reads what is **said** in a video (captions, or speech-to-text) and its details. It does not see the picture: a price shown on screen but never spoken is not found.

With `include_scenes=true` it also reads what is **shown**: the scenes of the video, each with a description of the picture and the text on screen. Something visible for an instant between two scenes can still be missed.

## Credits

A TikTok search is billed per 30 videos returned (at least 1 per search and 1 per 5 TikTok pages read), a YouTube list the same way (at least 1 per call and 1 per 5 YouTube pages read), a Snapchat list per 30 videos returned (at least 1 per call, and a trending call also 1 per 5 Snapchat pages read), a YouTube search by content (`search_videos`) per candidate video it reads, extraction by the length of the text read. `include_scenes` adds a charge by the length of the video watched, per started minute. Checking a task is free. `get_usage` gives the balance: call it when the user asks, or before a run of several hundred videos.
