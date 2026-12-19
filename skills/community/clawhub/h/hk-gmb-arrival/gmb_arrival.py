#!/usr/bin/env python3
"""
Hong Kong Green Minibus Arrival Skill - v1.3.0
"""
import difflib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone


ALLOWED_DOMAINS = frozenset({
    "data.etagmb.gov.hk",
    "data.hkbus.app",
    "hkbus.github.io",
})
_ALLOWED_URL_PATTERNS = (
    re.compile(r"^https://data\.etagmb\.gov\.hk/"),
    re.compile(r"^https://data\.hkbus\.app/"),
    re.compile(r"^https://hkbus\.github\.io/"),
)

BASE = "https://data.etagmb.gov.hk"
ROUTEFARELIST_URL = "https://data.hkbus.app/routeFareList.min.json"
ROUTEFARELIST_FALLBACK = "https://hkbus.github.io/hk-bus-crawling/routeFareList.min.json"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, "data")
os.makedirs(CACHE_DIR, exist_ok=True)

VALID_REGIONS = frozenset({"HKI", "KLN", "NT"})
VALID_DIRECTIONS = frozenset({"1", "2"})
ROUTE_NUMBER_PATTERN = re.compile(r"^[0-9]{1,3}[A-Z]?$")
STOP_NAME_PATTERN = re.compile(r"^[\w\s\u3400-\u9fff\uac00-\ud7af\u3400-\u4dbf.,()\-_/]{1,100}$")
MAX_STOP_NAME_LEN = 100
MAX_CACHE_NAME_LEN = 64
CACHE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]+$")
MAX_CACHE_FILE_SIZE = 1024 * 1024
ROUTE_METADATA_TTL = 24 * 60 * 60
ROUTE_METADATA_FETCH_SIZE = 10 * 1024 * 1024
COMPACT_ROUTE_METADATA_NAME = "route_fare_index.json"

STATUS_EXIT_CODES = {
    "OK": 0,
    "NO_ETA_AVAILABLE": 0,
    "INVALID_INPUT": 1,
    "ROUTE_NOT_FOUND": 1,
    "AMBIGUOUS_ROUTE": 1,
    "AMBIGUOUS_STOP": 1,
    "STOP_NOT_SERVED": 1,
    "UPSTREAM_UNAVAILABLE": 1,
}


def normalize_route(route):
    if not isinstance(route, str):
        return ""
    return route.strip().upper()


