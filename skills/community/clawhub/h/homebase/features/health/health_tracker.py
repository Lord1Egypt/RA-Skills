#!/usr/bin/env python3
"""
health_tracker.py — Sick-Kid Medication & Symptom Tracker

Tracks as-needed medication doses, fever readings, and symptoms for each child.
All data stored in household/:
  health_config.json — kid profiles (name, weight) — updatable via WhatsApp
  health_log.json    — chronological event log per child. Append-only. A
                       correction (log_medication with correct_assumed or
                       replace_same_time) takes the old entry's place in the
                       list but carries the old entry, unchanged, in its
                       `corrected_from` list, so nothing recorded is lost.

Privacy: this is children's health data, kept only in local files at mode 600.
Nothing here sends it anywhere; whatever a tool returns enters the calling
agent's model context.

No external dependencies beyond the Python standard library.

Medications supported:
  - Tylenol / acetaminophen: 10–15 mg/kg, every 4h min, max 5 doses/24h
      Children's and Infants': 160 mg / 5 mL (32 mg/mL). The 80 mg / 0.8 mL
      (100 mg/mL) infant drops were withdrawn in the US in 2011.
  - Ibuprofen / Motrin / Advil: 5–10 mg/kg, every 6h min, max 4 doses/24h
      Children's: 100 mg / 5 mL   (20 mg/mL)
      Infants':    50 mg / 1.25 mL (40 mg/mL)

Units: parents give doses in mL; internals store mg. Both always shown in output.
"""
from __future__ import annotations

import json
import math
import os
import re

from utils import write_json_atomic, locked_file
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo


# ─── Paths ─────────────────────────────────────────────────────────────────────

from core.config_loader import SKILL_DIR
HOUSEHOLD_DIR   = os.path.join(SKILL_DIR, "household")
HEALTH_CFG_PATH = os.path.join(HOUSEHOLD_DIR, "health_config.json")
HEALTH_LOG_PATH = os.path.join(HOUSEHOLD_DIR, "health_log.json")


# ─── Timezone helper ───────────────────────────────────────────────────────────

def _tz() -> ZoneInfo:
    try:
        from core.config_loader import config  # noqa: PLC0415
        return ZoneInfo(config.timezone)
    except Exception:
        return ZoneInfo("America/Los_Angeles")


def _now() -> datetime:
    return datetime.now(_tz())


# ─── Medication Definitions ────────────────────────────────────────────────────
#
# Each medication has a `concentrations` dict keyed by variant name.
# "default" points to the variant to use when the parent's phrasing is ambiguous.
# mg_per_ml is the authoritative conversion factor for that variant.

# A dose with no stated amount repeats the last one only within this window.
ASSUME_DOSE_WITHIN_DAYS = 7

MEDICATIONS: dict = {
    "acetaminophen": {
        "canonical":       "Tylenol",
        "dose_min_per_kg": 10,
        "dose_max_per_kg": 15,
        "interval_hours":  4,
        "max_doses_24h":   5,
        "alternate":       "ibuprofen",
        "concentrations": {
            "children": {
                "mg_per_ml": 32.0,           # 160 mg / 5 mL
                "label":     "Children's Tylenol (160mg/5mL)",
                "short":     "Children's",
            },
            # The same strength as Children's since 2011, when the US
            # withdrew the 80 mg/0.8 mL drops. It stays a separate entry so the
            # reply names the bottle the parent said they used.
            "infants": {
                "mg_per_ml": 32.0,           # 160 mg / 5 mL
                "label":     "Infants' Tylenol (160mg/5mL)",
                "short":     "Infants'",
            },
            "default": "children",
        },
        "synonyms": [
            "tylenol", "tylenol kids", "children's tylenol", "childrens tylenol",
            "children tylenol", "kids tylenol", "acetaminophen", "paracetamol",
            "infant tylenol", "infants tylenol", "infants' tylenol", "baby tylenol",
        ],
    },
    "ibuprofen": {
        "canonical":       "Ibuprofen",
        "dose_min_per_kg": 5,
        "dose_max_per_kg": 10,
        "interval_hours":  6,
        "max_doses_24h":   4,
        "alternate":       "acetaminophen",
        "concentrations": {
            "children": {
                "mg_per_ml": 20.0,           # 100 mg / 5 mL
                "label":     "Children's Ibuprofen (100mg/5mL)",
                "short":     "Children's",
            },
            # Twice Children's strength. "infant motrin" used to fall through to
            # the 20 mg/mL default and log every dose at half its real size.
            "infants": {
                "mg_per_ml": 40.0,           # 50 mg / 1.25 mL
                "label":     "Infants' Ibuprofen (50mg/1.25mL)",
                "short":     "Infants'",
            },
            "default": "children",
        },
        "synonyms": [
            "ibuprofen", "motrin", "advil", "children's motrin", "childrens motrin",
            "children motrin", "children's advil", "childrens advil", "children advil",
            "kids motrin", "kids advil", "ibuprofen kids", "infant motrin", "infant advil",
        ],
    },
}


def _normalize_med(name: str) -> Optional[str]:
    """Map any synonym → canonical key ('acetaminophen' or 'ibuprofen').

    Beyond an exact synonym, the input must *contain* a synonym ("Infants'
    Motrin drops"), and only one medicine's. It used to also accept input
    contained *in* a synonym, so "infant" — a strength, not a drug — matched
    "infant tylenol" and was logged as Tylenol. A name that identifies no
    medicine, or both, returns None and nothing is logged.
    """
    nl = name.lower().strip()
    if not nl:
        return None
    for key, med in MEDICATIONS.items():
        if nl == key or nl in med["synonyms"]:
            return key
    found = {key for key, med in MEDICATIONS.items()
             if any(syn in nl for syn in med["synonyms"])}
    return found.pop() if len(found) == 1 else None


