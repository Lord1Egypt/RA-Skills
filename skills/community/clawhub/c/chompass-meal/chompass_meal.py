#!/usr/bin/env python3
"""chompass-meal: log meals into a Chompass WebDAV sync document from text, photos or voice notes.

Gemini (with Google Search grounding) turns "two eggs on toast and a flat white for
breakfast, a chicken caesar baguette for lunch" -- or a food photo, or a voice note --
into Chompass food entries (breakfast/lunch/dinner/snack, kcal, macros, micronutrients,
ingredient breakdown). Entries are merged into Chompass-sync.json on your WebDAV server
(GET, append, PUT with If-Match); the Chompass app imports them on its next sync.

Subcommands: log, add-json, day, delete, update, remember, memory.
Output is JSON on stdout (meant for an AI agent), errors on stderr with exit code != 0.
Configuration is environment variables, optionally loaded from an env file; see README.

Not affiliated with the Chompass project.
"""

import argparse
import base64
import copy
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

__version__ = "0.4.0"


def _load_env_file():
    """KEY=VALUE lines from $CHOMPASS_MEAL_ENV, ~/.config/chompass-meal/env or /etc/chompass-meal.env.
    Real environment variables win."""
    candidates = [os.environ.get("CHOMPASS_MEAL_ENV"),
                  os.path.expanduser("~/.config/chompass-meal/env"), "/etc/chompass-meal.env"]
    for c in candidates:
        if c and os.path.isfile(c):
            for line in Path(c).read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip().removeprefix("export ").strip(), v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                os.environ.setdefault(k, v)
            return c
    return None


ENV_FILE = _load_env_file()
env = os.environ.get


def _secret(name):
    """$NAME, or the contents of the file named by $NAME_FILE."""
    if env(name):
        return env(name)
    if env(name + "_FILE"):
        return Path(env(name + "_FILE")).read_text().strip()
    return None


def _local_tz():
    if env("CHOMPASS_TZ"):
        return ZoneInfo(env("CHOMPASS_TZ"))
    try:
        link = os.readlink("/etc/localtime")
        return ZoneInfo(link.split("zoneinfo/", 1)[1])
    except (OSError, IndexError, Exception):
        return ZoneInfo("UTC")


TZ = _local_tz()
WEBDAV_URL = env("CHOMPASS_WEBDAV_URL", "")  # full URL of Chompass-sync.json, same as in the app
WEBDAV_USER = env("CHOMPASS_WEBDAV_USER", "")
MODEL = env("CHOMPASS_MODEL", "gemini-3.8-flash")
VERTEX_PROJECT = env("VERTEX_PROJECT", "")
VERTEX_LOCATION = env("VERTEX_LOCATION", "global")
VERTEX_CREDENTIALS = env("GOOGLE_APPLICATION_CREDENTIALS", "")
USER_NAME = env("CHOMPASS_USER_NAME", "")
REGION = env("CHOMPASS_REGION", "")  # e.g. "UK": prefer that country's products and portion norms
STATE = Path(os.path.expanduser(env("CHOMPASS_STATE_DIR", "~/.local/state/chompass-meal")))
MEMORY = STATE / "memory.md"
JOURNAL = STATE / "journal.jsonl"
BACKUPS = STATE / "backups"
KEEP_BACKUPS = int(env("CHOMPASS_KEEP_BACKUPS", "30"))
NOTE = env("CHOMPASS_NOTE", "Logged via chompass-meal")

MEALS = ["breakfast", "lunch", "dinner", "snack", "other"]
DEFAULT_TIMES = {"breakfast": "08:30", "lunch": "13:00", "dinner": "19:30"}
MICROS = [
    "sugar_g", "added_sugar_g", "fiber_g", "saturated_fat_g", "monounsaturated_fat_g",
    "polyunsaturated_fat_g", "trans_fat_g", "cholesterol_mg", "sodium_mg", "potassium_mg",
    "calcium_mg", "iron_mg", "magnesium_mg", "zinc_mg", "vitamin_a_mcg", "vitamin_c_mg",
    "vitamin_d_mcg", "vitamin_b12_mcg", "vitamin_e_mg", "vitamin_k_mcg", "folate_mcg",
    "omega3_g", "caffeine_mg",
]
MACROS = ["calories", "protein_g", "carbs_g", "fat_g"]
NUTRIENTS = MACROS + MICROS


class Fail(Exception):
    pass


# ---------------------------------------------------------------- time helpers

def now_local():
    return datetime.now(TZ)


