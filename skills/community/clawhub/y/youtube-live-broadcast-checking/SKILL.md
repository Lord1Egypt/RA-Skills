# YouTube Live Broadcast Checking v2.0.2

Checks public YouTube channels for live and upcoming broadcasts. **No Google Cloud project, YouTube API key, or `YOUTUBE_API_KEY` is required.**

## Public-source limits

This skill uses public YouTube RSS feeds and public channel/watch-page metadata. It is unofficial and best-effort: YouTube may change page structure, rate-limit requests, or block automated access. Public data only; this skill does not use login, cookies, private APIs, CAPTCHA bypass, proxy rotation, or stream extraction.

When verification is unavailable, the skill returns `SOURCE_BLOCKED`, `PARSER_CHANGED`, or `UPSTREAM_UNAVAILABLE`. It does not report an absolute “not live” result in those cases. No confirmed result means the response is worded as “no confirmed ... found in the checked public sources.”
Public pages are streamed with an 8 MiB decoded-byte limit. Size failures are reported separately from genuine 403/429 or CAPTCHA/consent blocking.
Handle resolution uses canonical channel metadata sources and rejects conflicting channel identities. Candidate coverage excludes historical completed streams and reports plausible remaining candidates separately.

## Inputs

Accepted channel identifiers:

- Channel name: `Chan22`, `陳兩儀`
- Handle: `@Chan22`
- Handle URL: `https://www.youtube.com/@Chan22`
- Channel ID: `UC...`
- Channel URL: `https://www.youtube.com/channel/UC...`
- Streams/live URL: `https://www.youtube.com/@Chan22/streams`

Display-name lookup searches public YouTube channel results, ranks candidates, and asks for confirmation when the match is ambiguous. The selected channel ID is cached as a user-confirmed alias.

## Tools

- `add_channel`
- `remove_channel`
- `list_channels`
- `get_next_broadcast`
- `check_upcoming_broadcasts`
- `get_live_broadcast`
- `resolve_channel_id`
- `check_full_status`
- `setup_status`
- `check_live_status` (deprecated compatibility alias)

## Examples

### zh-HK

```text
@Chan22 而家直播緊未？
Chan22 今晚幾點開台？
逐個 check 我個 watchlist。
```

### English

```text
Is https://www.youtube.com/@Chan22 live now?
When does Chan22 broadcast next?
Check my watchlist for live and upcoming streams.
```

## Status and timezone

Every tool response includes `status`, `checkedAt`, `timezone`, `locale`, `source`, `stale`, and structured errors. Pass `timezone` and `locale` where needed. The defaults are `UTC` and `en`; set `TZ` or `OPENCLAW_LOCALE` for host defaults.

Important statuses include `OK`, `NOT_LIVE`, `NO_UPCOMING_FOUND`, `NO_CONFIRMED_LIVE_OR_UPCOMING_FOUND`, `AMBIGUOUS_CHANNEL`, `INVALID_INPUT`, `SOURCE_BLOCKED`, `PARSER_CHANGED`, `PARTIAL_FAILURE`, and `STORAGE_CORRUPT`.

## Next-live reporting rules

- For “next live?”, “when is X live next?”, and equivalent questions, use `check_full_status` or `get_next_broadcast`. Do not rely on upcoming-only results.
- Never report a broadcast as the requested channel's unless the tool's `ownerChannelId` exactly matches `requestedChannelId`.
- Relay complete `displayText` for next-live questions. Do not supplement it from titles, bios, recommendations, or general knowledge.
- `check_upcoming_broadcasts` and `check_full_status` accept `include_all_upcoming` (default `false`). When enabled, verify at most 20 watch pages per channel and report partial coverage if the list is incomplete.
- Report current live and next upcoming broadcasts together when both are present.
- If live exists and no upcoming is confirmed, report the live broadcast and do not return a plain `NO_UPCOMING_FOUND` result.
- Never infer a schedule from channel bio, video titles, past stream times, Facebook, PayMe, or general knowledge.
- RSS and streams pages are candidate discovery sources only. They do not prove status or scheduled time; use watch-page verification.
- If `PARTIAL_FAILURE`, `PARSER_CHANGED`, `SOURCE_BLOCKED`, `UPSTREAM_UNAVAILABLE`, or candidate verification errors are returned, report uncertainty. Do not convert uncertainty into “not live” or “no upcoming”.
- When a title time conflicts with scheduled metadata, report the YouTube metadata time as authoritative and include `TITLE_TIME_CONFLICT`.
- Do not call a scheduled live broadcast a “Premiere” unless public metadata explicitly proves it is a premiere.

Use `confirm_channel_id` with `add_channel` or `resolve_channel_id` after a user confirms an ambiguous candidate.

## Caching and refresh

Handle resolution is cached for 30 days, RSS for 10 minutes, streams for 10 minutes, live verification for 60 seconds, completed metadata for 7 days, and ambiguous search candidates for 1 hour. Pass `forceRefresh: true` to bypass verified-status caching. HTTP 403/429, CAPTCHA-like pages, and repeated parser failures open a 30-minute circuit breaker.

## Storage

Set `YOUTUBE_WATCHLIST_PATH` to override watchlist storage. Otherwise the skill uses `OPENCLAW_STATE_DIR`, `LOCALAPPDATA`, or `~/.openclaw/data`. Watchlist schema version 2 stores channel ID, handle, name, added time, and last verified time. Existing v1.3.x `watchlist.json` is migrated automatically. Corrupt files are preserved with a timestamped `.bak` file and return `STORAGE_CORRUPT`.

## Installation

No install-time API key is needed:

```text
Copy this directory into the agent skills folder, add it to the desired agent's skills array, and restart or start a new session.
```
