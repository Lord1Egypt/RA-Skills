# Agent Tool API Reference

Base URL: `http://127.0.0.1:8765` — loopback-only local tool API (host/port
configurable via `api_server` in `settings.json`). All responses are JSON
(UTF-8). Errors return `{"error": "<message>"}` with status `400` / `404` /
`503` (503 = tracking service not initialized).

Time parameters (`since` / `until`) accept:

- Unix timestamp — `1758340815` or `"1758340815"`
- ISO 8601 — `"2026-09-20T08:00:00"`
- `"HH:MM:SS"` — today at that time, e.g. `"08:00:00"`

Unparsable values are ignored (fall back to the defaults: `since` = all history,
`until` = now).

---

## 1. tracker_status

Check service health and high-level counters.

```
GET /api/status
```

**Response**

```json
{
  "tool": "tracker_status",
  "status": "running",
  "uptime_sec": 3600.5,
  "uptime_human": "1h0min",
  "fps": 12.3,
  "total_persons": 3,
  "total_events": 847,
  "cameras": {
    "dining": {
      "connected": true,
      "state": "connected",
      "frames_read": 12340,
      "reconnects": 0,
      "last_frame_idx": 12340,
      "last_frame_age": 0.12,
      "last_success_age": 0.12,
      "last_error": ""
    },
    "hallway": {
      "connected": false,
      "state": "reconnecting",
      "frames_read": 12200,
      "reconnects": 2,
      "last_frame_idx": 12200,
      "last_frame_age": 31.5,
      "last_success_age": 31.5,
      "last_error": "read failed"
    }
  },
  "topology": {"cameras": ["dining", "hallway", "living"], "links": 3}
}
```

- `cameras.<id>` — per-camera worker state:
  - `connected` — stream-open flag; `state` — lifecycle stage: `starting` →
    `connected` ⇄ `reconnecting` (auto-retry after a read failure) or
    `stalled` (watchdog: still "open" but no new frame for >10 s → forced
    reconnect).
  - `frames_read` / `last_frame_idx` — counters; `reconnects` — reconnect
    attempts so far.
  - `last_frame_age` — seconds since the last buffered frame; `last_success_age`
    — seconds since the last successful `read()`; both `-1` before the first
    frame. `last_frame_age` growing while `connected` stays `true` = stalled
    feed (the watchdog will rebuild the connection).
  - `last_error` — last error string; RTSP credentials in it are masked
    (`rtsp://***@host/...`), so it is safe to log.
- `total_events` — events currently held in memory (up to 10,000; the JSONL
  file keeps everything).

## 2. list_persons

Overview of all persons ever tracked in this run.

```
GET /api/persons
```

**Response**

```json
{
  "tool": "list_persons",
  "total": 2,
  "persons": [
    {
      "global_id": 1,
      "first_seen": "2026-09-20 08:00:15",
      "last_seen": "2026-09-20 08:32:05",
      "duration_hours": 0.53,
      "total_events": 47,
      "appearances": 4,
      "cameras_seen": ["dining", "hallway", "living"],
      "last_camera": "living",
      "last_position": null,
      "is_active": false
    }
  ]
}
```

- `appearances` — count of `appeared` + `reappeared` + `cross_camera` events.
- `last_position` — normalized `[x, y]` on the floor plan when recorded; may be
  `null`.
- `is_active` — `true` when the latest event is younger than 30 s.

## 3. get_person_detail

Full timeline and analysis history for one person.

```
GET /api/person/<global_id>
```

**Response**

```json
{
  "tool": "get_person_detail",
  "summary": { "...same fields as list_persons entry..." },
  "timeline": [
    {"event_type": "new_person", "timestamp": 1758340815.0, "camera": "dining", "bbox": [0.1, 0.2, 0.3, 0.8], "confidence": 0.91, "track_id": 1},
    {"event_type": "lingered", "timestamp": 1758340830.0, "camera": "dining", "duration_sec": 15.2, "track_id": 1},
    {"event_type": "vanished", "timestamp": 1758340842.0, "camera": "dining", "duration_sec": 27.0, "track_id": 1},
    {"event_type": "cross_camera", "timestamp": 1758340847.0, "camera": "hallway", "transit_sec": 2.0, "confidence": 0.72, "details": "match_source=neighbor"},
    {"event_type": "appeared", "timestamp": 1758340857.0, "camera": "living", "confidence": 0.88, "track_id": 3},
    {"event_type": "vanished", "timestamp": 1758340900.0, "camera": "living", "duration_sec": 43.0, "track_id": 3}
  ],
  "analyses": [
    {"since": "08:00:15", "until": "08:32:05", "event_count": 12, "image_path": "./trajectories/analysis_1_20260920_083205.png", "vlm_summary": null}
  ],
  "inferred_destination": {
    "from_camera": "living",
    "vanished_at": "08:01:40",
    "elapsed_sec": 6.0,
    "candidates": [
      {"camera": "dining", "transit_sec": [2, 10], "status": "在常规转移时间窗口内(2~10s)"},
      {"camera": "hallway", "transit_sec": [2, 8], "status": "在常规转移时间窗口内(2~8s)"}
    ],
    "most_likely": "dining",
    "reason": "已消失 6s，处于去往 dining 的常规转移时间窗口内，最可能出现在 dining；其他可能: hallway（启发式推断，供参考）"
  }
}
```