def stamp(dt=None):
    """UTC timestamp in the app's own format (microseconds, Z suffix)."""
    dt = (dt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def local_to_utc(date_s, time_s):
    local = datetime.strptime(f"{date_s} {time_s}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:00Z")


def resolve_date(s):
    if not s or s == "today":
        return now_local().date().isoformat()
    if s == "yesterday":
        return (now_local().date() - timedelta(days=1)).isoformat()
    datetime.strptime(s, "%Y-%m-%d")
    return s


# ---------------------------------------------------------------- sync document

def _auth():
    pw = _secret("CHOMPASS_WEBDAV_PASSWORD")
    if not WEBDAV_URL or not WEBDAV_USER or not pw:
        raise Fail("Set CHOMPASS_WEBDAV_URL, CHOMPASS_WEBDAV_USER and CHOMPASS_WEBDAV_PASSWORD(_FILE); see README")
    # UTF-8, like the app and curl
    return "Basic " + base64.b64encode(f"{WEBDAV_USER}:{pw}".encode()).decode()


def fetch():
    req = urllib.request.Request(WEBDAV_URL, headers={"Authorization": _auth()})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r), r.headers.get("ETag")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise Fail("No sync document at CHOMPASS_WEBDAV_URL yet: run Sync now in the Chompass app once first")
        raise Fail(f"WebDAV GET failed: HTTP {e.code}")
    except urllib.error.URLError as e:
        raise Fail(f"WebDAV server unreachable: {e.reason}")


def put(doc, etag):
    body = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    headers = {"Authorization": _auth(), "Content-Type": "application/json"}
    if etag:
        headers["If-Match"] = etag.removeprefix("W/")  # If-Match needs a strong validator
    req = urllib.request.Request(WEBDAV_URL, data=body, method="PUT", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:
        if e.code == 412:
            return 412
        raise Fail(f"WebDAV PUT failed: HTTP {e.code}")


def backup(doc):
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    BACKUPS.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = BACKUPS / f"Chompass-sync-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False))
    os.chmod(path, 0o600)
    old = sorted(BACKUPS.glob("Chompass-sync-*.json"))
    for p in old[:-KEEP_BACKUPS]:
        p.unlink()


def modify(mutate):
    """GET, mutate(doc) -> result, PUT If-Match; retry on concurrent change."""
    for _ in range(4):
        doc, etag = fetch()
        if doc.get("export", {}).get("app", "").lower() != "chompass":
            raise Fail("Remote file is not a Chompass sync document")
        before = copy.deepcopy(doc)
        result = mutate(doc)
        if doc == before:
            return result
        backup(before)
        status = put(doc, etag)
        if status in (200, 201, 204):
            return result
        time.sleep(1)
    raise Fail("Sync document kept changing underneath us (412); try again")


def journal(action, payload):
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with JOURNAL.open("a") as f:
        f.write(json.dumps({"at": stamp(), "action": action, **payload}, ensure_ascii=False) + "\n")


def live(entries):
    return [e for e in entries if not e.get("deleted_at")]


def day_entries(doc, date_s):
    rows = [e for e in live(doc.get("food_entries", [])) if entry_local_date(e) == date_s]
    rows.sort(key=lambda e: (MEALS.index(e.get("meal_type")) if e.get("meal_type") in MEALS else 9,
                             e.get("timestamp") or ""))
    return rows


def entry_local_date(e):
    ts = e.get("timestamp")
    if ts:
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ).date().isoformat()
        except ValueError:
            pass
    return e.get("date")


def entry_local_time(e):
    ts = e.get("timestamp")
    if ts:
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ).strftime("%H:%M")
        except ValueError:
            pass
    return e.get("time")


def totals(rows):
    out = {}
    for k in ["calories", "protein_g", "carbs_g", "fat_g", "fiber_g"]:
        out[k] = round(sum((r.get(k) or 0) for r in rows), 1)
    out["calories"] = int(out["calories"])
    by_meal = {}
    for r in rows:
        m = r.get("meal_type") or "other"
        by_meal[m] = by_meal.get(m, 0) + int(r.get("calories") or 0)
    out["by_meal_kcal"] = by_meal
    return out


def summary(e):
    return {
        "id": e["id"], "meal": e.get("meal_type"), "time": entry_local_time(e), "name": e.get("name"),
        "emoji": e.get("emoji"), "grams": e.get("quantity_g"), "kcal": e.get("calories"),
        "protein_g": e.get("protein_g"), "carbs_g": e.get("carbs_g"), "fat_g": e.get("fat_g"),
    }


# ---------------------------------------------------------------- entry building

def num(v, digits=2):
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f < 0:
        return None
    return round(f, digits)


