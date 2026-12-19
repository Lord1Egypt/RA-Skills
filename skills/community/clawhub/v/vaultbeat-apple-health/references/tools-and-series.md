# Vaultbeat Apple Health MCP Reference (PyPI 0.9.5)

Exact tool surface, daily metric series, built-in prompts, and workflow examples verified against `vaultbeat-apple-health==0.9.5` on PyPI.

## 1. Read Tools (18)

| Tool | Parameters (PyPI 0.9.5) | Purpose |
|---|---|---|
| `vaultbeat_doctor` | *(none)* | Self-diagnosis: config, private key, relay reachability, live decrypt round-trip, iOS app version check, license status, and per-category availability |
| `list_metric_series` | `partner`, `fresh` | List all 51 daily series accepted by `get_metric` and analysis tools, with units and data counts |
| `get_metric` | `series`, `days`, `aggregation`, `granularity`, `partner`, `fresh`, `since`, `until` | Daily one-number series with server-side `avg`/`sum`/`min`/`max`/`latest` and `day`/`week`/`month`/`weekday` buckets |
| `get_intraday` | `series`, `granularity`, `limit`, `partner`, `fresh`, `since`, `until` | Within-day HRV samples (hourly buckets or raw per-sample; supports `partner=true`) |
| `get_metric_trend` | `series`, `days`, `partner`, `fresh`, `since`, `until` | Deterministic least-squares (OLS) slope, endpoints, and spread |
| `compare_metric_periods` | `series`, `days`, `partner`, `fresh`, `period`, `baseline` | Side-by-side comparison of rolling windows or two named date ranges |
| `correlate_metric_series` | `series_a`, `series_b`, `days`, `partner`, `fresh`, `since`, `until`, `lag_days` | Pearson `r` over paired days with `n_pairs`, optional day lag, and causation caveat |
| `get_sleep_nights` | `limit`, `since`, `until`, `partner`, `fresh` | One compact row per night: bedtime/wake, stages, awakenings, asleep HR/RR, naps |
| `get_sleep_detail` | `limit`, `partner`, `fresh`, `include_timeline`, `since`, `until` | Stage-by-stage timeline and per-stage heart/breathing rate for one or two nights |
| `get_workouts` | `limit`, `partner`, `fresh` | Apple Health workout records: type, duration, calories, distance (supports `partner=true`) |
| `get_strength_log` | `limit`, `limit_days`, `fresh` | Strength-training sessions: exercises, sets, reps, weight per day |
| `get_food_log` | `limit`, `limit_days`, `fresh`, `since`, `until`, `compact` | Daily meal logs with optional macros (`compact=true` for lightweight multi-week reads) |
| `get_symptoms` | `limit`, `partner`, `fresh`, `since`, `until` | Apple Health symptom days (if enabled) alongside self-reported symptom episodes |
| `get_state_of_mind` | `limit`, `since`, `until`, `partner`, `fresh` | Apple Health State of Mind moods plus AI-logged moods, with per-day counts and averages |
| `get_sexual_activity` | `since`, `until`, `limit`, `activity_type`, `partner`, `fresh` | Sexual activity entries (`intercourse` and `masturbation`) merged with Apple Health cycle samples, plus protection-rate aggregates (`partner=true` returns opt-in `intercourse` only) |
| `get_menstrual_cycle` | `limit`, `partner`, `fresh` | Opt-in menstrual cycle samples, reproductive tracking records, and next-period prediction |
| `get_notes` | `limit`, `target_kind`, `partner`, `fresh` | Free-text day annotations with author metadata |
| `get_user_profile` | `fresh` | Owner-only biological sex, age, and height (never shared with a partner; requires iOS app 1.2.9+) |

## 2. Write Tools (17)

All writes are scoped strictly to the owner account paired with this machine; no write tool can modify a partner's account.