- `timeline` — only meaningful node types (`new_person`, `appeared`, `lingered`,
  `vanished`, `reappeared`, `cross_camera`); high-frequency `track_update`
  events are never included.
- `inferred_destination` — present **only when the timeline ends with
  `vanished`** (the person has not reappeared anywhere since). A heuristic built
  on `topology.links` transit-time windows: `candidates` lists every adjacent
  camera with its window and how the disappearance age relates to it;
  `most_likely` is the best in-window candidate (may be `null` when no window
  fits — "still in transit / blind spot" or "beyond every window"). Advisory
  hint, never a fact.
- `analyses` — `analysis_result` payload of every past `analysis` event for
  this person (i.e. the history of `analyze_trajectory` runs).
- Unknown `global_id` → `404` with `{"error": "未找到 global_id=<id>"}`.

## 4. analyze_trajectory (core analysis tool)

Trigger a retrospective trajectory analysis: renders one person's path — or
**everyone at once, one color per person** (`global_id: "all"`) — on the floor
plan (key nodes numbered and timestamped) and optionally adds VLM semantic
labels. This is the "analyze everything up to time T" tool — analysis never
alters tracking, it only reads the event log.

```
POST /api/analyze
Content-Type: application/json

{
  "global_id": 1,
  "since": "08:00:00",
  "until": "09:30:00",
  "include_vlm": true
}
```

All-persons variant — `"all"` / `""` / `null` / `"*"`, or **omit the field
entirely** (default):

```json
{
  "global_id": "all",
  "since": "08:00:00"
}
```

Every person with events in the range is rendered into one combined image, one
trajectory color and legend entry per person.
```

**Parameters**

| Field | Type | Required | Description |
|---|---|---|---|
| `global_id` | int or `"all"` | No | Person to analyze — or `"all"` / `""` / `null` / `"*"` / omitted for the combined all-persons render. Default: `"all"` |
| `since` | string | No | Start time; default = all history |
| `until` | string | No | End time; default = now |
| `include_vlm` | bool | No | Ask for VLM semantic labels (default `true`). Active when `vlm` is configured in settings.json; without configuration the step is silently skipped |

**Response**

```json
Single person (`global_id: 1`):

```json
{
  "tool": "analyze_trajectory",
  "scope": "1",
  "person_ids": [1],
  "time_range": {"since": "2026-09-20 08:00:00", "until": "2026-09-20 09:30:00"},
  "event_count": 12,
  "key_events": [
    {"global_id": 1, "type": "new_person", "time": "08:00:15", "camera": "dining", "position": null, "details": "", "duration_sec": null},
    {"global_id": 1, "type": "lingered", "time": "08:00:30", "camera": "dining", "position": null, "details": "", "duration_sec": 15.2},
    {"global_id": 1, "type": "cross_camera", "time": "08:00:47", "camera": "hallway", "position": null, "details": "match_source=neighbor", "duration_sec": null}
  ],
  "trajectory_image": "./trajectories/analysis_1_20260920_093000.png",
  "rendered_person_ids": [1],
  "vlm_result": null,
  "global_id": 1
}
```

All persons (`global_id: "all"`):