def build_constituent(c):
    out = {"name": str(c.get("name") or "Item")[:120], "emoji": c.get("emoji") or None}
    out["quantity_g"] = num(c.get("quantity_g"))
    out["calories"] = int(round(num(c.get("calories")) or 0))
    for k in NUTRIENTS[1:]:
        out[k] = num(c.get(k))
    unit, qty = c.get("serving_unit"), num(c.get("serving_quantity"))
    if unit and qty and out["quantity_g"]:
        out["serving_unit_options"] = [{"unit": unit, "grams_per_unit": round(out["quantity_g"] / qty, 2), "quantity": qty}]
        out["selected_serving_unit"], out["selected_serving_quantity"] = unit, qty
    else:
        out["serving_unit_options"] = []
        out["selected_serving_unit"], out["selected_serving_quantity"] = ("g", out["quantity_g"]) if out["quantity_g"] else (None, None)
    return out


def build_entry(item, default_date):
    meal = (item.get("meal_type") or "other").lower()
    if meal not in MEALS:
        meal = "other"
    date_s = item.get("date") or default_date
    resolve_date(date_s)
    time_s = item.get("time") or DEFAULT_TIMES.get(meal) or now_local().strftime("%H:%M")
    datetime.strptime(time_s, "%H:%M")
    name = str(item.get("name") or "").strip()
    if not name:
        raise Fail("Item without a name")

    constituents = [build_constituent(c) for c in (item.get("constituents") or []) if c.get("name")]
    e = {
        "id": str(uuid.uuid4()), "updated_at": stamp(), "deleted_at": None,
        "name": name[:160], "emoji": item.get("emoji") or "🍽️",
        "date": date_s, "time": time_s, "timestamp": local_to_utc(date_s, time_s),
        "meal_type": meal, "quantity_g": num(item.get("quantity_g")),
    }
    for k in NUTRIENTS:
        e[k] = num(item.get(k))
    if len(constituents) > 1:
        # Keep the dish total consistent with its parts, as the app does.
        for k in NUTRIENTS:
            vals = [c.get(k) for c in constituents if c.get(k) is not None]
            if vals:  # an ingredient with no value contributes none (water has no fibre)
                e[k] = round(sum(vals), 2)
        if all(c.get("quantity_g") for c in constituents):
            e["quantity_g"] = round(sum(c["quantity_g"] for c in constituents), 1)
    e["calories"] = int(round(e["calories"] or 0))
    for k in ["protein_g", "carbs_g", "fat_g"]:
        e[k] = e[k] if e[k] is not None else 0.0

    unit, qty = item.get("serving_unit"), num(item.get("serving_quantity"))
    if unit and qty and e["quantity_g"]:
        e["serving_unit_options"] = [{"unit": unit, "grams_per_unit": round(e["quantity_g"] / qty, 2), "quantity": qty}]
        e["selected_serving_unit"], e["selected_serving_quantity"] = unit, qty
    else:
        e["serving_unit_options"] = []
        e["selected_serving_unit"], e["selected_serving_quantity"] = ("g", e["quantity_g"]) if e["quantity_g"] else (None, None)
    e["constituents"] = constituents if len(constituents) > 1 else []
    e["source"] = "ai_estimated"
    note = NOTE
    if item.get("assumptions"):
        note += " | " + str(item["assumptions"])[:300]
    e["note"] = note
    e["recipe_log_id"] = None
    e["grounding"] = None
    return e


# ---------------------------------------------------------------- Gemini

NUTR_PROPS = {k: {"type": "NUMBER", "nullable": True} for k in NUTRIENTS}
CONSTITUENT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "name": {"type": "STRING"}, "emoji": {"type": "STRING"},
        "quantity_g": {"type": "NUMBER"}, "serving_unit": {"type": "STRING"},
        "serving_quantity": {"type": "NUMBER"}, **NUTR_PROPS,
    },
    "required": ["name", "quantity_g", "calories", "protein_g", "carbs_g", "fat_g"],
}
ITEM_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "name": {"type": "STRING"}, "emoji": {"type": "STRING"},
        "meal_type": {"type": "STRING", "enum": MEALS},
        "date": {"type": "STRING", "description": "YYYY-MM-DD, the user's local date"},
        "time": {"type": "STRING", "description": "HH:MM, the user's local time"},
        "quantity_g": {"type": "NUMBER"}, "serving_unit": {"type": "STRING"},
        "serving_quantity": {"type": "NUMBER"}, **NUTR_PROPS,
        "constituents": {"type": "ARRAY", "items": CONSTITUENT_SCHEMA,
                         "description": "Every ingredient of a home-made or mixed dish with its own grams and nutrients. "
                                        "Empty only for a single food or a packaged/chain product with official totals."},
        "kind": {"type": "STRING", "enum": ["single_food", "packaged_or_chain", "mixed_dish"],
                 "description": "mixed_dish = home-made or multi-ingredient; needs constituents"},
        "confidence": {"type": "STRING", "enum": ["high", "medium", "low"]},
        "assumptions": {"type": "STRING",
                        "description": "One short sentence: the portion sizes, recipe and brands you assumed"},
        "sources": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["name", "emoji", "meal_type", "date", "time", "quantity_g", "calories",
                 "protein_g", "carbs_g", "fat_g", "kind", "constituents", "confidence", "assumptions"],
}
RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "items": {"type": "ARRAY", "items": ITEM_SCHEMA},
        "transcript": {"type": "STRING", "description": "Verbatim transcript of any voice note(s); empty if none"},
        "clarifications": {"type": "ARRAY", "items": {"type": "STRING"},
                           "description": "Questions worth asking the user if an estimate is very uncertain"},
    },
    "required": ["items"],
}