| Tool | Parameters (PyPI 0.9.5) | Purpose |
|---|---|---|
| `log_weight_entry` | `weight_kg`, `date` | Record a weigh-in (optional write-back to Apple Health if opt-in toggle is enabled) |
| `log_food_append` | `date`, `meals`, `compact` | Append meals to an existing day without overwriting prior entries (preferred default) |
| `log_food_entry` | `date`, `meals`, `note`, `merge`, `compact` | Record a day's meals (replaces whole day unless `merge` is used) |
| `log_food_batch` | `entries`, `mode`, `compact` | Backfill multiple days of meals in one call (`append` or `replace`) with compact receipts |
| `update_food_item` | `date`, `meal`, `item`, `food`, `portion`, `note`, `kcal`, `proteinGrams`, `fatGrams`, `carbGrams`, `clear_fields` | Edit a single food item in place without rewriting the rest of the day |
| `delete_food_item` | `date`, `meal`, `item` | Remove one food item from a meal without touching other items |
| `log_strength_append` | `date`, `exercises` | Append strength exercises to an existing day without overwriting prior entries (preferred default) |
| `log_strength_entry` | `date`, `exercises`, `note`, `merge` | Record a strength session (replaces whole day unless `merge` is used) |
| `log_symptom` | `symptom_type`, `severity`, `onset_at`, `end_at`, `date`, `display_name`, `body_location`, `triggers`, `note` | Log one self-reported symptom using only user-supplied fields |
| `update_symptom` | `entry_id`, `severity`, `end_at`, `onset_at`, `date`, `symptom_type`, `display_name`, `body_location`, `triggers`, `note` | Update an existing symptom (typically setting `end_at` when it resolves) |
| `delete_symptom` | `entry_id` | Erase a symptom logged by mistake |
| `log_state_of_mind` | `valence`, `labels`, `associations`, `kind`, `logged_at`, `date`, `note` | Log a `momentaryEmotion` or `dailyMood` (optional write-back to Apple Health if enabled) |
| `delete_state_of_mind` | `entry_id` | Erase an AI-recorded mood (iPhone also removes the copy written to Apple Health) |
| `log_sexual_activity` | `activity_type`, `timestamp`, `protection_used`, `protection_type`, `duration_minutes`, `notes` | Record `intercourse` or `masturbation` (`intercourse` syncs to Apple Health only when opt-in write-back is enabled on iOS 1.3.2+; `masturbation` stays strictly in Vaultbeat E2EE) |
| `delete_sexual_activity` | `entry_id` | Erase an AI-recorded sexual activity entry (iPhone also removes any matching sample it wrote to Apple Health) |
| `log_note_append` | `text`, `kind`, `date`, `partner` | Append a line to a day's note (`partner=true` logs a private note about the partner in the owner's account) |
| `log_note` | `text`, `kind`, `date`, `merge`, `partner` | Write a day's free-text note (refuses `kind="mood"`, sleep notes, and cycle notes) |

## 3. Daily Metric Series (51)

Exact series names returned by `list_metric_series` in PyPI `0.9.5`:

- **Activity & Energy (9):** `steps` (`steps`), `distance_meters` (`m`), `active_energy` (`kcal`), `basal_energy` (`kcal`), `total_energy` (`kcal`), `exercise_minutes` (`minutes`), `stand_minutes` (`minutes`), `flights_climbed` (`flights`), `time_in_daylight_minutes` (`minutes`)
- **Heart, Cardiorespiratory & Respiratory (7):** `resting_hr` (`bpm`), `hrv_sdnn` (`ms`), `vo2max` (`mL/kg/min`), `walking_hr_avg` (`bpm`), `hr_recovery_1min` (`bpm`), `spo2_pct` (`%`), `breathing_disturbances` (`count`)
- **Body Composition & Temperature (7):** `weight_kg` (`kg`), `bmi` (`kg/m^2`), `body_fat_percent` (`%`), `lean_body_mass_kg` (`kg`), `wrist_temp` (`C` — absolute asleep skin temperature, not baseline deviation), `body_temp_c` (`C`), `basal_body_temp_c` (`C`)
- **Gait, Mobility & Audio Exposure (7):** `walking_speed_mps` (`m/s`), `walking_step_length_m` (`m`), `walking_asymmetry_pct` (`%`), `walking_double_support_pct` (`%`), `walking_steadiness_pct` (`%`), `env_audio_db` (`dBA`), `headphone_audio_db` (`dBA`)
- **Sleep Architecture, Timing & Asleep Vitals (16):** `sleep_minutes` (`minutes`), `sleep_24h_minutes` (`minutes`), `deep_sleep_minutes` (`minutes`), `deep_sleep_percent` (`%`), `rem_sleep_minutes` (`minutes`), `rem_sleep_percent` (`%`), `core_sleep_minutes` (`minutes`), `awake_in_sleep_minutes` (`minutes`), `awakenings` (`count`), `longest_sleep_bout_minutes` (`minutes`), `sleep_segments` (`count`), `bedtime_minutes` (`minutes from midnight`), `wake_minutes` (`minutes from midnight`), `sleep_midpoint_minutes` (`minutes from midnight`), `sleep_hr_mean` (`bpm`), `sleep_rr_mean` (`breaths/min`)
- **Hydration & Mindfulness (5):** `water_liters` (`L`), `water_refills` (`refills`), `water_container_liters` (`L`), `mindfulness_minutes` (`minutes`), `mindfulness_sessions` (`sessions`)

## 4. Built-In MCP Prompts (8)

- `daily_brief` — Most recent day set against the preceding 14 days
- `sleep_review` — Sleep duration and stages while excluding unmeasured nights
- `energy_balance` — Intake vs. expenditure with partial-coverage days excluded
- `training_block_review` — Strength and cardio volume beside recovery signals
- `cycle_aware_read` — Compare a metric against the same phase of earlier cycles
- `partner_check_in` — Read owner and partner separately without judgement
- `log_from_conversation` — Turn a conversational mention into an accurate entry without inventing fields
- `why_is_this_empty` — Diagnose empty or stale reads (unrecorded, permission, trial/plan boundary, sharing toggle, app version, or initial sync)

## 5. OpenClaw and Gemini CLI Workflow Prompts

### OpenClaw — Scheduled Morning Sleep & HRV Brief

> Call `get_sleep_nights(limit=7)` and `get_metric(['resting_hr', 'hrv_sdnn', 'steps'], days=14)`. Quote `coverage.days_covered` first, note any `excluded_days`, and send a concise 4-line morning brief without inventing readiness scores.

### OpenClaw — Two-Way Chat Logging

> When I message you a meal, strength session, or symptom: read `get_food_log(compact=true)` or `get_symptoms(limit=20)` first, append via `log_food_append` or `log_strength_append`, or close a resolved symptom with `update_symptom(end_at=...)`, and reply with a short receipt.

### OpenClaw — Opt-In Partner Context

> Call `get_sleep_nights(limit=7, partner=true)`, `get_menstrual_cycle(limit=90, partner=true)`, and `get_metric(['resting_hr', 'hrv_sdnn'], days=14, partner=true)`. Report clearly if any category is not shared.

### Gemini CLI — 90-Day Sleep Architecture & Social Jet Lag Review

> Call `get_sleep_nights(limit=90)`, `get_metric(['hrv_sdnn', 'resting_hr'], days=90, granularity='week', aggregation='avg')`, and `get_metric('sleep_midpoint_minutes', days=60, granularity='weekday', aggregation='avg')`. Quote `coverage.days_covered` first.

### Gemini CLI — 14-Day Training & Energy Balance Check

> Call `get_workouts(limit=20)`, `get_strength_log(limit_days=14)`, `get_food_log(compact=true)`, and `get_metric(['active_energy', 'basal_energy', 'total_energy'], days=14)`. Name any `excluded_days` explicitly.