def _get_concentration(med_key: str, medication_name: str) -> dict:
    """
    Return the concentration dict for a medication given the parent's phrasing.
    'infant' / 'infants' in the name selects the Infants' variant; everything
    else uses the default (Children's).
    """
    med   = MEDICATIONS[med_key]
    concs = med.get("concentrations", {})
    nl    = medication_name.lower()
    if "infants" in concs and re.search(r"\binfant", nl):
        return concs["infants"]
    return concs.get(concs["default"], {})


def _ml_to_mg(ml: float, conc: dict) -> float:
    return ml * conc["mg_per_ml"]


def _mg_to_ml(mg: float, conc: dict) -> float:
    return mg / conc["mg_per_ml"]


def _fmt_dose(dose_mg: float, dose_ml: Optional[float], conc: dict,
              ml_primary: bool = True) -> str:
    """
    Format a dose for display, always showing both units when possible.
    ml_primary=True  → "5mL (160mg)"  (parent said mL)
    ml_primary=False → "160mg (5mL)"  (parent said mg)
    Falls back to mg-only if no concentration data.
    """
    if dose_ml is not None:
        if ml_primary:
            return f"{_fmt_ml(dose_ml)} ({dose_mg:.0f}mg)"
        return f"{dose_mg:.0f}mg ({_fmt_ml(dose_ml)})"
    if conc:
        ml = _mg_to_ml(dose_mg, conc)
        return f"{dose_mg:.0f}mg ({_fmt_ml(ml)})"
    return f"{dose_mg:.0f}mg"


def _fmt_ml(ml: float) -> str:
    """Format mL cleanly: '5mL' not '5.000mL', '0.8mL' not '0.80000mL'."""
    if ml == int(ml):
        return f"{int(ml)}mL"
    return f"{ml:.1f}mL"


# ─── Config I/O ────────────────────────────────────────────────────────────────

def _read_health_cfg() -> dict:
    """Raw health_config.json — the weights only. Returns {} if absent/corrupt."""
    if not os.path.exists(HEALTH_CFG_PATH):
        return {}
    try:
        with open(HEALTH_CFG_PATH) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _load_cfg() -> dict:
    """Children from config.json, with weights from health_config.json.

    config.json owns *who the children are* (principle 5); health_config.json
    owns only their weights, because those change and are updated from chat via
    update_child_weight.

    This used to read `getattr(config, "family", {}).get("kids", [])`. `Config`
    has no `family` attribute — it exposes `kids` — so the getattr returned {},
    the loop never ran, and every call silently fell through to the
    health_config.json fallback inside a bare `except: pass`. Invisible while
    that file happened to list both kids; a third kid added to config.json
    would have come back "❓ Unknown child" from every dosing tool.
    """
    health_cfg = _read_health_cfg()
    weights    = health_cfg.get("children", {})

    children = {}
    try:
        from core.config_loader import config
        kids = config.kids
    except Exception:
        kids = []

    for kid in kids:
        key = kid.name.lower()
        children[key] = {
            "name":      kid.name,
            "weight_kg": weights.get(key, {}).get("weight_kg", 0.0),
        }

    if children:
        return {"children": children}

    # No configured kids (a bare test fixture, or a half-set-up install):
    # health_config.json is all there is.
    return health_cfg if health_cfg else {"children": {}}


def _save_cfg(cfg: dict) -> None:
    """Merge weights into health_config.json without clobbering the rest.

    _load_cfg returns a SYNTHESIZED view — children from config.json, weights
    from this file — so writing that view back wholesale would delete every
    other per-child field, every other top-level key, and any child not listed
    in config.json. Harmless while the file happens to hold nothing else;
    silent data loss the moment it does.
    """
    raw = _read_health_cfg()
    children = raw.setdefault("children", {})
    for key, entry in (cfg.get("children") or {}).items():
        children.setdefault(key, {}).update(entry)
    write_json_atomic(HEALTH_CFG_PATH, raw)


def _tracked_names() -> str:
    """Return comma-separated display names of configured children."""
    cfg = _load_cfg()
    names = [d["name"] for d in cfg.get("children", {}).values()]
    return ", ".join(names) if names else "no children configured"


def _prefix_matches(nl: str) -> list:
    """Config keys of every child whose name starts with `nl` (2+ chars)."""
    if len(nl) < 2:
        return []
    ch = _load_cfg().get("children", {})
    return [key for key, data in ch.items()
            if key.startswith(nl) or data["name"].lower().startswith(nl)]


def _resolve_child(name: str) -> Optional[str]:
    """
    Return lowercase config key for a child name, or None if not found.
    Tries: exact key match → display name match → an abbreviation that is the
    start of exactly one child's name.

    The abbreviation used to be any shared 3-letter prefix, first child wins:
    with Alex and Alexa, "Ale" (or "Alexis") logged to Alex. A health entry on
    the wrong child is worse than a question, so an abbreviation that fits two
    children resolves to None and `_unknown_child` asks which.
    """
    nl  = name.lower().strip()
    if nl.endswith("'s") or nl.endswith("’s"):
        nl = nl[:-2]
    cfg = _load_cfg()
    ch  = cfg.get("children", {})
    if not ch:
        return None
    if nl in ch:
        return nl
    for key, data in ch.items():
        if data["name"].lower() == nl:
            return key
    matches = _prefix_matches(nl)
    return matches[0] if len(matches) == 1 else None