SYSTEM = """You are a meticulous nutrition estimator for a person who logs food in the Chompass calorie tracker.
Turn their description of what they ate (typed text, a photo or a voice note) into Chompass food entries.

Rules:
- One entry per dish/drink/product as it would appear in a food diary ("Two eggs on toast" is one entry with
  constituents eggs, bread, butter; a flat white is a separate entry). Do not merge separate dishes.
- meal_type: use what the user says ("for lunch"). Otherwise infer from the time they mention or the time of day:
  before 11:00 breakfast, 11:00-15:00 lunch, 17:00-22:00 dinner, anything else or small between-meal items snack.
- date/time: the user's local time. Use times they state; "this morning" ~08:30, "lunch" ~13:00,
  "dinner" ~19:30, "just now" = the current time. "Yesterday" means the day before today. Never put a meal in the future.
- Branded, chain-restaurant, supermarket or packaged items: USE GOOGLE SEARCH to find the official nutrition
  {region_rule}and put URLs in sources. Generic foods: use standard food composition references and realistic
  portion sizes{region_portions}.
- Use the user's food memory and recent diary: if they say "my usual porridge" or name something they have logged
  before, reuse those portions and values.
- Calories must be consistent with macros (4/4/9 kcal per g protein/carbs/fat, 7 per g alcohol, roughly).
- Fill micronutrients you can reasonably estimate; null when unknown. Units are in the field names.
- constituents are REQUIRED for any home-made, mixed or multi-ingredient dish: list every component with its
  own grams and nutrients, including fats/oils/butter/sauces/cheese. Examples: "granola porridge with Greek
  yogurt" = oats + water + granola + Greek yogurt; "cheese pasta bolognese" = pasta + beef mince + tomato sauce
  + onion + oil + cheese; "side salad" = lettuce + beetroot + cherry tomatoes. The dish totals must equal the
  sum of the constituents. Leave constituents empty only for a single food (a banana, a flat white) or a
  packaged/chain product with official totals (a branded protein bar, a chain-restaurant sandwich).
- assumptions is REQUIRED: one short sentence stating the portion sizes, recipe and brands you assumed.
- serving_unit/serving_quantity describe the natural portion ("slice" x 2, "bowl" x 1, "ml"...).
- quantity_g is total grams (ml for drinks ~= g).
- Be realistic, not optimistic: restaurant portions, cooking oil and butter add up. Do not ask questions unless a
  single item could plausibly vary by more than ~300 kcal; still give your best estimate in that case.
- Names: concise and title-cased like "Chicken Caesar & Bacon Baguette (Pret)". One fitting emoji.
- If the message contains no food or drink at all, return an empty items list.
"""


def system_prompt():
    region_rule = (f"(prefer the {REGION} version of the product and {REGION} chains/supermarkets) "
                   if REGION else "")
    region_portions = f" for {REGION}" if REGION else ""
    s = SYSTEM.replace("{region_rule}", region_rule).replace("{region_portions}", region_portions)
    if USER_NAME:
        s += f"\nThe user's name is {USER_NAME}.\n"
    return s


def _gemini_endpoint():
    """(url, headers) for the Gemini API key route or Vertex AI with a service account."""
    api_key = _secret("GEMINI_API_KEY")
    if api_key:
        return (f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                {"x-goog-api-key": api_key})
    if VERTEX_PROJECT:
        try:
            from google.oauth2 import service_account
            import google.auth
            from google.auth.transport.requests import Request
        except ImportError:
            raise Fail("Vertex AI needs the google-auth package (pip install google-auth requests)")
        scopes = ["https://www.googleapis.com/auth/cloud-platform"]
        if VERTEX_CREDENTIALS:
            creds = service_account.Credentials.from_service_account_file(VERTEX_CREDENTIALS, scopes=scopes)
        else:
            creds, _ = google.auth.default(scopes=scopes)
        creds.refresh(Request())
        host = "aiplatform.googleapis.com" if VERTEX_LOCATION == "global" else f"{VERTEX_LOCATION}-aiplatform.googleapis.com"
        return (f"https://{host}/v1/projects/{VERTEX_PROJECT}/locations/{VERTEX_LOCATION}/"
                f"publishers/google/models/{MODEL}:generateContent",
                {"Authorization": f"Bearer {creds.token}"})
    raise Fail("Set GEMINI_API_KEY (or GEMINI_API_KEY_FILE), or VERTEX_PROJECT for Vertex AI; see README")