```json
{
  "tool": "analyze_trajectory",
  "scope": "all",
  "person_ids": [1, 2],
  "time_range": {"since": "start", "until": "2026-09-20 09:30:00"},
  "event_count": 21,
  "key_events": [
    {"global_id": 2, "type": "vanished", "time": "09:12:03", "camera": "living", "position": null, "details": "", "duration_sec": 25.0}
  ],
  "trajectory_image": "./trajectories/analysis_all_20260920_093000.png",
  "rendered_person_ids": [1, 2],
  "vlm_result": null,
  "inferred_destinations": {
    "2": {
      "from_camera": "living",
      "vanished_at": "09:12:03",
      "elapsed_sec": 1077.0,
      "candidates": [
        {"camera": "dining", "transit_sec": [2, 10], "status": "已超过常规转移时间(>10s)"},
        {"camera": "hallway", "transit_sec": [2, 8], "status": "已超过常规转移时间(>8s)"}
      ],
      "most_likely": null,
      "reason": "已消失 1077s，超过与所有相邻摄像头的常规转移时间；可能停留于监控盲区、从其他出口离开或离开监控范围（启发式推断，供参考）"
    }
  }
}
```
```

- `key_events` — chronological, `track_update` filtered out; each entry carries
  its `global_id` (useful to tell persons apart in `all` mode). `position` is
  the floor-plan normalized `[x, y]` when available (may be `null`);
  `duration_sec` only on `lingered`/`vanished`.
- `scope` / `person_ids` / `rendered_person_ids` — `"all"` or the person id;
  persons with events in range; persons actually visible in the image. A person
  known from the log but with no in-memory trajectory (e.g. after a service
  restart) still appears in `key_events` but not in the render; if nobody can
  be rendered, a `note` field says so.
- `trajectory_image` — `analysis_<scope>_<YYYYmmdd_HHMMSS>.png` (`<scope>` =
  person id or `all`); empty string when rendering is unavailable (e.g. Pillow
  missing).
- `global_id` — single-person mode only (compatibility key; absent in `all`
  mode).
- `inferred_destination` (single) / `inferred_destinations` (all, keyed by
  person id) — present only for persons whose last key event in range is
  `vanished`; same heuristic as in get_person_detail. Advisory, not a fact.
- `vlm_result` — `null` unless `vlm` is configured (see
  [configuration.md](configuration.md)); any VLM failure is logged and skipped
  without blocking the analysis.
- Errors: `global_id` neither an integer nor `"all"` → `400`; no events in
  range (single person, or `all` with an empty range) → `400`.

**Agent decision guide** — call this tool when:

- The user asks "what has person X been doing?" / "where did they go?"
- The user wants an overview of **everyone**: "show me all trajectories" /
  "who was active today" → `global_id: "all"` (one combined, color-coded image)
- A person disappeared and never reappeared → check `inferred_destination` for
  the most likely camera (heuristic hint — confirm before telling the user)
- A significant event occurs (long disappearance, unusual time/location)
- You need to produce a report for the user

## 5. get_event_log

Raw event query over a time range (and optional filters).

```
GET /api/events?since=08:00:00&until=09:00:00&global_id=1&event_type=lingered&limit=50
```

**Parameters** (all optional, query string)

| Param | Description |
|---|---|
| `since` | Start time (any accepted format); default = all |
| `until` | End time; default = now |
| `global_id` | Filter by person |
| `event_type` | Filter by type: `appeared` / `lingered` / `vanished` / `cross_camera` / `new_person` / `analysis` (also accepts `reappeared` / `track_update` as filter values) |
| `limit` | Max results (default 100) — the **latest** N events are returned, not the earliest |

**Response**

```json
{
  "tool": "get_event_log",
  "count": 25,
  "time_range": {"since": "09:00:00", "until": "18:00:00"},
  "events": [
    {"event_type": "appeared", "global_id": 2, "camera": "living", "timestamp": 1758349200.0, "bbox": [0.4, 0.3, 0.5, 0.7], "confidence": 0.87, "track_id": 5}
  ]
}
```

- `events` — raw stored events (`None` fields omitted). Times are Unix epoch
  seconds in the raw payloads.
- No pagination: narrow the time window (or lower `limit`) instead.

## 6. render_snapshot

Current real-time state — who is where right now.

```
GET /api/snapshot?format=json     # default
GET /api/snapshot?format=png
```

**JSON Response**

```json
{
  "tool": "render_snapshot",
  "timestamp": "2026-09-20 14:30:22",
  "active_persons": {
    "1": {
      "camera": "living",
      "position": null,
      "last_event": "appeared",
      "last_seen": "14:30:20"
    }
  },
  "total_tracked": 3,
  "currently_active": 1
}
```

- "Active" = the person's latest event is younger than 60 s.
- `total_tracked` = every person ever seen this run; `currently_active` = the
  `active_persons` count.

**PNG Response** — `format=png` returns `image/png`: the current trajectory
state rendered on the floor plan (requires the renderer; falls back to the JSON
form if it is unavailable).
