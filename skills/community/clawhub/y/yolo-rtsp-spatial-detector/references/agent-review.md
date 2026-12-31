# Agent Review Guide

The skill is a **coarse trigger + screenshot provider**. The Agent is the
secondary reviewer: it reads the screenshot, makes the fine-grained judgment,
and decides whether the user gets notified.

## What lands on disk

Everything is written under `output_dir` (the shipped settings.json uses
`./captures`, resolved against the process working directory — so run from the
skill directory for a stable location):

```
captures/
├── capture_<YYYYmmdd_HHMMSS>.jpg            raw trigger frame         (FileSink)
├── capture_<YYYYmmdd_HHMMSS>_annotated.jpg  relation drawn on the copy (FileSink)
├── pending/
│   ├── <event_id>.jpg                       annotated frame for review
│   └── <event_id>.json                      event metadata
└── reviewed/
    └── <event_id>.json                      Agent verdict (written back by the Agent)
```

Key points:

- **`pending/<event_id>.jpg` is a single, already-annotated image** — red box =
  subject, blue box = surface, plus all other detected boxes. There is no
  separate raw/annotated pair inside `pending/` (the raw + annotated pair exists
  one level up, written by the FileSink).
- `event_id` is a local timestamp string, e.g. `20260907_143022`.
- `captures/` receives **every** trigger; `pending/` is the review queue the
  Agent should watch.

## Event metadata (pending/<event_id>.json)

| Field | Description |
|---|---|
| `event_id` | Timestamp string identifying the event |
| `created_at` | Unix epoch seconds when the trigger fired |
| `scenario` | Scenario name from `scenarios[]` |
| `relationship` | Relationship that triggered (`on_top` / `body_over` / `on_or_over` / `within`) |
| `subject` | Detected subject class label (e.g. `dog`) |
| `subject_conf` | Subject detection confidence (0–1) |
| `surface` | Detected surface class label (e.g. `dining table`) |
| `suspicious` | Always `true` — the coarse detector only queued this because the relationship matched |

Example:

```json
{
  "scenario": "pet_on_table",
  "relationship": "on_or_over",
  "subject": "dog",
  "subject_conf": 0.82,
  "surface": "dining table",
  "suspicious": true,
  "event_id": "20260907_143022",
  "created_at": 1757234422.0
}
```

## Review loop

1. **Poll** `captures/pending/` for new `<event_id>.json` files.
2. **Read** the matching `<event_id>.jpg` and the metadata.
3. **Judge** against the user's original intent — the metadata says *what the
   coarse detector saw*, not *what is happening*:
   - A dog on the dining table: stealing food (alert) or just lying there (noise)?
   - A cat on the bed: napping (harmless) or something the user explicitly cares about?
   - The person in frame is the owner (identity is not known to this skill) — use
     context and, if needed, ask the user.
4. **Write back** the verdict to `captures/reviewed/<event_id>.json` (optional
   but recommended — the running preview HUD displays it, closing the loop for
   whoever is watching).
5. **Notify** the user only on a confirmed violation, attaching the screenshot.

## Verdict write-back format (reviewed/<event_id>.json)

Use the same `event_id` as the pending file. All fields are optional — write
what applies; the HUD tolerates any subset:

| Field | Type | Description |
|---|---|---|
| `confirmed` | bool | `true` = violation confirmed; `false` = ruled out |
| `verdict` | string | Free-form verdict text (shown when `confirmed` is absent) |
| `reason` | string | One-line rationale (first ~18 chars shown on the HUD) |
| `confidence` | number | Your judgment confidence (0–1, shown as `(0.92)`) |

Example — confirmed:

```json
{
  "confirmed": true,
  "verdict": "猫正在啃咬电线",
  "reason": "嘴部接触线缆，身体前倾姿态",
  "confidence": 0.92
}
```

Example — false positive:

```json
{
  "confirmed": false,
  "reason": "猫只是路过桌边，未接触台面"
}
```

HUD behavior: the newest `reviewed/*.json` whose modification time is *after*
the last trigger submission is displayed; `confirmed: true` renders as
"确认违规", `false` as "已排除，非违规", otherwise the `verdict` text. A verdict
written before the most recent trigger is ignored (stale feedback is not shown
for a fresh screenshot).

## Notification policy

| Outcome | Action |
|---|---|
| Confirmed violation | Notify the user — include the screenshot and a one-line description (what / where / when) |
| False positive | Stay silent. Optionally note it to the user only if they asked for a review log |
| Cannot decide from the screenshot | Do not alert on a guess; mention it as "uncertain" only if the user is actively watching |

Respect a cooldown of your own: the skill already debounces screenshots
(per-scenario `cooldown` / global `save_cooldown`), so do not re-notify for the
same ongoing situation unless the user asked for updates.

## Housekeeping

- `pending/` and `reviewed/` grow without bound. Periodically archive or delete
  processed pairs (keep the ones referenced in user-facing reports).
- If the HUD seems stuck on an old verdict, that is the staleness rule above —
  write a fresh verdict after the newest trigger instead of editing an old file.