def normalize_stop_name(value):
    if not isinstance(value, str):
        return ""
    value = value.strip().lower()
    value = re.sub(r"[\s\.,\(\)\-/]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def structured(status, message, **fields):
    result = {"status": status, "message": message}
    result.update(fields)
    return result


def invalid_input(message="Invalid request parameters.", **fields):
    return structured("INVALID_INPUT", message, **fields)


def upstream_unavailable(message="Live or route metadata is temporarily unavailable.", **fields):
    return structured("UPSTREAM_UNAVAILABLE", message, **fields)


def _validate_url(url):
    if not url or not isinstance(url, str):
        return False
    return any(pattern.match(url) for pattern in _ALLOWED_URL_PATTERNS)


def _sanitize_cache_name(name):
    if not isinstance(name, str):
        return "invalid"
    safe = re.sub(r"[/\\.:]", "_", name)
    safe = re.sub(r"[^a-zA-Z0-9_]", "", safe)
    return (safe[:MAX_CACHE_NAME_LEN] or "cache")


def _validate_cache_data(data):
    return isinstance(data, dict)


def _check_cache_size(path, max_size=MAX_CACHE_FILE_SIZE):
    try:
        return os.path.getsize(path) <= max_size
    except OSError:
        return False


def load_cache(name, default=None, max_size=MAX_CACHE_FILE_SIZE):
    safe_name = _sanitize_cache_name(name)
    path = os.path.join(CACHE_DIR, safe_name)
    if os.path.exists(path):
        if not _check_cache_size(path, max_size):
            print("[WARN] Cache exceeds size limit: %s" % safe_name, file=sys.stderr)
            return default
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if not _validate_cache_data(data):
                print("[WARN] Cache has invalid structure: %s" % safe_name, file=sys.stderr)
                return default
            return data
        except (json.JSONDecodeError, OSError) as exc:
            print("[WARN] Cache read error %s: %s" % (safe_name, exc), file=sys.stderr)
    return default


def save_cache(name, data, max_size=MAX_CACHE_FILE_SIZE):
    safe_name = _sanitize_cache_name(name)
    if not _validate_cache_data(data):
        print("[WARN] Cache save refused: invalid structure %s" % safe_name, file=sys.stderr)
        return False
    try:
        estimated_size = len(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        if estimated_size > max_size:
            print("[WARN] Cache save refused: size limit %s" % safe_name, file=sys.stderr)
            return False
        path = os.path.join(CACHE_DIR, safe_name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        return True
    except OSError as exc:
        print("[WARN] Cache write error %s: %s" % (safe_name, exc), file=sys.stderr)
        return False


def fetch_json(url, cache_name=None, ttl=3600, max_size=MAX_CACHE_FILE_SIZE):
    if not _validate_url(url):
        raise ValueError("URL not in allowlist")

    if cache_name:
        cached = load_cache(cache_name, max_size=max_size)
        if cached:
            timestamp = cached.get("_timestamp", 0)
            if time.time() - timestamp < ttl:
                return cached.get("data")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; OpenClawSkill/1.3.0)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            chunks = []
            total_size = 0
            while True:
                chunk = response.read(8192)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > max_size:
                    raise Exception("Response too large: %d bytes" % total_size)
                chunks.append(chunk)
            raw_data = b"".join(chunks)
            data = json.loads(raw_data.decode("utf-8"))
        if cache_name:
            save_cache(cache_name, {"_timestamp": time.time(), "data": data}, max_size=max_size)
        return data
    except urllib.error.HTTPError as exc:
        raise Exception("HTTP %d fetching %s" % (exc.code, url))
    except urllib.error.URLError as exc:
        raise Exception("Network error fetching %s: %s" % (url, exc.reason))
    except json.JSONDecodeError as exc:
        raise Exception("Invalid JSON fetching %s: %s" % (url, exc))


def _extract_compact_route_index(rfl):
    container = rfl.get("data", rfl)
    route_list = container.get("routeList", {}) if isinstance(container, dict) else {}
    index = {}
    for key, entry in route_list.items():
        if not isinstance(entry, dict) or "gmb" not in entry.get("co", []):
            continue
        route = entry.get("route")
        orig = entry.get("orig", {})
        dest = entry.get("dest", {})
        if not route:
            continue
        route_key = normalize_route(str(route))
        index_key = "%s|%s|%s" % (
            route_key,
            normalize_stop_name(orig.get("en", "")),
            normalize_stop_name(dest.get("en", "")),
        )
        index[index_key] = {
            "route": route_key,
            "orig": {"en": orig.get("en", ""), "zh": orig.get("zh", "")},
            "dest": {"en": dest.get("en", ""), "zh": dest.get("zh", "")},
            "stops": entry.get("stops", {}).get("gmb", []),
            "serviceType": entry.get("serviceType"),
            "gtfsId": entry.get("gtfsId"),
        }
    return index


def get_route_metadata_index():
    cached = load_cache(COMPACT_ROUTE_METADATA_NAME, default=None, max_size=MAX_CACHE_FILE_SIZE)
    fresh = cached and time.time() - cached.get("_timestamp", 0) < ROUTE_METADATA_TTL
    if fresh:
        return cached.get("data", {}), False

    rfl = None
    download_error = None
    for url in (ROUTEFARELIST_URL, ROUTEFARELIST_FALLBACK):
        try:
            rfl = fetch_json(url, ttl=0, max_size=ROUTE_METADATA_FETCH_SIZE)
            break
        except Exception as exc:
            download_error = exc
    if rfl is None:
        if cached:
            return cached.get("data", {}), True
        raise RuntimeError(str(download_error or "Route metadata unavailable"))

    index = _extract_compact_route_index(rfl)
    save_cache(
        COMPACT_ROUTE_METADATA_NAME,
        {"_timestamp": time.time(), "data": index},
        max_size=MAX_CACHE_FILE_SIZE,
    )
    return index, False


def fetch_route_farelist_entry(route, orig_en, dest_en):
    index, stale = get_route_metadata_index()
    key = "%s|%s|%s" % (
        normalize_route(route),
        normalize_stop_name(orig_en),
        normalize_stop_name(dest_en),
    )
    entry = index.get(key)
    if entry:
        entry = dict(entry)
        entry["_stale"] = stale
    return entry


def get_routes_all():
    return fetch_json(BASE + "/route", cache_name="routes_all.json", ttl=3600)


def get_route_details(region, route):
    route = normalize_route(route)
    if region not in VALID_REGIONS or not ROUTE_NUMBER_PATTERN.match(route):
        raise ValueError("Invalid region or route")
    key = "%s_%s" % (region, route)
    cache = load_cache("route_details.json", default={})
    entry = cache.get(key)
    if entry and time.time() - entry.get("_ts", 0) < 300:
        return entry["data"]
    url = "%s/route/%s/%s" % (
        BASE,
        urllib.parse.quote(region),
        urllib.parse.quote(route),
    )
    if not _validate_url(url):
        raise ValueError("Constructed URL not in allowlist")
    data = fetch_json(url)
    cache[key] = {"_ts": time.time(), "data": data}
    save_cache("route_details.json", cache)
    return data


def get_stop_names(stop_id):
    if not stop_id or not str(stop_id).isdigit():
        return None
    stop_id = str(stop_id)
    stop_cache = load_cache("stop_names.json", default={})
    if stop_id in stop_cache:
        return stop_cache[stop_id]
    url = "%s/stop-route/%s" % (BASE, urllib.parse.quote(stop_id))
    if not _validate_url(url):
        raise ValueError("Constructed URL not in allowlist")
    try:
        response = fetch_json(url, ttl=604800)
        data_list = response.get("data", []) if isinstance(response, dict) else []
        if data_list:
            entry = data_list[0]
            names = {
                "en": entry.get("name_en") or "",
                "zh": entry.get("name_tc") or entry.get("name_sc") or "",
            }
            stop_cache[stop_id] = names
            save_cache("stop_names.json", stop_cache)
            return names
    except Exception as exc:
        print("[WARN] Error fetching stop %s: %s" % (stop_id, exc), file=sys.stderr)
        return None
    return None


def get_eta(stop_id):
    if not stop_id or not str(stop_id).isdigit():
        raise ValueError("Invalid stop_id")
    url = "%s/eta/stop/%s" % (BASE, urllib.parse.quote(str(stop_id)))
    if not _validate_url(url):
        raise ValueError("Constructed URL not in allowlist")
    return fetch_json(url, ttl=30)


def search_routes(route):
    route = normalize_route(route)
    if not ROUTE_NUMBER_PATTERN.match(route):
        return invalid_input("Route must use the format 481 or 481A.", route=route)
    try:
        routes_all = get_routes_all()
    except Exception as exc:
        print("[WARN] Route list failure: %s" % exc, file=sys.stderr)
        return upstream_unavailable("Could not load the route list.", route=route)

    regions_data = routes_all.get("data", {}).get("routes", {})
    if not isinstance(regions_data, dict):
        return upstream_unavailable("The route list has an unexpected format.", route=route)
    matches = [region for region, routes in regions_data.items() if route in routes]
    if matches:
        if len(matches) == 1:
            return structured("OK", "Route found.", route=route, found=True, regions=matches)
        return structured(
            "AMBIGUOUS_ROUTE",
            "The route exists in multiple regions.",
            route=route,
            found=True,
            regions=matches,
        )

    all_routes = set()
    for routes in regions_data.values():
        all_routes.update(routes)
    suggestions = difflib.get_close_matches(route, sorted(all_routes), n=5, cutoff=0.6)
    return structured("ROUTE_NOT_FOUND", "Route not found.", route=route, found=False, suggestions=suggestions)


def _extract_route_details(details):
    if not isinstance(details, dict):
        return None, []
    entries = details.get("data", [])
    route_id = None
    directions = []
    for entry in entries:
        if route_id is None and "route_id" in entry:
            route_id = entry.get("route_id")
        if "directions" in entry:
            directions.extend(entry["directions"])
        elif "route_seq" in entry:
            directions.append(entry)
    return route_id, directions


def _resolve_regions(route):
    try:
        routes_all = get_routes_all()
    except Exception as exc:
        print("[WARN] Route list failure: %s" % exc, file=sys.stderr)
        return None, upstream_unavailable("Could not load the route list.", route=normalize_route(route))
    regions_data = routes_all.get("data", {}).get("routes", {})
    if not isinstance(regions_data, dict):
        return None, upstream_unavailable("The route list has an unexpected format.", route=normalize_route(route))
    matches = [region for region, routes in regions_data.items() if normalize_route(route) in routes]
    if not matches:
        return None, structured("ROUTE_NOT_FOUND", "Route not found.", route=normalize_route(route), regions=[])
    if len(matches) > 1:
        return None, structured(
            "AMBIGUOUS_ROUTE",
            "The route exists in multiple regions.",
            route=normalize_route(route),
            regions=matches,
        )
    return matches[0], None


def get_route_info(route, region=None):
    route = normalize_route(route)
    if not ROUTE_NUMBER_PATTERN.match(route):
        return invalid_input("Route must use the format 481 or 481A.", route=route)
    if region is not None:
        region = str(region).strip().upper()
        if region not in VALID_REGIONS:
            return invalid_input("Invalid region.", route=route, region=region)
    else:
        region, error = _resolve_regions(route)
        if error:
            return error

    try:
        details = get_route_details(region, route)
    except Exception as exc:
        print("[WARN] Route details failure: %s" % exc, file=sys.stderr)
        return upstream_unavailable("Could not load route details.", route=route, region=region)

    route_id, directions = _extract_route_details(details)
    if route_id is None or not directions:
        return structured("ROUTE_NOT_FOUND", "Route or direction not found.", route=route, region=region)

    formatted_directions = []
    try:
        metadata_index, stale = get_route_metadata_index()
    except Exception as exc:
        print("[WARN] Route metadata failure: %s" % exc, file=sys.stderr)
        metadata_index, stale = {}, False
        metadata_failed = True
    else:
        metadata_failed = False

    for direction in sorted(directions, key=lambda item: str(item.get("route_seq", ""))):
        seq = str(direction.get("route_seq", ""))
        orig_en = direction.get("orig_en", "")
        dest_en = direction.get("dest_en", "")
        stop_ids = []
        if not metadata_failed:
            key = "%s|%s|%s" % (
                route,
                normalize_stop_name(orig_en),
                normalize_stop_name(dest_en),
            )
            entry = metadata_index.get(key)
            if entry:
                stop_ids = entry.get("stops", [])

        stops = []
        stop_load_failed = False
        for stop_id in stop_ids:
            names = get_stop_names(stop_id)
            if names is None:
                stop_load_failed = True
                continue
            stops.append({
                "id": str(stop_id),
                "en": names.get("en", ""),
                "zhHK": names.get("zh", ""),
            })

        formatted_directions.append({
            "direction": seq,
            "origin": {
                "en": orig_en,
                "zhHK": direction.get("orig_tc", "") or direction.get("orig_sc", ""),
            },
            "destination": {
                "en": dest_en,
                "zhHK": direction.get("dest_tc", "") or direction.get("dest_sc", ""),
            },
            "stops": stops,
        })

    if metadata_failed:
        return upstream_unavailable(
            "Could not load the ordered stop metadata.",
            route=route,
            region=region,
            routeId=route_id,
        )
    if any(len(direction["stops"]) == 0 for direction in formatted_directions):
        if stop_load_failed:
            return upstream_unavailable(
                "Could not load stop names for one or more directions.",
                route=route,
                region=region,
                routeId=route_id,
            )

    result = structured(
        "OK",
        "Route information loaded.",
        route=route,
        region=region,
        routeId=route_id,
        directions=formatted_directions,
    )
    if stale:
        result["usingStaleMetadata"] = True
    return result


def _match_stop(stop_ids, stop_name):
    target = normalize_stop_name(stop_name)
    exact_candidates = []
    normalized_candidates = []
    scored_candidates = []
    load_failed = False

    for stop_id in stop_ids:
        names = get_stop_names(stop_id)
        if names is None:
            load_failed = True
            continue
        raw_en = names.get("en", "")
        raw_zh = names.get("zh", "")
        norm_en = normalize_stop_name(raw_en)
        norm_zh = normalize_stop_name(raw_zh)

        if stop_name.strip() == raw_en or stop_name.strip() == raw_zh:
            exact_candidates.append((stop_id, names))
        if target == norm_en or target == norm_zh:
            normalized_candidates.append((stop_id, names))

        score = 0.0
        for candidate in (raw_en, raw_zh):
            if not candidate:
                continue
            candidate_norm = normalize_stop_name(candidate)
            if target in candidate_norm or candidate_norm in target:
                score = max(score, 0.82)
            score = max(score, difflib.SequenceMatcher(None, target, candidate_norm).ratio())

        if score >= 0.6:
            scored_candidates.append((score, stop_id, names))

    if exact_candidates:
        unique = {(str(sid), name.get("en", ""), name.get("zh", "")): (sid, name)
                  for sid, name in exact_candidates}
        candidates = list(unique.values())
        if len(candidates) == 1:
            return candidates[0], None
        return None, candidates
    if normalized_candidates:
        unique = {(str(sid), name.get("en", ""), name.get("zh", "")): (sid, name)
                  for sid, name in normalized_candidates}
        candidates = list(unique.values())
        if len(candidates) == 1:
            return candidates[0], None
        return None, candidates

    if load_failed:
        return None, "UPSTREAM_UNAVAILABLE"
    if not scored_candidates:
        return None, "STOP_NOT_SERVED"

    scored_candidates.sort(key=lambda item: item[0], reverse=True)
    best_score = scored_candidates[0][0]
    close = [
        (sid, names)
        for score, sid, names in scored_candidates
        if abs(score - best_score) < 0.12
    ]
    unique = {(str(sid), name.get("en", ""), name.get("zh", "")): (sid, name)
              for sid, name in close}
    candidates = list(unique.values())
    if len(candidates) == 1 and best_score >= 0.82:
        return candidates[0], None
    if len(candidates) > 1:
        return None, candidates
    if best_score >= 0.82:
        return candidates[0], None
    return None, "STOP_NOT_SERVED"


def _destination_matches(direction, destination):
    target = normalize_stop_name(destination)
    fields = (
        direction.get("orig_en", ""),
        direction.get("orig_tc", ""),
        direction.get("dest_en", ""),
        direction.get("dest_tc", ""),
    )
    return any(target and target in normalize_stop_name(field) for field in fields)


def get_gmb_arrival(route, direction=None, stop_name=None, region=None):
    route = normalize_route(route)
    if not ROUTE_NUMBER_PATTERN.match(route):
        return invalid_input("Route must use the format 481 or 481A.", route=route)
    if not isinstance(stop_name, str) or not stop_name.strip():
        return invalid_input("Stop name is required.", route=route)
    if len(stop_name) > MAX_STOP_NAME_LEN:
        return invalid_input("Stop name is too long.", route=route)
    if not STOP_NAME_PATTERN.match(stop_name):
        return invalid_input("Stop name contains invalid characters.", route=route)

    if region is None:
        region, error = _resolve_regions(route)
        if error:
            return error
    else:
        region = str(region).strip().upper()
        if region not in VALID_REGIONS:
            return invalid_input("Invalid region.", route=route, region=region)

    try:
        details = get_route_details(region, route)
    except Exception as exc:
        print("[WARN] Route details failure: %s" % exc, file=sys.stderr)
        return upstream_unavailable("Could not load route details.", route=route, region=region)

    route_id, directions = _extract_route_details(details)
    if route_id is None or not directions:
        return structured("ROUTE_NOT_FOUND", "Route or direction not found.", route=route, region=region)

    dir_data = None
    if direction is not None:
        direction = str(direction).strip()
        if direction not in VALID_DIRECTIONS:
            return invalid_input("Direction must be 1 or 2.", route=route, direction=direction)
        for candidate in directions:
            if str(candidate.get("route_seq")) == direction:
                dir_data = candidate
                break
    else:
        matches = [candidate for candidate in directions if _destination_matches(candidate, stop_name)]
        if len(matches) == 1:
            dir_data = matches[0]
            direction = str(dir_data.get("route_seq"))
        elif len(matches) > 1:
            return structured(
                "AMBIGUOUS_ROUTE",
                "The stop name matches multiple directions.",
                route=route,
                region=region,
                candidates=[str(candidate.get("route_seq")) for candidate in matches],
            )

    if not dir_data:
        if direction is not None:
            return structured(
                "ROUTE_NOT_FOUND",
                "Direction not found for this route.",
                route=route,
                region=region,
                direction=direction,
            )
        return structured(
            "AMBIGUOUS_ROUTE",
            "Specify a direction or destination to identify the direction.",
            route=route,
            region=region,
            directions=[
                str(candidate.get("route_seq")) for candidate in directions
            ],
        )

    orig_en = dir_data.get("orig_en", "")
    dest_en = dir_data.get("dest_en", "")
    try:
        route_entry = fetch_route_farelist_entry(route, orig_en, dest_en)
    except Exception as exc:
        print("[WARN] Route metadata failure: %s" % exc, file=sys.stderr)
        return upstream_unavailable("Could not load route metadata.", route=route, region=region)
    if not route_entry:
        return structured(
            "ROUTE_NOT_FOUND",
            "Route metadata is not available for the selected direction.",
            route=route,
            region=region,
            direction=direction,
        )

    stop_ids = route_entry.get("stops", [])
    if not stop_ids:
        return upstream_unavailable(
            "The selected direction has no ordered stop metadata.",
            route=route,
            region=region,
            direction=direction,
        )

    matched, match_result = _match_stop(stop_ids, stop_name)
    if match_result == "UPSTREAM_UNAVAILABLE":
        return upstream_unavailable(
            "Could not load the complete stop list for the selected direction.",
            route=route,
            region=region,
            direction=direction,
        )
    if match_result == "STOP_NOT_SERVED":
        return structured(
            "STOP_NOT_SERVED",
            "The stop is not served by this route and direction.",
            route=route,
            region=region,
            direction=direction,
        )
    if not matched:
        candidates = [
            {"id": str(candidate_id), "en": names.get("en", ""), "zhHK": names.get("zh", "")}
            for candidate_id, names in match_result
        ]
        return structured(
            "AMBIGUOUS_STOP",
            "Several stops match; choose one of the candidates.",
            route=route,
            region=region,
            direction=direction,
            candidates=candidates,
        )

    matched_sid, matched_names = matched
    try:
        eta_data = get_eta(str(matched_sid))
    except Exception as exc:
        print("[WARN] ETA failure: %s" % exc, file=sys.stderr)
        return upstream_unavailable(
            "Could not load live arrival data.",
            route=route,
            region=region,
            direction=direction,
            stop={"id": str(matched_sid), "en": matched_names.get("en", ""), "zhHK": matched_names.get("zh", "")},
        )

    entries = []
    for item in eta_data.get("data", []) if isinstance(eta_data, dict) else []:
        if str(item.get("route_id")) == str(route_id) and str(item.get("route_seq")) == str(direction):
            entries.append(item)
    if not entries:
        return structured(
            "NO_ETA_AVAILABLE",
            "No active arrival data is currently reported.",
            route=route,
            region=region,
            direction=direction,
            stop={"id": str(matched_sid), "en": matched_names.get("en", ""), "zhHK": matched_names.get("zh", "")},
            arrivals=[],
        )

    arrivals = []
    now = datetime.now(timezone(timedelta(hours=8)))
    eta_items = entries[0].get("eta", [])
    for eta_item in eta_items[:3]:
        timestamp = eta_item.get("timestamp")
        time_text = ""
        minutes = None
        if timestamp:
            try:
                eta_dt = datetime.fromisoformat(str(timestamp))
                time_text = eta_dt.strftime("%H:%M")
                if eta_dt.tzinfo is not None:
                    minutes = max(0, int((eta_dt - now).total_seconds() / 60))
            except Exception:
                pass
        if minutes is None:
            diff = eta_item.get("diff")
            if diff is not None:
                try:
                    minutes = max(0, int(diff))
                except (TypeError, ValueError):
                    pass
            if diff is not None and not time_text:
                time_text = now.strftime("%H:%M")
        arrivals.append({
            "time": time_text,
            "minutes": minutes,
            "remarks": eta_item.get("remarks") or "",
        })

    result = structured(
        "OK",
        "Arrival information loaded.",
        route=route,
        region=region,
        direction=direction,
        origin={
            "en": orig_en,
            "zhHK": dir_data.get("orig_tc", "") or dir_data.get("orig_sc", ""),
        },
        destination={
            "en": dest_en,
            "zhHK": dir_data.get("dest_tc", "") or dir_data.get("dest_sc", ""),
        },
        stop={"id": str(matched_sid), "en": matched_names.get("en", ""), "zhHK": matched_names.get("zh", "")},
        arrivals=arrivals,
        source="data.etagmb.gov.hk",
        checkedAt=now.isoformat(timespec="seconds"),
        routeId=route_id,
    )
    if route_entry.get("_stale"):
        result["usingStaleMetadata"] = True
    return result


def main(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv) < 2:
        result = invalid_input("No subcommand supplied.")
        print(json.dumps(result, ensure_ascii=False))
        return STATUS_EXIT_CODES[result["status"]]

    subcmd = argv[1]
    if subcmd == "searchRoutes":
        if len(argv) < 3:
            result = invalid_input("Missing route.")
            print(json.dumps(result, ensure_ascii=False))
            return 1
        result = search_routes(argv[2])
        print(json.dumps(result, ensure_ascii=False))
        return STATUS_EXIT_CODES[result["status"]]

    if subcmd == "getRouteInfo":
        if len(argv) < 3:
            result = invalid_input("Missing route.")
            print(json.dumps(result, ensure_ascii=False))
            return 1
        region = argv[3] if len(argv) > 3 else None
        result = get_route_info(argv[2], region)
        print(json.dumps(result, ensure_ascii=False))
        return STATUS_EXIT_CODES[result["status"]]

    if subcmd == "getGMBArrival":
        if len(argv) < 4:
            result = invalid_input("Missing route or stop name.")
            print(json.dumps(result, ensure_ascii=False))
            return 1
        route = argv[2]
        if len(argv) == 4:
            stop_name = argv[3]
            result = get_gmb_arrival(route, stop_name=stop_name)
        elif len(argv) == 5:
            stop_name = argv[3]
            region_or_direction = argv[4]
            if region_or_direction in VALID_DIRECTIONS:
                result = get_gmb_arrival(route, direction=region_or_direction, stop_name=stop_name)
            elif region_or_direction in VALID_REGIONS:
                result = get_gmb_arrival(route, stop_name=stop_name, region=region_or_direction)
            else:
                result = invalid_input("Invalid region or direction.")
        elif len(argv) >= 6:
            direction = argv[3]
            stop_name = argv[4]
            region = argv[5]
            result = get_gmb_arrival(route, direction, stop_name, region)
        else:
            result = invalid_input("Missing arguments.")
        print(json.dumps(result, ensure_ascii=False))
        return STATUS_EXIT_CODES[result["status"]]

    result = invalid_input("Unknown subcommand: %s" % subcmd)
    print(json.dumps(result, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