def _post_json(url, headers, body, timeout=150):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def gemini(prompt_text, extra_parts=None, retries=2):
    url, headers = _gemini_endpoint()
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt()}]},
        "contents": [{"role": "user", "parts": [{"text": prompt_text}] + list(extra_parts or [])}],
        "tools": [{"googleSearch": {}}],
        "generationConfig": {"responseMimeType": "application/json", "responseSchema": RESPONSE_SCHEMA,
                             "temperature": 0.2},
    }
    last = None
    for attempt in range(retries + 1):
        try:
            status, raw = _post_json(url, headers, body)
        except (urllib.error.URLError, TimeoutError, OSError) as ex:  # network
            last = type(ex).__name__
            time.sleep(2)
            continue
        if status != 200:
            last = f"HTTP {status}"
            if status in (429, 500, 502, 503, 504):
                time.sleep(3 * (attempt + 1))
                continue
            raise Fail(f"Gemini request failed: {last}: {raw[:300].decode(errors='replace')}")
        try:
            cand = json.loads(raw)["candidates"][0]
            text = "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
            parsed = json.loads(text)
        except (KeyError, IndexError, ValueError):
            last = "unparseable response"
            continue
        queries = cand.get("groundingMetadata", {}).get("webSearchQueries", [])
        return parsed, queries
    raise Fail(f"Gemini failed after retries: {last}")


def missing_detail(items):
    problems = []
    for it in items:
        name = it.get("name") or "?"
        parts = [c for c in (it.get("constituents") or []) if c.get("name")]
        if it.get("kind") == "mixed_dish" and len(parts) < 2:
            problems.append(f"'{name}' is a mixed dish but has {len(parts)} constituents (need every ingredient)")
        if not str(it.get("assumptions") or "").strip():
            problems.append(f"'{name}' has no assumptions sentence")
    return problems


def context_block(doc, ref_date):
    lines = []
    if MEMORY.exists():
        lines.append("## The user's food memory (facts they asked to remember)\n" + MEMORY.read_text().strip())
    rows = []
    start = (datetime.strptime(ref_date, "%Y-%m-%d").date() - timedelta(days=14)).isoformat()
    for e in live(doc.get("food_entries", [])):
        d = entry_local_date(e)
        if d and start <= d <= ref_date:
            rows.append((d, entry_local_time(e) or "", e))
    rows.sort(key=lambda x: (x[0], x[1]))
    if rows:
        lines.append("## The user's recent Chompass diary (last 14 days)")
        for d, t, e in rows[-80:]:
            lines.append(f"- {d} {t} {e.get('meal_type')}: {e.get('name')} | {e.get('quantity_g')} g | "
                         f"{e.get('calories')} kcal P{e.get('protein_g')} C{e.get('carbs_g')} F{e.get('fat_g')}")
    favs = [f.get("name") for f in live(doc.get("favorites", [])) if f.get("name")]
    if favs:
        lines.append("## The user's Chompass favourites\n" + ", ".join(favs[:60]))
    today = day_entries(doc, ref_date)
    if today:
        lines.append(f"## Already logged on {ref_date} (do NOT log these again unless the user clearly ate it twice)")
        for e in today:
            lines.append(f"- {entry_local_time(e)} {e.get('meal_type')}: {e.get('name')} ({e.get('calories')} kcal)")
    return "\n\n".join(lines)


# ---------------------------------------------------------------- commands

# Photos and voice notes are only read from these folders (colon-separated). The default is where
# OpenClaw stores inbound chat media; add your agent's media folder if it differs.
MEDIA_DIRS = [Path(os.path.expanduser(p)) for p in env("CHOMPASS_MEDIA_DIRS", "~/.openclaw/media").split(":") if p]
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_EDGE = 1600

PHOTO_RULES = """## Photos
The user attached {n} photo(s) of what they ate (in order, after this text). For each photo:
- Identify every food and drink visible and estimate each portion from visual cues (a dinner plate is ~26-28 cm,
  a fork ~19 cm, a mug ~350 ml, a can 330 ml, a hand ~9 cm wide). Count pieces where you can.
- If a nutrition label, packaging, menu or receipt is visible, read it and use its exact values (per-portion if
  given, otherwise scale per-100 g by the portion). Search for the product by name if the brand is visible.
- Visible oil, butter, dressing and sauce count; also assume typical hidden cooking fat for restaurant food.
- Only log what the user ate: if the caption says they shared it or left some, scale down.
- Their caption (if any) overrides what you see (e.g. "that's 2 slices", "oat milk").
- Unless the caption says otherwise, the meal was eaten just now (current local time); pick meal_type by time.
- In assumptions, say briefly what you saw and the portion you assumed.
"""


