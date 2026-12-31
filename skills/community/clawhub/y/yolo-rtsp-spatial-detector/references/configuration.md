# Configuration Reference

All configuration lives in `scripts/settings.json`. The skill is fully
config-driven: detection targets and relationships are declared as data — nothing
about "animal" or "table" is hard-coded.

## settings.json fields

| Field | Description |
|---|---|
| `rtsp_url` | Stream URL. Written by the Agent at startup (from @xpai-camera-control) or passed via `--rtsp`/`--source` |
| `model_path` | `yolo26n.pt` (fast) / `yolo26m.pt` (more accurate) / `yolo26n.onnx` (lightweight). Relative paths resolve against `scripts/` first, then the current working directory. Not bundled — obtain via `setup_model.py` (or `--from <path>` for an existing copy) |
| `backend` | `auto` (default — by file extension: `.onnx` → onnxruntime, `.pt` → ultralytics) / `onnx` / `ultralytics` |
| `input_size` | Fixed square input for the ONNX backend; must match the `--imgsz` used in `export_onnx.py` (default 640) |
| `conf_threshold` | Global confidence threshold. The shipped file uses 0.20 so partially occluded surfaces (measured conf 0.21–0.27) still enter the candidate set; subject quality is gated separately by per-scenario `min_conf` |
| `iou_threshold` | NMS deduplication threshold (ultralytics backend only — the ONNX end-to-end model has NMS baked in) |
| `device` | `""` = auto/CPU; `"0"` = first CUDA GPU |
| `model.profile` | Capability map: `coco` = built-in COCO 80 classes. For custom models use `model.class_names` (see "Custom models") |
| `scenarios` | Array of scenario rules (fields below) |
| `output_dir` | Where screenshots are written (default `./captures`, **relative to the working directory**, not `scripts/`) |
| `frame_skip` | Process 1 of every N+1 frames (0 = no skipping) |
| `save_cooldown` | Global minimum interval between screenshots in seconds (default 10) |
| `buffer_size` | RTSP `CAP_PROP_BUFFERSIZE` (default 2; smaller = lower latency) |
| `downstream_http_url` | If set, each trigger is POSTed there too (HttpSink); empty = file output only |
| `alert_hold` | Seconds a trigger alert stays on the HUD after the subject leaves (default 3.0) |

## scenarios[] fields

Each entry declares one thing to watch. Required: `name`, `subject`, `surface`.

| Field | Description |
|---|---|
| `name` | Scenario identifier (log key, cooldown key, downstream label) |
| `subject` | "Who": class name (`"dog"`), id (`16`), numeric string (`"16"`), or list (`["cat","dog"]`, OR semantics) |
| `surface` | "Where": same accepted forms — the surface/zone object |
| `relationship` | `on_top` / `within` / `body_over` / `on_or_over` (default `on_top`). Unknown names are skipped with a warning at startup |
| `surface_ratio` | Height ratio of the usable top surface within the surface box (0–1, default 0.6) |
| `margin_x_ratio` | Horizontal inward shrink of the surface zone, absorbs perspective skew / over-sized boxes (default 0.0) |
| `margin_y_ratio` | Vertical inward shrink (used by `within`, default 0.0) |
| `min_overlap_ratio` | Min fraction of the subject area overlapping the surface zone (used by `body_over`/`on_or_over`, default 0.25) |
| `min_conf` | Minimum subject confidence (default 0.0) |
| `cooldown` | Per-scenario screenshot cooldown in seconds (0 = fall back to global `save_cooldown`) |
| `enabled` | Whether the scenario participates (default true — handier than deleting while tuning) |

A typo in a class reference or relationship name makes the scenario fail loud and
early at startup (skipped with a warning), not silently at runtime.

## Relationship geometry

Built-in relationships (registered in `geometry.py`; all are extension points):

| Name | Judgment |
|---|---|
| `on_top` | Subject's **bottom-center point** (feet/contact point) falls inside the surface's top zone |
| `body_over` | Subject's **upper-center point** (approx. head) falls inside the zone, OR subject∩zone ≥ `min_overlap_ratio` of the subject area (pawing onto the table with feet still on the floor) |
| `on_or_over` | `on_top` OR `body_over` — recommended for pet scenarios: covers both fully-climbed-on and reaching-over postures |
| `within` | Subject's **center point** falls inside the surface box (shrunk by `margin_x_ratio` / `margin_y_ratio`) — for "person sits in chair", "object in container" |

The "top zone" of a surface box:

```
zone.x1 = surface.x1 + margin_x_ratio * surface.width
zone.x2 = surface.x2 - margin_x_ratio * surface.width
zone.y1 = surface.y1
zone.y2 = surface.y1 + surface_ratio * surface.height
```

`on_top` deliberately uses the feet point so that a pet standing on the floor
next to the table (its feet fall below the table box) does not trigger.
Tuning advice for `surface_ratio` and margins: [tuning.md](tuning.md).

## CLI reference

`python scripts/main.py` — command-line arguments override the corresponding
settings.json entries.