def _unknown_child(name: str) -> str:
    """The refusal for a name `_resolve_child` could not pin to one child."""
    nl = name.lower().strip()
    matches = _prefix_matches(nl)
    if len(matches) > 1:
        names = " or ".join(_load_cfg()["children"][k]["name"] for k in matches)
        return f"❓ *{name}* could be {names}. Which child? Nothing was logged."
    return f"❓ Unknown child: *{name}*. Tracked: {_tracked_names()}."


# ─── Log I/O ───────────────────────────────────────────────────────────────────

def _load_log() -> dict:
    os.makedirs(HOUSEHOLD_DIR, exist_ok=True)
    if os.path.exists(HEALTH_LOG_PATH):
        with open(HEALTH_LOG_PATH) as f:
            return json.load(f)
    return {}


def _save_log(log: dict) -> None:
    write_json_atomic(HEALTH_LOG_PATH, log)


def _append_event(child_key: str, event: dict,
                  replacing: Optional[dict] = None) -> None:
    # Locked across reload → mutate → save. write_json_atomic prevents a
    # *corrupt* file; it does nothing about a *lost update*, and two doses
    # logged from two chats seconds apart is exactly that race. A dropped dose
    # is a missing entry in the interval check that gates the next one.
    with locked_file(HEALTH_LOG_PATH):
        log = _load_log()
        if child_key not in log:
            log[child_key] = []
        if replacing is not None:
            # The correction takes the old entry's slot, so dose counts and
            # intervals see one dose, not two. The old entry is kept, exactly
            # as recorded, inside the correction: a wrong correction can be
            # traced and undone, and earlier corrections stay with it.
            events = log[child_key]
            history = list(replacing.get("corrected_from", []))
            original = {k: v for k, v in replacing.items() if k != "corrected_from"}
            original["corrected_at"] = datetime.now(timezone.utc).isoformat()
            event = {**event, "corrected_from": history + [original]}
            events[events.index(replacing)] = event
        else:
            log[child_key].append(event)
        _save_log(log)


def _child_events(child_key: str) -> list:
    return _load_log().get(child_key, [])


# ─── Timestamp Helpers ─────────────────────────────────────────────────────────

def _parse_ts(ts_str: Optional[str], past: bool = False) -> datetime:
    """
    Parse a loose timestamp string to a timezone-aware datetime.
    Accepts: None (→ now), ISO strings, "10:00 AM", "10am", "10:00", etc.
    Time-only strings are anchored to today's date — or, with past=True, to
    the most recent such time. A dose, reading or symptom has already
    happened: "11:45 PM" reported at 12:23 AM is last night, not 23 hours from
    now, and a dose logged in the future gates nothing.

    Raises ValueError on anything else. It used to return now instead, so
    "2026-10-22T08:00:00-07:00" — plain datetime.isoformat() output — logged an
    8 AM dose at whatever time the message arrived, and every interval check
    after it was measured from the wrong dose.
    """
    if not ts_str:
        return _now()

    tz  = _tz()
    now = _now()
    s   = ts_str.strip()

    # A bare date is not a dose time; midnight would be a guess.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        try:
            dt = datetime.fromisoformat(s)
        except ValueError:
            pass
        else:
            return dt.astimezone(tz) if dt.tzinfo else dt.replace(tzinfo=tz)

    # "10:30 AM" / "10:30am" / "10:30"
    m = re.match(r"^(\d{1,2}):(\d{2})\s*(am|pm)?$", s, re.IGNORECASE)
    if m:
        h, mn = int(m.group(1)), int(m.group(2))
        ap = (m.group(3) or "").lower()
        if ap == "pm" and h < 12:
            h += 12
        elif ap == "am" and h == 12:
            h = 0
        dt = now.replace(hour=h, minute=mn, second=0, microsecond=0)
        return dt - timedelta(days=1) if past and dt > now else dt

    # "10am" / "10pm" / bare "10"
    m = re.match(r"^(\d{1,2})\s*(am|pm)?$", s, re.IGNORECASE)
    if m:
        h  = int(m.group(1))
        ap = (m.group(2) or "").lower()
        if ap == "pm" and h < 12:
            h += 12
        elif ap == "am" and h == 12:
            h = 0
        dt = now.replace(hour=h, minute=0, second=0, microsecond=0)
        return dt - timedelta(days=1) if past and dt > now else dt

    raise ValueError(f"unrecognised time: {ts_str!r}")


# Time arithmetic happens on UTC; local time is for display only.
#
# A stored timestamp parses back with the fixed offset it was written with.
# "00:30-08:00 + 4h" is the right instant, but formatted with that offset it
# reads 4:30 AM on a night the clocks moved to PDT, where the wall clock says
# 5:30 (March 8, 2026). Adding to a zone-aware local time is no better: Python
# adds to the wall clock, and lands an hour off the other way. So every event
# time goes to UTC on read, every interval is added there, and the formatters
# below convert to the household zone.

def _ev_dt(ev: dict) -> datetime:
    """An event's timestamp as an aware UTC datetime."""
    dt = datetime.fromisoformat(ev["timestamp"])
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_tz())
    return dt.astimezone(timezone.utc)


def _utc(dt: datetime) -> datetime:
    return dt.astimezone(timezone.utc)


def _local(dt: datetime) -> datetime:
    return dt.astimezone(_tz())


def _fmt_time(dt: datetime) -> str:
    """Format as '10:05 AM' in the household's zone."""
    return _local(dt).strftime("%-I:%M %p")


def _fmt_dt_short(dt: datetime) -> str:
    """Format as 'Mar 25, 10:05 AM' in the household's zone."""
    return _local(dt).strftime("%b %-d, %-I:%M %p")