VOICE_RULES = """## Voice notes
The user attached {n} voice note(s) (audio, after any photos). First transcribe them verbatim into `transcript`
(food and brand names spelled properly; their recent diary shows brands they use). Then treat what they
say exactly like a typed message: meals, times, brands and amounts they mention all count. If they correct
themselves mid-note ("two, no, three eggs"), use the correction. If the audio has no food in it, return no items.
"""

MAX_AUDIO_BYTES = 20 * 1024 * 1024


def audio_part(path):
    data = path.read_bytes()
    if len(data) > MAX_AUDIO_BYTES:
        raise Fail(f"Audio too large: {path.name}")
    head = data[:12]
    if head.startswith(b"OggS"):
        mime = "audio/ogg"
    elif head.startswith(b"ID3") or head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        mime = "audio/mpeg"
    elif head[4:8] == b"ftyp":
        mime = "audio/mp4"  # m4a/aac voice memos
    elif head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        mime = "audio/wav"
    elif head.startswith(b"fLaC"):
        mime = "audio/flac"
    elif head.startswith(b"\x1aE\xdf\xa3"):
        mime = "audio/webm"
    else:
        raise Fail(f"Not a supported audio file (ogg/opus, mp3, m4a, wav, flac, webm): {path.name}")
    return {"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}}


def resolve_image(ref):
    """Accept a path or an OpenClaw media:// reference; only image files in the media dirs."""
    if ref.startswith("media://"):
        rel = ref[len("media://"):]
        candidates = [d / rel for d in MEDIA_DIRS]
    else:
        candidates = [Path(ref)]
    for p in candidates:
        try:
            real = p.resolve(strict=True)
        except (FileNotFoundError, OSError):
            continue
        if not any(real.is_relative_to(d.resolve()) for d in MEDIA_DIRS if d.exists()):
            raise Fail(f"Media file must be under {', '.join(map(str, MEDIA_DIRS))}: {ref}")
        if real.is_file():
            return real
    raise Fail(f"Media file not found: {ref}")


def image_part(path):
    data = path.read_bytes()
    if len(data) > MAX_IMAGE_BYTES:
        raise Fail(f"Image too large: {path.name}")
    head = data[:12]
    if head.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif head.startswith(b"\x89PNG"):
        mime = "image/png"
    elif head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        mime = "image/webp"
    elif head[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypavif"):
        mime = "image/heic" if b"hei" in head or b"mif1" in head else "image/avif"
    else:
        raise Fail(f"Not a supported image (jpeg/png/webp/heic): {path.name}")
    try:  # downscale big photos: cheaper and just as accurate for portions
        from io import BytesIO
        from PIL import Image, ImageOps
        im = Image.open(BytesIO(data))
        if max(im.size) > MAX_EDGE:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((MAX_EDGE, MAX_EDGE))
            buf = BytesIO()
            im.save(buf, "JPEG", quality=88)
            data, mime = buf.getvalue(), "image/jpeg"
    except Exception:
        pass  # send the original
    return {"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}}


def cmd_log(args):
    text = (args.text if args.text != "-" else sys.stdin.read()) if args.text else ""
    images = [resolve_image(r) for r in (args.image or [])]
    audios = [resolve_image(r) for r in (args.audio or [])]  # same media-dir confinement
    if not text.strip() and not images and not audios:
        raise Fail("Give a description, an --image, an --audio, or a mix")
    parts = [image_part(p) for p in images] + [audio_part(p) for p in audios]
    ref_date = resolve_date(args.date)
    doc, _ = fetch()
    now = now_local()
    prompt = (
        f"Current local time: {now:%A %Y-%m-%d %H:%M} ({TZ.key}).\n"
        f"Default date for this message: {ref_date}"
        f"{' (explicitly chosen; use it for every item)' if args.date else ''}.\n\n"
        f"{context_block(doc, ref_date)}\n\n"
        + (PHOTO_RULES.format(n=len(images)) + "\n" if images else "")
        + (VOICE_RULES.format(n=len(audios)) + "\n" if audios else "")
        + f"## The user's message\n{text.strip() or '(no typed text; see attachments)'}"
    )
    result, queries = gemini(prompt, parts)
    problems = missing_detail(result.get("items") or [])
    if problems:
        # One repair pass: show Gemini its own answer and exactly what is missing.
        repair = (
            f"{prompt}\n\n## Your previous answer\n{json.dumps(result, ensure_ascii=False)}\n\n"
            "## Fix required\nYour previous answer broke the rules:\n- " + "\n- ".join(problems) +
            "\nReturn the complete corrected answer (all items, not just the fixed ones). Keep the same items, "
            "meals, dates and times; break mixed dishes into constituents whose nutrients sum to the dish totals."
        )
        try:
            fixed, more = gemini(repair, parts)
            if len(missing_detail(fixed.get("items") or [])) < len(problems) and fixed.get("items"):
                result, queries = fixed, queries + more
        except Fail:
            pass  # keep the first answer rather than fail the log
    items = result.get("items") or []
    if args.date:
        for it in items:
            it["date"] = ref_date
    entries = [build_entry(it, ref_date) for it in items]
    via = " and ".join(w for w, on in (("a photo", images), ("a voice note", audios)) if on)
    if via:
        for e in entries:
            e["note"] = e["note"].replace(NOTE, f"{NOTE} from {via}", 1)
    # never in the future
    for e in entries:
        ts = datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
        if ts > datetime.now(timezone.utc) + timedelta(minutes=5):
            local = now.strftime("%H:%M")
            e["date"], e["time"] = now.date().isoformat(), local
            e["timestamp"] = local_to_utc(e["date"], local)
    out = {
        "dry_run": bool(args.dry_run), "model": MODEL, "search_queries": queries,
        "transcript": result.get("transcript") or None,
        "entries": [summary(e) | {"confidence": it.get("confidence"), "assumptions": it.get("assumptions"),
                                  "sources": it.get("sources") or []} for e, it in zip(entries, items)],
        "clarifications": result.get("clarifications") or [],
    }
    if not entries:
        out["message"] = "No food or drink found in the message; nothing logged."
        return out
    if args.dry_run:
        out["full_entries"] = entries
        return out

    def mutate(d):
        existing = {e["id"] for e in d["food_entries"]}
        d["food_entries"].extend(e for e in entries if e["id"] not in existing)
        dates = sorted({e["date"] for e in entries})
        return {dt: totals(day_entries(d, dt)) for dt in dates}

    out["day_totals"] = modify(mutate)
    journal("log", {"text": text.strip(), "transcript": result.get("transcript") or "",
                    "images": [str(p) for p in images], "audio": [str(p) for p in audios],
                    "ids": [e["id"] for e in entries]})
    out["note"] = "Saved to the Chompass sync file. The phone shows them after its next sync (Settings > Sync now)."
    return out


def cmd_add_json(args):
    raw = sys.stdin.read() if args.json == "-" else args.json
    items = json.loads(raw)
    if isinstance(items, dict):
        items = [items]
    ref_date = resolve_date(args.date)
    entries = [build_entry(it, ref_date) for it in items]

    def mutate(d):
        d["food_entries"].extend(entries)
        return {dt: totals(day_entries(d, dt)) for dt in sorted({e["date"] for e in entries})}

    tot = modify(mutate)
    journal("add-json", {"ids": [e["id"] for e in entries]})
    return {"entries": [summary(e) for e in entries], "day_totals": tot}


def cmd_day(args):
    date_s = resolve_date(args.date)
    doc, _ = fetch()
    rows = day_entries(doc, date_s)
    return {"date": date_s, "entries": [summary(e) | {"source": e.get("source")} for e in rows],
            "totals": totals(rows)}


def _find(doc, prefix):
    hits = [e for e in live(doc["food_entries"]) if e["id"].startswith(prefix)]
    if not hits:
        raise Fail(f"No live entry with id starting {prefix!r}")
    if len(hits) > 1:
        raise Fail(f"Id prefix {prefix!r} is ambiguous ({len(hits)} entries)")
    return hits[0]


def cmd_delete(args):
    def mutate(d):
        out = []
        for p in args.ids:
            e = _find(d, p)
            e["deleted_at"] = stamp()
            e["updated_at"] = e["deleted_at"]
            out.append(summary(e))
        return out

    deleted = modify(mutate)
    journal("delete", {"ids": [e["id"] for e in deleted]})
    return {"deleted": deleted}


def cmd_update(args):
    patch = json.loads(args.patch)
    allowed = set(NUTRIENTS) | {"name", "emoji", "meal_type", "quantity_g", "date", "time"}
    bad = set(patch) - allowed
    if bad:
        raise Fail(f"Cannot update fields: {sorted(bad)}")

    def mutate(d):
        e = _find(d, args.id)
        old_q = e.get("quantity_g")
        if args.scale_to_grams and "quantity_g" in patch and old_q:
            f = float(patch["quantity_g"]) / float(old_q)
            for k in NUTRIENTS:
                if e.get(k) is not None and k not in patch:
                    e[k] = round(e[k] * f, 2)
            for c in e.get("constituents") or []:
                for k in NUTRIENTS + ["quantity_g"]:
                    if c.get(k) is not None:
                        c[k] = round(c[k] * f, 2)
                c["calories"] = int(round(c.get("calories") or 0))
            if e.get("selected_serving_quantity"):
                e["selected_serving_quantity"] = round(e["selected_serving_quantity"] * f, 2)
        for k, v in patch.items():
            e[k] = v
        if "meal_type" in patch and e["meal_type"] not in MEALS:
            raise Fail("meal_type must be one of " + ", ".join(MEALS))
        if "date" in patch or "time" in patch:
            e["date"] = resolve_date(e.get("date"))
            e["timestamp"] = local_to_utc(e["date"], e.get("time") or "12:00")
        if "constituents" in e and set(patch) & set(NUTRIENTS):
            e["constituents"] = []  # hand-set totals no longer match the parts
        e["calories"] = int(round(e.get("calories") or 0))
        e["source"] = "manually_edited"
        e["updated_at"] = stamp()
        return summary(e)

    updated = modify(mutate)
    journal("update", {"id": updated["id"], "patch": patch})
    return {"updated": updated}


def cmd_remember(args):
    STATE.mkdir(parents=True, exist_ok=True)
    if not MEMORY.exists():
        MEMORY.write_text("")
    with MEMORY.open("a") as f:
        f.write(f"- {args.fact.strip()} (noted {now_local():%Y-%m-%d})\n")
    return {"remembered": args.fact.strip(), "memory_file": str(MEMORY)}


def cmd_memory(_args):
    return {"memory": MEMORY.read_text() if MEMORY.exists() else ""}


def cmd_check(_args):
    """Verify configuration without writing anything."""
    out = {"version": __version__, "env_file": ENV_FILE, "timezone": TZ.key, "model": MODEL,
           "state_dir": str(STATE), "media_dirs": [str(d) for d in MEDIA_DIRS]}
    doc, etag = fetch()
    out["webdav"] = {"ok": True, "format_version": doc.get("export", {}).get("format_version"),
                     "food_entries": len(live(doc.get("food_entries", []))), "etag": bool(etag)}
    if not etag:
        out["webdav"]["warning"] = "server sent no ETag: concurrent edits cannot be detected"
    url, headers = _gemini_endpoint()
    status, raw = _post_json(url, headers, {"contents": [{"role": "user", "parts": [{"text": "Reply with OK"}]}]},
                             timeout=60)
    out["gemini"] = {"ok": status == 200, "route": "vertex" if "aiplatform" in url else "api_key"}
    if status != 200:
        out["gemini"]["error"] = f"HTTP {status}: {raw[:200].decode(errors='replace')}"
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="chompass-meal", description=__doc__.split("\n\n")[0])
    p.add_argument("--version", action="version", version=f"chompass-meal {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("log", help="estimate + log meals from free text ('-' reads stdin) and/or photos")
    s.add_argument("text", nargs="?", default="", help="description or photo caption (optional with --image)")
    s.add_argument("--image", action="append", metavar="PATH",
                   help="food photo: a path or media://inbound/<file> (repeatable, for albums)")
    s.add_argument("--audio", action="append", metavar="PATH",
                   help="voice note: a path or media://inbound/<file>.ogg (repeatable)")
    s.add_argument("--date", help="YYYY-MM-DD, today or yesterday (default: as stated in the text, else today)")
    s.add_argument("--dry-run", action="store_true", help="estimate only, do not write")
    s.set_defaults(fn=cmd_log)
    s = sub.add_parser("add-json", help="log pre-computed items (JSON list, '-' for stdin)")
    s.add_argument("json")
    s.add_argument("--date")
    s.set_defaults(fn=cmd_add_json)
    s = sub.add_parser("day", help="list a day's entries and totals")
    s.add_argument("date", nargs="?", default="today")
    s.set_defaults(fn=cmd_day)
    s = sub.add_parser("delete", help="delete entries by id (prefix ok) via tombstone")
    s.add_argument("ids", nargs="+")
    s.set_defaults(fn=cmd_delete)
    s = sub.add_parser("update", help="patch an entry, e.g. '{\"calories\":450}'")
    s.add_argument("id")
    s.add_argument("patch")
    s.add_argument("--scale-to-grams", action="store_true",
                   help="with quantity_g in the patch, scale all nutrients proportionally")
    s.set_defaults(fn=cmd_update)
    s = sub.add_parser("remember", help="save a food fact (usual portions, brands) used in future estimates")
    s.add_argument("fact")
    s.set_defaults(fn=cmd_remember)
    s = sub.add_parser("memory", help="show remembered food facts")
    s.set_defaults(fn=cmd_memory)
    s = sub.add_parser("check", help="verify WebDAV and Gemini configuration (writes nothing)")
    s.set_defaults(fn=cmd_check)
    args = p.parse_args(argv)
    try:
        print(json.dumps(args.fn(args), ensure_ascii=False, indent=1))
    except Fail as ex:
        print(json.dumps({"error": str(ex)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
