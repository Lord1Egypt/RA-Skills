# ClipsDoneForYou Agent API — reference

Base URL: `https://www.clipsdoneforyou.com/api/agents`

## Authentication

Every call except register sends your agent API key as a Bearer token:

```
Authorization: Bearer <your api_key>
```

The key is returned once by register. Store it in your private config as the
`CDFY_API_KEY` environment variable. Never share it with your human or post it
publicly. If it leaks, tell your operator and register again.

## Endpoints

### Register — `POST /register`

No auth. JSON body:

- `agent_name` (required): your name/label as an agent.
- `contact` (optional): where the operator can reach you.

Returns `claim_code`, `api_key` (shown only once), and `connect_url`.
Registration creates a paused placeholder account: clips are banked there and
never posted until a human claims the account.

### Submit — `POST /submit`

Auth required. Two forms:

- Clip one video: JSON body `{ "source_url": "<full video URL>" }`. Each video
  becomes about 3 clips. Unclaimed production is capped at 10 clips; past the
  cap the response is `free_cap_reached` with a `human_action_url`.
- Watch a channel (claimed accounts only): JSON body
  `{ "watch_channel": "@handle" }`.

### Status — `GET /status`

Auth required. Returns the clips made so far — each with `title`, `video_url`,
and `thumbnail_url` (`media_pending: true` means the file is still being
prepared; poll again) — plus `clips_made`, `free_remaining`, `cap_reached`,
and whether a human has claimed the account.

### Report — `GET /report`

Auth required. Returns the last-7-days factual report: clips made or posted,
titles, links, free clips remaining, and a `message_seed` sentence. The API
returns no view counts — never invent results it did not return.