# ─── Medication Lookup Helpers ─────────────────────────────────────────────────

def _last_dose_dt(child_key: str, med_key: str,
                  before: Optional[datetime] = None,
                  inclusive: bool = False,
                  excluding: Optional[dict] = None) -> Optional[datetime]:
    """Return the most recent dose datetime (UTC) for a medication (by
    timestamp, not log order — a backdated entry logged after a live one must
    not be mistaken for the newer dose), or None. With `before`, only doses
    earlier than it count — or at it too, with `inclusive`. `excluding` is an
    entry about to be replaced."""
    latest = None
    for ev in _child_events(child_key):
        if ev == excluding:
            continue
        if ev.get("type") == "medication" and ev.get("medication") == med_key:
            dt = _ev_dt(ev)
            if before is not None and (dt > before if inclusive else dt >= before):
                continue
            if latest is None or dt > latest:
                latest = dt
    return latest


def _doses_in_24h(child_key: str, med_key: str,
                  excluding: Optional[dict] = None,
                  at: Optional[datetime] = None) -> int:
    """Count doses of a medication in the 24 hours up to `at` (default now).
    `excluding` is an entry about to be replaced, so a correction isn't
    counted as a new dose.

    `at` is the dose being entered. Counting back from *now* told a parent
    entering a dose from four days ago that it was "dose #6 in the past 24h",
    and would have passed a crowded day in the past as clear."""
    end    = _utc(at) if at is not None else _utc(_now())
    cutoff = end - timedelta(hours=24)
    count  = 0
    for ev in _child_events(child_key):
        if ev == excluding:
            continue
        if ev.get("type") == "medication" and ev.get("medication") == med_key:
            dt = _ev_dt(ev)
            if dt >= cutoff and (at is None or dt <= end):
                count += 1
    return count


def _dose_to_assume(child_key: str, med_key: str, conc: Optional[dict],
                    ts: datetime) -> Optional[tuple]:
    """
    The (event, datetime) a dose with no stated amount may repeat: the newest
    earlier dose of this medicine, if it is recent and from the same strength.
    A last dose from months ago says nothing about a child who has grown since,
    and the same mL of Infants' ibuprofen is twice the medicine of Children's.
    """
    newest = None
    for ev in _child_events(child_key):
        if ev.get("type") == "medication" and ev.get("medication") == med_key:
            dt = _ev_dt(ev)
            if dt < ts and (newest is None or dt > newest[1]):
                newest = (ev, dt)
    if newest is None or ts - newest[1] > timedelta(days=ASSUME_DOSE_WITHIN_DAYS):
        return None
    if newest[0].get("conc_label") != (conc.get("label") if conc else None):
        return None
    return newest


def _newest_assumed_dose(child_key: str, med_key: str) -> Optional[dict]:
    """The latest dose of this medicine whose amount nobody stated, if any."""
    assumed = [ev for ev in _child_events(child_key)
               if ev.get("medication") == med_key and ev.get("dose_assumed")]
    return max(assumed, key=_ev_dt, default=None)


def _high_fever_readings_24h(child_key: str) -> list:
    """Return list of confirmed fever events ≥103°F in the past 24 hours."""
    cutoff = _utc(_now()) - timedelta(hours=24)
    result = []
    for ev in _child_events(child_key):
        if (ev.get("type") == "fever"
                and not ev.get("subjective", False)
                and (ev.get("temp_f") or 0) >= 103.0):
            if _ev_dt(ev) >= cutoff:
                result.append(ev)
    return result


# ─── Tool: log_medication ──────────────────────────────────────────────────────

