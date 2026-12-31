# Configuration Reference

All configuration lives in `scripts/settings.json`. The service has two modes
sharing this file: `tracking` (ships as default) and `spatial` (fallback of the
sibling `rtsp-spatial-detector` skill).

## Top-level fields

| Field | Mode | Description |
|---|---|---|
| `mode` | both | `tracking` = multi-camera person tracking; `spatial` = single-camera spatial detection |
| `model_path` | both | YOLO weights path. Relative paths resolve against `scripts/` first, then the current working directory. **Weights are not bundled** — run `setup_model.py` once (or `--from <path>` to import an existing verified copy) |
| `conf_threshold` | both | Detection confidence threshold (shipped file: 0.25) |
| `iou_threshold` | both | NMS threshold (0.45) |
| `device` | both | `""` = auto/CPU; `"0"` = first CUDA GPU |
| `model.profile` | both | Capability map: `coco` = built-in COCO 80 classes (custom maps: `model.class_names`) |
| `output_dir` | spatial | Screenshot output for spatial mode (default `./captures`) |
| `frame_skip` | both | Process 1 of every N+1 frames (0 = no skip) |
| `buffer_size` | both | RTSP `CAP_PROP_BUFFERSIZE` per camera (default 2; smaller = lower latency) |
| `downstream_http_url` | spatial | POST triggers to this URL (empty = file output only) |

## cameras[]

Each entry declares one camera. Referenced by `id` from `topology.links`.

| Field | Description |
|---|---|
| `id` | Unique identifier (used in topology, events, floor-plan poses) |
| `name` | Human-readable name |
| `source` | RTSP URL (`rtsp://user:pass@host:554/stream`) or a local video source |
| `description` | Position/coverage notes — used as context for key-node interpretation |

```json
{
  "id": "dining",
  "name": "餐厅",
  "source": "rtsp://192.168.1.101:554/stream",
  "description": "餐厅区域左上角，靠近入户玄关，朝右覆盖餐桌及厨房通道入口"
}
```

## topology.links[]

Which cameras are physically adjacent, and how long walking between them
plausibly takes. This is the backbone of cross-camera association: a
match is only accepted if the transit time falls in the window.

| Field | Description |
|---|---|
| `from` / `to` | Camera ids of an adjacent pair |
| `transit_sec` | `[min, max]` seconds — the plausible time between disappearing from one and appearing in the other |
| `overlap` | `true` when both cameras share fields of view (the same person may appear in both simultaneously) |
| `bidirectional` | Optional, default `true` — whether movement is possible both ways (set `false` for one-way corridors) |

```json
{"from": "dining", "to": "hallway", "transit_sec": [3, 8], "overlap": false}
```

Every camera should be reachable through at least one link; calibration advice
in [tuning.md](tuning.md).

## tracking

Cross-camera association and single-camera tracker settings.

| Field | Default | Description |
|---|---|---|
| `reid_threshold` | `0.45` | OSNet cosine similarity threshold — similarity ≥ this value counts as the same person |
| `gallery_max_age_sec` | `120` | Feature-cache TTL: a person gone longer than this is no longer re-identified from the gallery |
| `tracker` | `botsort` | Ultralytics built-in tracker: `botsort` or `bytetrack` |
| `track_classes` | `["person"]` | Classes to track (resolved against the capability map; anything COCO-valid works) |

Internal association parameters (not exposed in settings.json — edit
`AssociationConfig` in `tracking/cross_camera.py` if needed): appearance weight
0.7, time-reasonableness weight 0.2, topology weight 0.1, new-person ceiling
0.35, overlap-view match threshold 0.55.

## trajectory

Floor-plan rendering and timeline semantics.

| Field | Description |
|---|---|
| `floor_plan_image` | Floor plan image used as the rendering base (relative → resolved against `scripts/`). If the file is missing or unreadable, a labeled coordinate-grid placeholder is generated automatically (with an on-image hint) — rendering never fails for want of a floor plan |
| `camera_positions` | Per-camera pose on the floor plan (see below) |
| `linger_threshold_sec` | Stays longer than this are marked as `linger` nodes (default 8) |
| `vanish_timeout_sec` | Intended as the absence duration after which a vanished track counts as gone (default 30). Currently accepted but not used by the renderer |
| `realtime_interval_sec` | Live trajectory image refresh interval (default 5) |
| `output_dir` | Output root for trajectory images, analysis renders and the event JSONL (relative → resolved against `scripts/`; default `./trajectories`) |
| `render_size` | Output image size `[width, height]` (default `[1200, 900]`) |