| Argument | Description |
|---|---|
| `--settings PATH` | settings.json path (default `scripts/settings.json`) |
| `--source SRC` | Override video source: `rtsp://...`, webcam index (`0`), or a video file |
| `--rtsp URL` | Override the RTSP URL |
| `--frame-skip N` | Process 1 of every N+1 frames (0 = no skip) |
| `--model PATH` | Override model path, e.g. `yolo26n.pt` or `yolo26n.onnx` |
| `--backend {auto,ultralytics,onnx}` | Force the inference backend |
| `--surface-ratio R` | Default top-zone ratio applied to scenarios that don't set their own (one-shot tuning of all `on_top` scenes) |
| `--conf X` | Override the global confidence threshold |
| `--cooldown SEC` | Min interval between screenshots (falls back to `save_cooldown`) |
| `--list-classes` | Print the model capability table and exit |
| `--show` | OpenCV preview window with HUD overlay |
| `--mjpeg-port PORT` | MJPEG live view (browser or VLC at 127.0.0.1:PORT) |
| `--alert-hold SEC` | How long a trigger alert stays on the HUD |

## Semantic mapping guide

The model recognizes **COCO 80 classes** (print the full capability table with
`python scripts/main.py --list-classes`). Common entries:

| Class | Class | Class | Class |
|---|---|---|---|
| `person` | `cat` | `dog` | `bird` |
| `dining table` | `couch` | `chair` | `bed` |
| `potted plant` | `tv` | `laptop` | `keyboard` |
| `cell phone` | `refrigerator` | `backpack` | `suitcase` |

### Mapping principles

The model only knows "what is in the frame and where" — the Agent decomposes the
user's intent into class + relationship combinations:

| Intent | Mapping |
|---|---|
| "Dog stealing food from the table" | `subject: dog`, `surface: dining table`, `relationship: on_or_over` |
| "Cat entered the bedroom" | `subject: cat`, `surface: bed`, `relationship: on_top` (bed as zone proxy) |
| "Child approaching the pool" | `subject: person`, `surface: <some COCO object marking the area>`, `relationship: within` |
| "Pet chewing cables" | **No `cable` class and no ROI zones exist.** Workaround: pick a proxy surface the pet must occupy (e.g. the table the cable run passes under), or plug in a custom-trained model with a `cable` class |
| "Package taken away" | Beyond spatial capability — suggest an alternative solution (this skill detects presence/spatial relations, not absences) |

### Blind spots

The coarse trigger has deliberate blind spots: a pet lying on the table sleeping
and a pet standing on the table eating produce an identical spatial result. This
is why the Agent's secondary review (see [agent-review.md](agent-review.md)) is
mandatory before notifying the user.

## Custom models

Two ways to run a non-COCO model — then reference its classes by name in
`scenarios`, with zero detector code changes:

1. In `settings.json` (a list where the index is the class id):

```json
"model": { "name": "my_model", "class_names": ["background", "table", "cat", "dog"] }
```

2. Register a profile in `model_catalog.py`:

```python
from model_catalog import register_model, ModelProfile
register_model(ModelProfile("my_model", ["background", "table", "cat", "dog"]))
```

## Backends and lightweight deployment

- **ultralytics** (default for `.pt`): full features, pulls PyTorch (~200MB+
  download, >1GB disk).
- **ONNX + onnxruntime** (default for `.onnx`): zero torch, ~70MB total
  (`opencv-python`, `numpy`, `onnxruntime`). `yolo26n.onnx` is **not bundled**
  either (publishing constraint).
- Generate and verify the `.onnx` from a verified `.pt` (on a machine that has
  torch) — fully local, no URLs involved:

```bash
python scripts/setup_model.py --onnx         # verify .pt -> local export -> semantic-fp check
python scripts/setup_model.py --from <path>  # import an existing verified .pt, then check it
python scripts/export_onnx.py                # equivalent manual export (yolo26n.pt -> yolo26n.onnx)
```

Keep `input_size` in sync with the export `--imgsz`. Verified equivalence: on
the same frames, the ONNX backend matches ultralytics 5/5 detections (IoU ≥ 0.89,
confidence delta ≤ 0.02), ~38ms/frame on CPU (nano model). Note: `cv2.dnn`
cannot replace onnxruntime here — YOLO26's end-to-end head (TopK /
GatherElements ops) produces silently wrong values in `cv2.dnn` (tested).

## New spatial relationships

Relationships are registrable — the geometry is never a closed `if/else`:

```python
from geometry import register_relationship, Box

def is_above(subject: Box, surface: Box, gap: float = 10.0, **_ignored) -> bool:
    return subject.bottom <= surface.y1 - gap

register_relationship("above", is_above)
```

Signature must be `fn(subject, surface, **thresholds) -> bool`; unused
thresholds are absorbed by `**_ignored`. Then use `"relationship": "above"` in a
scenario.

## Downstream integration

`scripts/downstream.py` defines the `Sink` interface; `TriggerEvent` carries the
`relation` (scenario / relationship / subject / surface / on / iou) and the raw
`frame` (BGR `numpy.ndarray`). FileSink is always active; HttpSink is added when
`downstream_http_url` is set. For custom logic (e.g. calling a multimodal API
directly), add a `CallableSink` in `main.py::run`:

```python
from downstream import CallableSink, TriggerEvent

def confirm_with_multimodal(event: TriggerEvent):
    r = event.relation
    ok = my_multimodal_api(event.frame, subject=r.subject.label,
                           surface=r.surface.label, scenario=r.scenario)
    if ok:
        send_alert(f"{r.subject.label} on {r.surface.label} ({r.scenario})")

composite.add(CallableSink(confirm_with_multimodal))
```

`HttpSink` POSTs the saved JPEG (multipart field `image`) plus form metadata
(`timestamp`, `scenario`, `relationship`, `subject`, `subject_conf`, `surface`,
`matched`) to `downstream_http_url`.