def log_medication(
    child: str,
    medication: str,
    dose_mg: Optional[float] = None,
    dose_ml: Optional[float] = None,
    timestamp: Optional[str] = None,
    correct_assumed: bool = False,
    second_dose: bool = False,
    replace_same_time: bool = False,
) -> str:
    """
    Log a medication dose for a child.

    Accepts dose in mg OR mL — converts automatically using standard concentrations:
      - Children's / Infants' Tylenol: 160 mg / 5 mL (32 mg/mL)
      - Children's Ibuprofen:          100 mg / 5 mL (20 mg/mL)
      - Infants' Ibuprofen:            50 mg / 1.25 mL (40 mg/mL)
    Given both, mg and mL must agree or nothing is logged.

    With no amount, repeats a recent dose's and marks the entry `dose_assumed`,
    or asks if there is none to repeat. `correct_assumed` replaces the newest
    assumed entry with the amount given, keeping its time: logging the right
    amount as a new entry would count as a second dose.

    A dose of the same medicine already logged at the same minute is not
    logged again: the same amount is a retry (two caregivers reporting one
    dose), a different amount needs a decision. `replace_same_time` replaces
    that entry; `second_dose` records a genuinely separate administration.

    All safety checks are done in mg. All output shows BOTH units.
    Warnings are advisory: a dose that passes the checks above is logged
    whatever they say.

    Returns WhatsApp-ready response with:
      - ✅ Confirmation with both units
      - ⏰ Next safe window
      - Alternate med availability
      - 💊 Dosage range in both units (if dose missing, too low, or too high)
      - ⚠️ Early-dose warning if given before safe window
    """
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    med_key = _normalize_med(medication)
    if not med_key:
        return (
            f"❓ Unknown medication: *{medication}*.\n"
            "Supported: Tylenol / acetaminophen, Ibuprofen / Motrin / Advil."
        )

    cfg        = _load_cfg()
    child_data = cfg["children"][child_key]
    child_name = child_data["name"]
    weight_kg  = child_data.get("weight_kg") or 0.0
    med        = MEDICATIONS[med_key]
    conc       = _get_concentration(med_key, medication)
    try:
        ts     = _parse_ts(timestamp, past=True)
    except ValueError:
        return f"❓ Couldn't read the time *{timestamp}* — try \"8:30am\" or leave it out for now."
    now        = _now()
    warnings   = []

    # ── Correcting an assumed amount: same dose, same time, new amount ─────────
    corrected: Optional[dict] = None
    if correct_assumed:
        if dose_mg is None and dose_ml is None:
            return f"❓ What was the right amount of {med['canonical']} for {child_name}? Nothing changed."
        corrected = _newest_assumed_dose(child_key, med_key)
        if corrected is None:
            return f"❓ {child_name} has no assumed {med['canonical']} dose to correct. Nothing changed."
        ts = datetime.fromisoformat(corrected["timestamp"])

    # ── No dose at all: repeat a recent one out loud, or ask ──────────────────
    assumed_from: Optional[datetime] = None
    if dose_mg is None and dose_ml is None:
        repeat = _dose_to_assume(child_key, med_key, conc, ts)
        if repeat is None:
            # No example amount: "(e.g. 5mL)" gave the model a number to answer
            # its own question with, and it logged that as the dose (2026-11-02).
            return (
                f"⏸️ Not logged. How much {med['canonical']} did {child_name} get? "
                f"Ask the parent, in mL or mg. Do not fill this in yourself."
            )
        prior, assumed_from = repeat
        dose_ml = prior.get("dose_ml")
        dose_mg = None if dose_ml is not None else prior.get("dose_mg")

    # ── Unit conversion ────────────────────────────────────────────────────────
    # Track which unit the parent originally used so we can format output correctly.
    # ml_primary=True  → parent said mL → display "5mL (160mg)"
    # ml_primary=False → parent said mg → display "160mg (5mL)"
    ml_primary = dose_ml is not None

    for amount in (dose_mg, dose_ml):
        if amount is not None and not (math.isfinite(amount) and amount > 0):
            return f"❓ *{amount}* isn't a dose amount. How much did you give?"

    if dose_ml is not None and dose_mg is not None:
        # Both given: they must agree, or the log records one number and the
        # range check judges the other. "50mL (160mg)" went in unchallenged.
        implied_mg = _ml_to_mg(dose_ml, conc) if conc else None
        if implied_mg is None or abs(implied_mg - dose_mg) > 0.1 * dose_mg:
            got = f" ({_fmt_ml(dose_ml)} of {conc['label']} is {implied_mg:.0f}mg)" if conc else ""
            return (
                f"❓ {_fmt_ml(dose_ml)} and {dose_mg:.0f}mg don't match{got}. "
                f"Which did you give {child_name}?"
            )
    elif dose_ml is not None:
        # Parent gave mL → convert to mg for all safety maths
        if not conc:
            return (
                f"⚠️ Can't convert mL: no concentration data for *{medication}*. "
                f"Please give the dose in mg."
            )
        dose_mg = _ml_to_mg(dose_ml, conc)
    elif dose_mg is not None and dose_ml is None:
        # Parent gave mg → derive mL for display (if we have concentration data)
        if conc:
            dose_ml = _mg_to_ml(dose_mg, conc)

    # ── A dose already logged at this minute ───────────────────────────────────
    # The early-dose check below looks strictly before this dose, so a second
    # report of the same 8:00 dose went in as a new entry with a clean reply,
    # and every count after it was one too high.
    if corrected is None and not second_dose:
        minute = _utc(ts).replace(second=0, microsecond=0)
        same = next((ev for ev in _child_events(child_key)
                     if ev.get("type") == "medication"
                     and ev.get("medication") == med_key
                     and _ev_dt(ev).replace(second=0, microsecond=0) == minute),
                    None)
        if same is not None:
            existing = _fmt_dose(same.get("dose_mg") or 0, same.get("dose_ml"), conc)
            if replace_same_time:
                corrected = same
                ts = datetime.fromisoformat(same["timestamp"])
            elif abs((same.get("dose_mg") or 0) - dose_mg) <= 0.01 * dose_mg:
                return (
                    f"✅ Already logged: {child_name}, {med['canonical']} {existing} "
                    f"at {_fmt_time(ts)}. Nothing added. Only if {child_name} "
                    f"really got a second dose at that time, log it again with "
                    f"second_dose=true."
                )
            else:
                return (
                    f"⏸️ Not logged. {child_name} already has {med['canonical']} "
                    f"{existing} at {_fmt_time(ts)}. Ask which it is: if that "
                    f"entry was wrong, log again with replace_same_time=true; "
                    f"if this was a separate dose, with second_dose=true."
                )

    # ── Early-dose check (advisory) ────────────────────────────────────────────
    # Against the dose before THIS one. A backdated entry compared against a
    # later dose already on the log reported a negative "only -3h ago". A dose
    # at the same minute counts: only `second_dose` gets this far with one.
    last = _last_dose_dt(child_key, med_key, before=ts, inclusive=True,
                         excluding=corrected)
    if last:
        safe_at = last + timedelta(hours=med["interval_hours"])
        if ts < safe_at:
            elapsed     = ts - last
            elapsed_h   = int(elapsed.total_seconds() // 3600)
            elapsed_m   = int((elapsed.total_seconds() % 3600) // 60)
            elapsed_str = f"{elapsed_h}h {elapsed_m}m" if elapsed_m else f"{elapsed_h}h"
            warnings.append(
                f"⚠️ Last {med['canonical']} was only {elapsed_str} ago — "
                f"safe window opens at *{_fmt_time(safe_at)}*"
            )

    # ── Max-doses-per-24h check (advisory) ───────────────────────────────────────
    # In the 24h before THIS dose, which is not the past 24h for a backdated one.
    max_doses_24h = med.get("max_doses_24h")
    if max_doses_24h:
        doses_24h = _doses_in_24h(child_key, med_key, excluding=corrected, at=ts)
        if doses_24h >= max_doses_24h:
            warnings.append(
                f"⚠️ This is dose #{doses_24h + 1} of {med['canonical']} within "
                f"24h — max recommended is {max_doses_24h}/24h."
            )

    # ── Dosage range note (in both units) ──────────────────────────────────────
    dose_note: Optional[str] = None
    if weight_kg:
        min_mg = weight_kg * med["dose_min_per_kg"]
        max_mg = weight_kg * med["dose_max_per_kg"]

        # Build the range string with both units
        if conc:
            min_ml = _mg_to_ml(min_mg, conc)
            max_ml = _mg_to_ml(max_mg, conc)
            range_str = (
                f"{min_mg:.0f}–{max_mg:.0f}mg "
                f"({_fmt_ml(min_ml)}–{_fmt_ml(max_ml)} of {conc['label']})"
            )
        else:
            range_str = f"{min_mg:.0f}–{max_mg:.0f}mg"

        # Format the actual logged dose with both units
        logged_str = _fmt_dose(dose_mg, dose_ml, conc, ml_primary=ml_primary)

        if dose_mg < min_mg:
            # Special case: if parent gave a suspiciously small number (e.g. "5mg"
            # when they likely meant "5mL"), nudge them toward the mL reading.
            if conc and dose_mg < 10 and dose_ml is None:
                # Their "5mg" is tiny — they almost certainly meant 5mL
                intended_ml  = dose_mg          # treat the number as mL
                intended_mg  = _ml_to_mg(intended_ml, conc)
                dose_note = (
                    f"💊 For {child_name} ({weight_kg}kg): safe dose is {range_str}. "
                    f"You gave {logged_str} — that's below the typical range. "
                    f"Did you mean *{_fmt_ml(intended_ml)} ({intended_mg:.0f}mg)*?"
                )
            else:
                dose_note = (
                    f"💊 For {child_name} ({weight_kg}kg): safe dose is {range_str}. "
                    f"You gave {logged_str} — below the typical range. "
                    f"Did you mean *{min_mg:.0f}mg "
                    f"({_fmt_ml(min_ml) if conc else ''})*?"
                    if conc else
                    f"💊 For {child_name} ({weight_kg}kg): safe dose is {range_str}. "
                    f"You gave {logged_str} — below the typical range."
                )
        elif dose_mg > max_mg:
            dose_note = (
                f"⚠️ For {child_name} ({weight_kg}kg): safe dose is {range_str}. "
                f"You gave {logged_str} — *above* the typical range."
            )
        # (In-range: no note unless dose was absent — handled above)
    else:
        # No weight on record — just show what was logged
        pass

    # ── Log the event (ALWAYS — warnings advisory only) ────────────────────────
    _append_event(child_key, {
        "timestamp":  ts.isoformat(),
        "type":       "medication",
        "medication": med_key,
        "canonical":  med["canonical"],
        "dose_mg":    dose_mg,
        "dose_ml":    dose_ml,
        "conc_label": conc.get("label") if conc else None,
        **({"dose_assumed": True} if assumed_from else {}),
    }, replacing=corrected)

    # Where things stand NOW, with this dose on the log. No "next at" once the
    # 24h allowance is used up: the interval alone would announce a window the
    # daily limit has closed.
    at_daily_max = bool(max_doses_24h) and \
        _doses_in_24h(child_key, med_key) >= max_doses_24h

    # ── Next window for this medication ────────────────────────────────────────
    # From the newest dose on the log, not the one just entered: a missed 8 AM
    # dose added after an 11 AM one announced "next at 12 PM".
    next_this     = _last_dose_dt(child_key, med_key) + timedelta(hours=med["interval_hours"])
    next_this_str = _fmt_time(next_this)

    # ── Alternate medication availability ──────────────────────────────────────
    alt_key  = med["alternate"]
    alt_med  = MEDICATIONS[alt_key]
    alt_last = _last_dose_dt(child_key, alt_key)
    alt_max  = alt_med.get("max_doses_24h")
    if alt_max and _doses_in_24h(child_key, alt_key) >= alt_max:
        alt_line = (
            f"{alt_med['canonical']} has already had {alt_max} doses in the past 24h."
        )
    elif alt_last:
        alt_next = alt_last + timedelta(hours=alt_med["interval_hours"])
        if now >= alt_next:
            alt_line = f"{alt_med['canonical']} available *now* if needed."
        else:
            alt_line = (
                f"{alt_med['canonical']} available at "
                f"*{_fmt_time(alt_next)}* if needed."
            )
    else:
        alt_line = (
            f"{alt_med['canonical']} available *now* if needed "
            f"(no recent dose on record)."
        )

    # ── Assemble response ──────────────────────────────────────────────────────
    dose_display = _fmt_dose(dose_mg, dose_ml, conc, ml_primary=ml_primary)

    # Surface concentration variant label for non-default (e.g. Infants' Tylenol)
    conc_note: Optional[str] = None
    if conc:
        default_variant = med["concentrations"]["default"]
        # If the variant name doesn't match the default, flag it
        used_variant = next(
            (k for k, v in med["concentrations"].items()
             if k != "default" and v is conc),
            None,
        )
        if used_variant and used_variant != default_variant:
            conc_note = f"_(using {conc['label']})_"

    lines: list[str] = []

    if warnings:
        lines.extend(warnings)
        lines.append("")

    lines.append(
        f"✅ {'Corrected' if corrected else 'Logged'} {child_name}: "
        f"{med['canonical']} {dose_display} at {_fmt_time(ts)}"
    )
    if assumed_from:
        lines.append(
            f"📝 Amount assumed, same as {_fmt_dt_short(assumed_from)}. "
            f"Reply with the right amount if it was different."
        )
    if not at_daily_max:
        lines.append(f"⏰ Next {med['canonical']} earliest at *{next_this_str}*.")
    lines.append(alt_line)

    if dose_note:
        lines.append(dose_note)

    if conc_note:
        lines.append(conc_note)

    if not warnings and not at_daily_max and not corrected:
        lines.append(f"\nWant a reminder at {next_this_str}? Reply *yes* to set it.")

    return "\n".join(lines)


# ─── Tool: log_fever ──────────────────────────────────────────────────────────

def log_fever(
    child: str,
    temp_f: Optional[float] = None,
    subjective: bool = False,
    timestamp: Optional[str] = None,
) -> str:
    """
    Log a fever reading (confirmed or subjective).

    - Confirmed: temp_f provided, subjective=False
    - Subjective: "feels warm" / "seems feverish" → subjective=True, no temp

    Safety warnings (advisory — always logged):
      - ≥104°F: consider calling pediatrician
      - ≥103°F × 3 readings in 24h: fever elevated for 24h+
    """
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    cfg        = _load_cfg()
    child_name = cfg["children"][child_key]["name"]
    try:
        ts     = _parse_ts(timestamp, past=True)
    except ValueError:
        return f"❓ Couldn't read the time *{timestamp}* — try \"8:30am\" or leave it out for now."

    # Log first so high-fever count includes this reading
    _append_event(child_key, {
        "timestamp":  ts.isoformat(),
        "type":       "fever",
        "temp_f":     temp_f,
        "subjective": subjective,
    })

    warnings: list[str] = []

    if temp_f and temp_f >= 104.0:
        warnings.append(
            "⚠️ High fever — consider calling your pediatrician "
            "if it doesn't come down within an hour."
        )

    if temp_f and temp_f >= 103.0:
        if len(_high_fever_readings_24h(child_key)) >= 3:
            warnings.append(
                "🌡️ Fever has been elevated for over 24h — worth a call to the doctor."
            )

    time_str = _fmt_time(ts)
    if subjective:
        log_line = f"✅ Logged {child_name}: feels warm (unconfirmed fever) at {time_str}"
    elif temp_f:
        log_line = f"✅ Logged {child_name}: {temp_f}°F fever at {time_str}"
    else:
        log_line = f"✅ Logged {child_name}: fever noted at {time_str}"

    lines = [log_line]
    if warnings:
        lines.append("")
        lines.extend(warnings)

    lines.append(
        "\n_Any other symptoms? (vomiting, rash, etc.) — reply if so, no need otherwise._"
    )
    return "\n".join(lines)


# ─── Tool: log_symptom ────────────────────────────────────────────────────────

def log_symptom(
    child: str,
    symptoms: str,
    timestamp: Optional[str] = None,
) -> str:
    """Log a free-text symptom note for a child (vomiting, rash, no appetite, etc.)."""
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    cfg        = _load_cfg()
    child_name = cfg["children"][child_key]["name"]
    try:
        ts     = _parse_ts(timestamp, past=True)
    except ValueError:
        return f"❓ Couldn't read the time *{timestamp}* — try \"8:30am\" or leave it out for now."

    _append_event(child_key, {
        "timestamp": ts.isoformat(),
        "type":      "symptom",
        "symptoms":  symptoms,
    })

    return f"✅ Logged {child_name}: {symptoms} at {_fmt_time(ts)}"


# ─── Tool: update_child_weight ────────────────────────────────────────────────

def update_child_weight(child: str, weight_kg: float) -> str:
    """Update a child's weight in health_config.json."""
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    # Every dose range is weight × mg/kg: a negative weight inverts the range
    # and zero switches the check off, so neither may replace a real one.
    try:
        weight_kg = float(weight_kg)
    except (TypeError, ValueError):
        weight_kg = float("nan")
    if not (math.isfinite(weight_kg) and weight_kg > 0):
        return "❓ That isn't a weight in kg. Nothing changed."

    cfg   = _load_cfg()
    old_w = cfg["children"][child_key].get("weight_kg", "?")
    cfg["children"][child_key]["weight_kg"] = weight_kg
    _save_cfg(cfg)

    child_name = cfg["children"][child_key]["name"]
    return (
        f"✅ Updated *{child_name}'s* weight: {old_w}kg → {weight_kg}kg\n"
        f"_Dosage calculations will now use {weight_kg}kg._"
    )


# ─── Tool: get_health_summary ─────────────────────────────────────────────────

def get_health_summary(child: str, days: int = 3) -> str:
    """
    Generate a clean, doctor-friendly chronological health summary.
    Shows fever readings, medications (with both units), and symptoms grouped by day.
    """
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    cfg        = _load_cfg()
    child_data = cfg["children"][child_key]
    child_name = child_data["name"]
    weight_kg  = child_data.get("weight_kg", "?")
    cutoff     = _utc(_now()) - timedelta(days=days)
    events     = _child_events(child_key)

    dated: list[tuple[datetime, dict]] = []
    for ev in events:
        dt = _ev_dt(ev)
        if dt >= cutoff:
            dated.append((_local(dt), ev))

    if not dated:
        return (
            f"📋 No health events logged for *{child_name}* "
            f"in the past {days} day(s)."
        )

    dated.sort(key=lambda x: x[0])

    by_date: dict = defaultdict(list)
    for dt, ev in dated:
        by_date[dt.strftime("%b %-d")].append((dt, ev))

    med_counts: dict              = {}
    last_fever_reading: Optional[tuple] = None

    start_dt = dated[0][0]
    end_dt   = dated[-1][0]
    period   = (
        start_dt.strftime("%b %-d, %Y")
        if start_dt.date() == end_dt.date()
        else f"{start_dt.strftime('%b %-d')}–{end_dt.strftime('%b %-d, %Y')}"
    )

    lines = [
        f"🏥 *Health Log — {child_name}* ({weight_kg}kg)",
        f"*Period: {period}*",
        "",
    ]

    for date_label, day_events in by_date.items():
        lines.append(f"*{date_label}*")
        for dt, ev in day_events:
            t  = dt.strftime("%-I:%M %p")
            et = ev.get("type", "")

            if et == "fever":
                if ev.get("subjective"):
                    lines.append(f"  {t} — Feels warm (unconfirmed fever)")
                elif ev.get("temp_f"):
                    temp = ev["temp_f"]
                    lines.append(f"  {t} — Fever {temp}°F")
                    last_fever_reading = (dt, temp)
                else:
                    lines.append(f"  {t} — Fever (temp not recorded)")

            elif et == "medication":
                name = ev.get("canonical", ev.get("medication", "Medication"))
                d_mg = ev.get("dose_mg")
                d_ml = ev.get("dose_ml")
                if d_mg and d_ml:
                    ds = f" {d_ml:.0f}mL ({d_mg:.0f}mg)"  if d_ml == int(d_ml) else f" {d_ml:.1f}mL ({d_mg:.0f}mg)"
                elif d_mg:
                    ds = f" {d_mg:.0f}mg"
                else:
                    ds = ""
                assumed = " (amount assumed)" if ev.get("dose_assumed") else ""
                if ev.get("corrected_from"):
                    was = ev["corrected_from"][-1]
                    w_ml, w_mg = was.get("dose_ml"), was.get("dose_mg")
                    was_s = (f"{w_ml:g}mL" if w_ml else f"{w_mg:g}mg" if w_mg
                             else "no amount")
                    assumed += f" (corrected from {was_s})"
                lines.append(f"  {t} — {name}{ds} given{assumed}")
                med_counts[name] = med_counts.get(name, 0) + 1

            elif et == "symptom":
                sym = ev.get("symptoms", "")
                lines.append(f"  {t} — {sym.capitalize()}")

        lines.append("")

    if med_counts:
        med_str = ", ".join(f"{n} ×{c}" for n, c in sorted(med_counts.items()))
        lines.append(f"*Medications given:* {med_str}")

    if last_fever_reading:
        fdt, fval = last_fever_reading
        lines.append(
            f"*Last fever reading:* {fval}°F "
            f"({fdt.strftime('%b %-d, %-I:%M %p')})"
        )

    timing = _dose_timing_lines(child_key)
    if timing:
        lines.extend(["", "*Dose timing now:*", *timing])

    return "\n".join(lines)


def _dose_timing_lines(child_key: str) -> list:
    """
    Where each medicine given in the past 24h stands right now, so a parent who
    asks without logging a dose gets the tracker's numbers, not the model's
    arithmetic ("earliest 5:45 PM" for a window that opened at 5:45 AM).

    A medicine not given in 24h is left out: listing it reads as a prompt to
    give it.
    """
    now   = _now()
    lines = []
    for med_key, med in MEDICATIONS.items():
        doses = _doses_in_24h(child_key, med_key)
        if not doses:
            continue
        line = f"  {med['canonical']}: {doses} of {med['max_doses_24h']} in the past 24h."
        if doses >= med["max_doses_24h"]:
            line += " At the maximum."
        else:
            next_at = _last_dose_dt(child_key, med_key) + timedelta(hours=med["interval_hours"])
            line += f" Earliest next: {'now' if now >= next_at else _fmt_time(next_at)}."
        lines.append(line)
    return lines


# ─── Tool: schedule_medication_reminder ───────────────────────────────────────

def schedule_medication_reminder(
    child: str,
    medication: str,
    remind_at: str,
) -> str:
    """
    Return a structured reminder payload as JSON for the OpenClaw agent to schedule.

    Python does NOT call `at`, does NOT run shell commands, and does NOT send
    WhatsApp messages. The agent turns `suggested_message` into an OpenClaw
    cron job whose announce delivery posts it (workspace AGENTS.md, "Scheduled
    work"). Python returns data; something else delivers (CLAUDE.md rule #2).
    """
    child_key = _resolve_child(child)
    if not child_key:
        return _unknown_child(child)

    med_key = _normalize_med(medication)
    if not med_key:
        return f"❓ Unknown medication: *{medication}*."

    cfg        = _load_cfg()
    child_name = cfg["children"][child_key]["name"]
    med_name   = MEDICATIONS[med_key]["canonical"]
    try:
        ts     = _parse_ts(remind_at)
    except ValueError:
        return f"❓ Couldn't read the time *{remind_at}* — try \"8:30am\" or leave it out for now."
    at_time    = _fmt_time(ts)

    return json.dumps({
        "status":           "reminder_pending",
        "child":            child_name,
        "medication":       med_name,
        "remind_at_human":  at_time,
        "remind_at_iso":    ts.isoformat(),
        "suggested_message": (
            # Written when the reminder is SET, read when it fires. A dose
            # given in between makes any "safe now" false, so it asks for
            # the check instead of vouching for it.
            f"⏰ {child_name}'s {med_name} reminder — check when the last "
            f"dose was before giving another."
        ),
    })
