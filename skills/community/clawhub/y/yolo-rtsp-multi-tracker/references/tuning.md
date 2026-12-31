# Tracking Tuning & Deployment Notes

> This skill is **config-driven**: cameras, topology and thresholds are declared
> in `settings.json`. This document covers how to tune cross-camera
> association, calibrate topology and floor-plan poses, and keep the service
> healthy under RTSP.

## 1. Cross-camera association pipeline

Each new track passes through a fixed decision chain (first hit wins):

```
existing track id?  ── yes → keep its global_id (feature refreshed)
        │ no
overlap view match  ── sim ≥ overlap_threshold in another camera right now
        │ no
neighbor match      ── adjacent camera, transit time in the topology window
        │ no
gallery search      ── any camera, similarity ≥ reid_threshold, age ≤ TTL
        │ no
        └──────────→ assign a new global_id (new_person)
```

Scoring compounds appearance (0.7), time reasonableness (0.2) and topology
adjacency (0.1). These weights and the overlap threshold (0.55) / new-person
ceiling (0.35) live in `AssociationConfig` (`tracking/cross_camera.py`) — not in
settings.json. The two knobs most worth tuning are exposed:

- `tracking.reid_threshold` (default 0.45) — **lower** it if one person keeps
  getting new IDs (frequent `new_person` events, fragments in timelines);
  **raise** it if two different people get merged into one global_id. 0.35–0.55
  is the practical band.
- `tracking.gallery_max_age_sec` (default 120) — how long a vanished person
  stays re-identifiable. Raise for large venues with long absences (restrooms,
  parking); lower to reduce stale-feature pollution in busy scenes.

## 2. ReID backend

- Preferred: `torchreid` OSNet (`osnet_x1_0`, 512-d features) — fetched
  automatically by the torchreid library on first use.
- Fallback: if torchreid is unavailable, the extractor silently switches to a
  torchvision resnet18 head (logged as a warning — lower accuracy). If timelines
  look fragmented, check the startup log for which backend loaded.
- Quality depends on crops: minimize motion blur (raise camera bitrate), keep
  persons large enough in frame (a person < ~60px tall yields noisy features).

## 3. Topology calibration

`topology.links[]` is the strongest constraint you can give the matcher — spend
time here before touching thresholds.

- **transit_sec [min, max]**: measure it. Walk from camera A's field of view to
  camera B three times and note wall-clock seconds; take [min-1, max+3] as a
  starting window. Too tight → misses real transitions; too wide → the time
  constraint stops filtering anything.
- **overlap: true** when both cameras see part of the same space (e.g. the
  dining table visible from both the dining and living camera). Overlapping
  pairs allow simultaneous appearances and use the stricter live-match path.
- **bidirectional: false** for one-way paths (e.g. an exit-only corridor).
- Every camera should have at least one link; a camera with no links can only
  match through the global gallery.

Sanity check after startup: `GET /api/status` should list all cameras and the
expected link count.

## 4. Tracker choice (Ultralytics)

`tracking.tracker` selects the Ultralytics built-in tracker:

- `botsort` (default) — ReID-boosted association inside a single camera; better
  under occlusion and crossings. Needs `lap` (already in requirements.txt).
- `bytetrack` — pure IoU-based; lighter, but IDs are lost more easily during
  long occlusions. Use when CPU is tight and scenes are sparse.

Note: the in-camera tracker ID (`track_id`) and the cross-camera `global_id` are
different layers — a person may switch `track_id` inside one camera while
keeping the same `global_id`.

## 5. Floor-plan pose calibration

The rendered position of every person is estimated from their bounding box
inside each camera's FoV fan. Garbage poses → garbage trajectories, so calibrate:

1. Pick a floor plan image (`trajectory.floor_plan_image`) with a known layout.
2. For each camera, set `x`/`y` (where the camera is mounted, normalized 0–1 on
   the image) and `fov_direction` (where it looks: compass string or degrees,
   0 = east/right, 90 = south/down).
3. Set `fov_angle` (60–110° is typical for indoor security cameras) and
   `coverage_radius` (how far the camera sees in normalized distance).
4. Verify live: start the service and open `scripts/trajectories/trajectory_live.png`
   (refreshed every `realtime_interval_sec`). Have someone walk the room and
   confirm the dot follows them plausibly; adjust position/direction until it does.

Shortcut for steps 2–3: the interactive helper does the clicking for you —
click each camera's position, then a point in its viewing direction (any floor
plan works, including the auto-generated grid placeholder that appears when the
configured image is missing):

```bash
python scripts/calibrate_positions.py           # GUI; writes x/y/fov_direction back with a .bak backup
python scripts/calibrate_positions.py --check   # print the current pose table
```

Rendering needs Pillow (`pip install Pillow`) — without it the renderer is
disabled with a warning and `analyze_trajectory` returns no image.

## 6. RTSP performance

Architecture: one reader thread per camera (parallel reads), one shared main
loop for inference + association (serial). Practical implications:

- **frame_skip**: with N cameras at 25fps, start with `frame_skip: 2` (process
  every 3rd frame) — transit events last seconds, not frames.
- **buffer_size: 2** keeps latency low; raise slightly only on very lossy links.
- **Resolution**: use camera sub-streams (720p or less) for tracking; ReID
  quality plateaus well before 4K, and decode cost is the first bottleneck.
- **Auto-reconnect** with exponential backoff (1s → 30s) is built into each
  camera worker; watch `GET /api/status` → `cameras.<id>.connected` /
  `last_frame_age` to spot a flapping camera.
- **Read timeout + stall watchdog**: on startup the service applies (unless the
  env var is already set)
  `OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp|timeout;5000000`, so a dead
  link makes `read()` fail within ~5 s instead of blocking forever. A watchdog
  flags any camera whose state is `connected` but has had no new frame for 10 s
  (`state: "stalled"` in `/api/status`) and requests a reconnect; a 30 s
  health-heartbeat log line reports every camera's state.
- CPU: each 1080p decode + YOLO nano inference is roughly 30–50ms on a modern
  desktop CPU — budget by cameras × frame_skip.

## 7. Event store & memory

- Events are double-written: in memory (recent 10,000) + daily JSONL under
  `scripts/trajectories/events/events_YYYYMMDD.jsonl`.
- `GET /api/events` returns the **latest** `limit` events of the window, not
  the earliest — narrow `since`/`until` instead of paginating.
- The JSONL files are the full audit trail; keep them for retrospective
  analysis, rotate/archive as needed.

## 8. Model weights

- `yolo26n.pt` is **not bundled**; fetch + verify once with
  `python scripts/setup_model.py` (no URLs embedded; SHA-256 checked). A copy
  from elsewhere can be imported first: `--from <path>`.
- OSNet ReID weights are downloaded by torchreid on first use.

## 9. Troubleshooting quick map

| Symptom | Likely cause / fix |
|---|---|
| One person → many global_ids | `reid_threshold` too high, or transit window too tight; also check crops (person too small / blurry) |
| Two people merged into one ID | `reid_threshold` too low; raise toward 0.55 |
| `cross_camera` events missing | topology missing a link, or `transit_sec` window mismatched |
| Positions cluster at wrong spots | floor-plan poses uncalibrated (`camera_positions`) |
| `trajectory_image` empty in analyze response | Pillow missing (a missing/unreadable floor plan no longer blocks rendering — a coordinate-grid placeholder is auto-generated) |
| Person "vanishes" immediately in a camera | camera fps too low vs `LOST_THRESHOLD_SEC` (3s, fixed) or stream flapping — check `cameras.<id>.last_error` |