### camera_positions.<camera_id>

| Field | Description |
|---|---|
| `x` / `y` | Camera position on the floor plan, normalized 0–1 |
| `fov_direction` | Viewing direction: compass string (`east` / `southeast` / `south` / `southwest` / `west` / `northwest` / `north` / `northeast`) or an angle in degrees (0 = right/east, 90 = down/south) |
| `fov_angle` | Field-of-view angle in degrees (default 90) |
| `coverage_radius` | Fan radius, normalized floor-plan distance (default 0.12) — how far the camera sees |

```json
"camera_positions": {
  "dining": {"x": 0.18, "y": 0.22, "fov_direction": "east", "fov_angle": 90, "coverage_radius": 0.12}
}
```

Positions are estimated from the bounding-box location inside each camera's FoV
fan (frame center → camera position, edges → fan edges). Calibration tips:
[tuning.md](tuning.md).

Interactive calibration helper — click each camera's position, then a point in
its viewing direction (ESC skips the camera, R redoes it; the file is backed up
to `settings.json.bak` before writing back):

```bash
python scripts/calibrate_positions.py            # GUI: two clicks per camera, then write back
python scripts/calibrate_positions.py --check    # print the current pose table and exit
python scripts/calibrate_positions.py --no-gui   # render a calibration grid image only
python scripts/calibrate_positions.py --yes      # skip the confirmation prompt
```

Only `x` / `y` / `fov_direction` are updated; `fov_angle` and `coverage_radius`
are preserved.

## api_server

| Field | Default | Description |
|---|---|---|
| `host` | `127.0.0.1` | Listen address — loopback-only by default |
| `port` | `8765` | Tool API port |

The API has no authentication; keep it on loopback unless the surrounding
network is trusted.

## vlm (optional semantic labeling)

| Field | Default | Description |
|---|---|---|
| `enabled` | `false` | Turn trajectory semantic labeling on |
| `endpoint` | — | OpenAI-compatible `chat/completions` URL (any vision-capable service) |
| `model` | — | Vision model name |
| `api_key_env` | `VLM_API_KEY` | Name of the environment variable holding the key — the key itself is never written into settings.json |
| `timeout_sec` | `60` | Per-call timeout |

When enabled, `analyze_trajectory` (`include_vlm=true`) sends the rendered
trajectory image to this endpoint and writes semantic labels back onto the key
nodes (`vlm_label`) plus a per-person `vlm_summary`. Any failure (missing key,
unreachable endpoint) is logged and the labeling step is skipped — the analysis
itself still completes. Left disabled (default), the step is transparently
bypassed.

## Output layout (tracking mode)

```
scripts/trajectories/
├── trajectory_live.png                  # refreshed every realtime_interval_sec
├── analysis_<scope>_<YYYYmmdd_HHMMSS>.png # one render per analyze call
│                                          #   <scope> = person id or "all"
├── trajectory_<ts>_base.png             # final render at shutdown:
├── trajectory_<ts>_final.png            #   base → (_final when VLM labels applied)
├── trajectory_<ts>.json                 #   annotation dump
└── events/
    └── events_YYYYMMDD.jsonl            # append-only event log (one file per day)
```

## Path resolution summary

| Setting | Relative paths resolve against |
|---|---|
| `model_path` | `scripts/` first, then CWD |
| `trajectory.floor_plan_image` | `scripts/` |
| `trajectory.output_dir` | `scripts/` |
| `output_dir` (spatial mode) | current working directory |

## CLI reference

`python scripts/run.py [args]` (or `python scripts/main.py`, which `run.py`
wraps after setting up `sys.path`). Arguments override settings.json.

| Argument | Description |
|---|---|
| `--settings PATH` | settings.json path (default `scripts/settings.json`) |
| `--mode {spatial,tracking}` | Run mode (default: `mode` field in settings) |
| `--source SRC` | Override video source: `rtsp://...`, webcam index, or video file (spatial mode) |
| `--rtsp URL` | Override the RTSP URL (spatial mode) |
| `--frame-skip N` | Process 1 of every N+1 frames |
| `--model PATH` | Override the model path |
| `--conf X` | Override the confidence threshold |
| `--surface-ratio R` | Default top-zone ratio (spatial mode) |
| `--cooldown SEC` | Screenshot cooldown (spatial mode) |
| `--alert-hold SEC` | HUD alert persistence (spatial mode) |
| `--show` | OpenCV preview window per camera |
| `--mjpeg-port PORT` | MJPEG live view |
| `--list-classes` | Print the capability table and exit |
