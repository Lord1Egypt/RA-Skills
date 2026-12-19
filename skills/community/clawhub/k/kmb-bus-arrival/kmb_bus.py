#!/usr/bin/env python3
"""KMB bus arrival skill v1.3.1."""

import argparse
import json
import math
import os
import random
import re
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote

import certifi

BASE_URL = "https://data.etabus.gov.hk/v1/transport/kmb"
CACHE_TTL_SECONDS = 30
CACHE_SCHEMA_VERSION = "1"
MAX_API_CALLS = 100
RATE_LIMIT = 10
RATE_WINDOW_SECONDS = 60
REQUEST_TIMEOUT_SECONDS = 5
TOTAL_TIMEOUT_SECONDS = 15
MAX_RETRIES = 2
SCHEMA_VERSION = "1.0"

SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
_api_call_count = 0
_invocation_times: List[float] = []
_request_deadline: Optional[float] = None
_CACHE_ENDPOINTS = {
    "routes": "route/",
    "route_stops": "route-stop/",
    "stops": "stop/",
}
_CACHE_REQUIRED_FIELDS = {
    "routes": ("route", "bound", "service_type", "dest_en"),
    "route_stops": ("route", "bound", "service_type", "seq", "stop"),
    "stops": ("stop", "name_en", "name_tc"),
}


class ApiError(Exception):
    def __init__(self, kind: str, retryable: bool = False):
        super().__init__(kind)
        self.kind = kind
        self.retryable = retryable


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


@dataclass
class CachedDataset:
    data: Optional[List[Dict[str, Any]]]
    stale: bool
    age_seconds: Optional[int]
    error: Optional[str]


@dataclass
class StaticData:
    routes: CachedDataset
    route_stops: CachedDataset
    stops: CachedDataset

    @property
    def complete(self) -> bool:
        return all(
            dataset.data is not None and not dataset.stale
            for dataset in (self.routes, self.route_stops, self.stops)
        )

    @property
    def any_data(self) -> bool:
        return any(
            dataset.data is not None
            for dataset in (self.routes, self.route_stops, self.stops)
        )

    @property
    def stale(self) -> bool:
        return any(
            dataset.stale
            for dataset in (self.routes, self.route_stops, self.stops)
        )

    @property
    def errors(self) -> Dict[str, str]:
        return {
            name: dataset.error
            for name, dataset in (
                ("routes", self.routes),
                ("route_stops", self.route_stops),
                ("stops", self.stops),
            )
            if dataset.error
        }

    @property
    def maximum_age_seconds(self) -> Optional[int]:
        ages = [
            dataset.age_seconds
            for dataset in (self.routes, self.route_stops, self.stops)
            if dataset.age_seconds is not None
        ]
        return max(ages) if ages else None


def _cache_dir() -> Path:
    configured = os.environ.get("KMB_CACHE_DIR")
    if configured:
        return Path(configured)
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        return root / "kmb-bus-arrival" / "cache"
    return Path.home() / ".cache" / "kmb-bus-arrival"


def _reset_api_call_budget() -> None:
    global _api_call_count
    _api_call_count = 0


def _rate_limit_check() -> bool:
    now = time.monotonic()
    _invocation_times[:] = [
        value for value in _invocation_times
        if now - value < RATE_WINDOW_SECONDS
    ]
    if len(_invocation_times) >= RATE_LIMIT:
        return False
    _invocation_times.append(now)
    return True


def _retry_after_seconds(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        return max(
            0.0,
            (retry_at - datetime.now(timezone.utc)).total_seconds(),
        )


def fetch_json(url: str) -> Dict[str, Any]:
    global _api_call_count
    delay = 0.4
    last_error = ApiError("network_error", retryable=True)

    for attempt in range(MAX_RETRIES + 1):
        retry_after_applied = False
        remaining = (
            None if _request_deadline is None
            else _request_deadline - time.monotonic()
        )
        if remaining is not None and remaining <= 0:
            raise ApiError("overall_timeout")
        if _api_call_count >= MAX_API_CALLS:
            raise ApiError("api_call_budget_exceeded")
        _api_call_count += 1
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "kmb-bus-arrival/1.3.1",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=(
                    REQUEST_TIMEOUT_SECONDS
                    if remaining is None
                    else min(REQUEST_TIMEOUT_SECONDS, remaining)
                ),
                context=SSL_CONTEXT,
            ) as response:
                body = response.read().decode("utf-8")
            if not body.strip():
                raise ApiError("empty_response")
            try:
                payload = json.loads(body)
            except json.JSONDecodeError as error:
                raise ApiError("invalid_json") from error
            if (
                not isinstance(payload, dict)
                or not isinstance(payload.get("data"), list)
                or not all(isinstance(row, dict) for row in payload["data"])
            ):
                raise ApiError("invalid_response")
            return payload
        except urllib.error.HTTPError as error:
            retryable = error.code == 429 or error.code >= 500
            last_error = ApiError("http_error", retryable=retryable)
            if not retryable or attempt == MAX_RETRIES:
                raise last_error from error
            retry_after = error.headers.get("Retry-After") if error.headers else None
            retry_seconds = _retry_after_seconds(retry_after)
            if retry_seconds is not None:
                delay = max(delay, retry_seconds)
                retry_after_applied = True
        except urllib.error.URLError as error:
            last_error = ApiError("network_error", retryable=True)
            if attempt == MAX_RETRIES:
                raise last_error from error
        except TimeoutError as error:
            last_error = ApiError("timeout", retryable=True)
            if attempt == MAX_RETRIES:
                raise last_error from error
        except ApiError as error:
            if not error.retryable or attempt == MAX_RETRIES:
                raise
            last_error = error

        remaining = (
            None if _request_deadline is None
            else _request_deadline - time.monotonic()
        )
        if remaining is not None and remaining <= 0:
            raise ApiError("overall_timeout")
        jittered_delay = (
            delay if retry_after_applied
            else delay + random.uniform(0, delay * 0.2)
        )
        time.sleep(
            jittered_delay if remaining is None else min(jittered_delay, remaining)
        )
        delay = min(delay * 2, 2.0)

    raise last_error


def _read_cache(name: str, now: float) -> CachedDataset:
    path = _cache_dir() / (name + ".json")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return CachedDataset(None, False, None, "invalid_cache")
        if (
            payload.get("cache_schema_version") != CACHE_SCHEMA_VERSION
            or payload.get("source") != "data.etabus.gov.hk"
        ):
            return CachedDataset(None, False, None, "invalid_cache")
        fetched_at = float(payload["fetched_at"])
        data = payload["data"]
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            return CachedDataset(None, False, None, "invalid_cache")
        raw_age = now - fetched_at
        age = max(0, math.ceil(raw_age))
        stale = raw_age < 0 or raw_age > CACHE_TTL_SECONDS
        return CachedDataset(data, stale, age, None)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return CachedDataset(None, False, None, None)


def _write_cache(name: str, data: List[Dict[str, Any]], fetched_at: float) -> None:
    directory = _cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + ".json")
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=str(directory),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(
            {
                "cache_schema_version": CACHE_SCHEMA_VERSION,
                "source": "data.etabus.gov.hk",
                "fetched_at": fetched_at,
                "data": data,
            },
            temporary,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        temporary_path = temporary.name
    try:
        os.replace(temporary_path, str(path))
    except OSError:
        try:
            os.unlink(temporary_path)
        except FileNotFoundError:
            pass
        raise


def _load_dataset(name: str, now: float) -> CachedDataset:
    cached = _read_cache(name, now)
    if cached.data is not None and not cached.stale:
        return cached

    try:
        payload = fetch_json(BASE_URL + "/" + _CACHE_ENDPOINTS[name])
        rows = payload["data"]
        required_fields = _CACHE_REQUIRED_FIELDS[name]
        if not rows or any(
            not isinstance(row, dict)
            or any(row.get(field) in (None, "") for field in required_fields)
            for row in rows
        ):
            raise ApiError("invalid_response")
        fetched_at = time.time()
        try:
            _write_cache(name, rows, fetched_at)
            return CachedDataset(rows, False, 0, None)
        except OSError:
            return CachedDataset(rows, False, 0, "cache_write_error")
    except ApiError as error:
        if cached.data is not None:
            return CachedDataset(cached.data, True, cached.age_seconds, error.kind)
        return CachedDataset(None, False, None, error.kind)
    except OSError:
        if cached.data is not None:
            return CachedDataset(cached.data, True, cached.age_seconds, "cache_write_error")
        return CachedDataset(None, False, None, "cache_write_error")


def load_static_data(now: Optional[float] = None) -> StaticData:
    reference_time = time.time() if now is None else now
    return StaticData(
        routes=_load_dataset("routes", reference_time),
        route_stops=_load_dataset("route_stops", reference_time),
        stops=_load_dataset("stops", reference_time),
    )


def _normalise(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(normalized.split())


def _as_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _direction(bound: Any) -> Optional[str]:
    return {"O": "outbound", "I": "inbound"}.get(str(bound).upper())


def _base_result(
    status: str,
    route: str,
    query: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "route": route,
        "query": query or {},
        "matches": [],
        "candidates": [],
    }
    return result


def _attach_data_state(
    result: Dict[str, Any],
    data: StaticData,
    fetched_at: Optional[datetime] = None,
) -> None:
    result["source"] = "data.etabus.gov.hk"
    timestamp = fetched_at or datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=8))
    )
    result["fetched_at"] = timestamp.isoformat(timespec="seconds")
    result["static_data_stale"] = data.stale
    if data.stale and data.maximum_age_seconds is not None:
        result["static_data_age_seconds"] = data.maximum_age_seconds
    if data.errors:
        result["data_errors"] = data.errors


def _set_error(result: Dict[str, Any], message: str) -> Dict[str, Any]:
    result["error"] = message
    return result


def _valid_inputs(route: str, stop_name: Optional[str]) -> Optional[str]:
    if not re.fullmatch(r"[A-Za-z0-9]{1,16}", route):
        return "Route must contain 1–16 letters or digits."
    if stop_name is not None:
        stripped = stop_name.strip()
        if not stripped or len(stripped) > 50:
            return "Stop name must contain 1–50 characters."
        if not re.fullmatch(r"[\w\s\u4e00-\u9fff()（）\-]{1,50}", stripped):
            return "Stop name contains unsupported characters."
    return None


def _route_records(data: StaticData, route: str) -> List[Dict[str, Any]]:
    if data.routes.data is None:
        return []
    return [
        row for row in data.routes.data
        if str(row.get("route", "")).casefold() == route.casefold()
    ]


def _route_points(
    data: StaticData,
    route: str,
    selected_direction: Optional[str],
) -> Tuple[List[Dict[str, Any]], List[str], List[Dict[str, Any]]]:
    route_records = _route_records(data, route)
    expected: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for record in route_records:
        direction = _direction(record.get("bound"))
        service_type = str(record.get("service_type", ""))
        if not direction or not service_type:
            continue
        if selected_direction and direction != selected_direction:
            continue
        expected[(str(record.get("bound")).upper(), service_type)] = record

    route_rows = []
    if data.route_stops.data is not None:
        route_rows = [
            row for row in data.route_stops.data
            if str(row.get("route", "")).casefold() == route.casefold()
        ]

    stop_index = {
        str(row.get("stop")): row
        for row in (data.stops.data or [])
        if row.get("stop") is not None
    }
    points: List[Dict[str, Any]] = []
    found_groups = set()
    group_sequences: Dict[Tuple[str, str], List[int]] = {}
    failed_directions = set()

    if data.route_stops.data is None:
        failed_directions.update(
            selected_direction and [selected_direction]
            or [_direction(record.get("bound")) for record in route_records]
        )
    else:
        for row in route_rows:
            bound_value = str(row.get("bound", "")).upper()
            direction = _direction(bound_value)
            service_type = str(row.get("service_type", ""))
            if not direction or not service_type:
                continue
            if selected_direction and direction != selected_direction:
                continue
            route_record = expected.get((bound_value, service_type))
            if route_records and route_record is None:
                continue
            sequence = _as_int(row.get("seq"))
            if sequence is None:
                failed_directions.add(direction)
                continue
            group_key = (bound_value, service_type)
            found_groups.add(group_key)
            group_sequences.setdefault(group_key, []).append(sequence)
            stop_id = str(row.get("stop", ""))
            stop_info = stop_index.get(stop_id)
            if not stop_info:
                failed_directions.add(direction)
                continue
            points.append({
                "route": route,
                "stop_id": stop_id,
                "name_en": str(stop_info.get("name_en") or ""),
                "name_tc": str(stop_info.get("name_tc") or ""),
                "name_sc": str(stop_info.get("name_sc") or ""),
                "direction": direction,
                "bound": bound_value,
                "sequence": sequence,
                "service_type": service_type,
                "origin_en": (route_record or {}).get("orig_en"),
                "destination_en": (route_record or {}).get("dest_en"),
                "destination_tc": (route_record or {}).get("dest_tc"),
                "destination_sc": (route_record or {}).get("dest_sc"),
                "lat": stop_info.get("lat"),
                "long": stop_info.get("long"),
            })

        for key, record in expected.items():
            sequences = group_sequences.get(key, [])
            if (
                key not in found_groups
                or not sequences
                or len(sequences) != len(set(sequences))
                or sorted(sequences) != list(range(1, max(sequences) + 1))
            ):
                direction = _direction(record.get("bound"))
                if direction:
                    failed_directions.add(direction)

    if data.stops.data is None:
        failed_directions.update(
            selected_direction and [selected_direction]
            or [_direction(record.get("bound")) for record in route_records]
        )
    if data.routes.data is None:
        failed_directions.update(
            selected_direction and [selected_direction]
            or ["outbound", "inbound"]
        )

    points.sort(key=lambda point: (
        point["direction"],
        point["sequence"],
        point["stop_id"],
        point["service_type"],
    ))
    return points, sorted(direction for direction in failed_directions if direction), route_records


def _point_key(point: Dict[str, Any]) -> Tuple[Any, ...]:
    return (
        point["stop_id"],
        point["direction"],
        point["sequence"],
        point.get("destination_en") or "",
    )


def _public_point(point: Dict[str, Any], match_type: str) -> Dict[str, Any]:
    return {
        "stop_id": point["stop_id"],
        "name_en": point["name_en"],
        "name_tc": point["name_tc"],
        "direction": point["direction"],
        "sequence": point["sequence"],
        "destination_en": point.get("destination_en"),
        "destination_tc": point.get("destination_tc"),
        "match_type": match_type,
        "coordinates": {
            "lat": point.get("lat"),
            "long": point.get("long"),
        },
    }


def _candidate_points(
    points: Sequence[Dict[str, Any]],
    query: str,
) -> List[Tuple[Dict[str, Any], str, int]]:
    normalized_query = _normalise(query)
    candidates: Dict[Tuple[Any, ...], Tuple[Dict[str, Any], str, int]] = {}

    for point in points:
        english = _normalise(point["name_en"])
        traditional = _normalise(point["name_tc"])
        simplified = _normalise(point["name_sc"])
        names = [name for name in (english, traditional, simplified) if name]
        if normalized_query and normalized_query in names:
            match_type = "exact"
            score = 0
        elif normalized_query and any(
            _whole_token_match(normalized_query, name) for name in names
        ):
            match_type = "partial"
            score = 4
        elif normalized_query and any(name.startswith(normalized_query) for name in names):
            match_type = "partial"
            score = 5
        elif normalized_query and any(
            normalized_query in name or name in normalized_query for name in names
        ):
            match_type = "partial"
            score = 6
        else:
            continue
        key = _point_key(point)
        existing = candidates.get(key)
        if existing is None:
            copied_point = dict(point)
            copied_point["_service_types"] = [point["service_type"]]
            candidates[key] = (copied_point, match_type, score)
        else:
            existing[0]["_service_types"].append(point["service_type"])
            if score < existing[2]:
                candidates[key] = (existing[0], match_type, score)
    return sorted(
        candidates.values(),
        key=lambda item: (
            item[2],
            item[0]["direction"],
            item[0]["sequence"],
            _normalise(item[0]["name_en"]),
        ),
    )


def _whole_token_match(query: str, name: str) -> bool:
    query_tokens = query.split()
    name_tokens = name.split()
    if not query_tokens:
        return False
    width = len(query_tokens)
    return any(
        name_tokens[index:index + width] == query_tokens
        for index in range(len(name_tokens) - width + 1)
    )


def _candidate_result(
    status: str,
    route: str,
    query: Dict[str, Any],
    candidates: Sequence[Tuple[Dict[str, Any], str, int]],
    data: StaticData,
    failed_directions: Sequence[str],
) -> Dict[str, Any]:
    result = _base_result(status, route, query)
    scores = {0: 100, 4: 80, 5: 70, 6: 50}
    result["candidates"] = []
    for point, match_type, rank in candidates[:10]:
        candidate = _public_point(point, match_type)
        candidate["match_score"] = scores[rank]
        result["candidates"].append(candidate)
    result["candidate_count"] = len(candidates)
    if failed_directions:
        result["failed_directions"] = list(failed_directions)
    _attach_data_state(result, data)
    return result


def _parse_eta(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone(timedelta(hours=8)))


def _fetch_eta_rows(stop_id: str, route: str, service_type: str) -> List[Dict[str, Any]]:
    url = "{}/eta/{}/{}/{}".format(
        BASE_URL,
        quote(stop_id, safe=""),
        quote(route, safe=""),
        quote(service_type, safe=""),
    )
    payload = fetch_json(url)
    return payload["data"]


def _eta_matches(
    points: Sequence[Dict[str, Any]],
    route_records: Sequence[Dict[str, Any]],
    fetched_at: datetime,
) -> Tuple[List[Dict[str, Any]], List[str], bool]:
    groups: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    point_by_service: Dict[Tuple[str, str, str, int], Dict[str, Any]] = {}
    requests = set()
    for point in points:
        key = _point_key(point)
        if key not in groups:
            groups[key] = {
                "point": point,
                "etas": [],
                "remarks": [],
                "_seen": set(),
            }
        for service_type in point.get("_service_types", [point["service_type"]]):
            point_by_service[
                (point["stop_id"], point["bound"], service_type, point["sequence"])
            ] = point
            requests.add((point["stop_id"], service_type, point["direction"]))

    route_index = {
        (str(row.get("bound", "")).upper(), str(row.get("service_type", ""))): row
        for row in route_records
    }
    failed_directions = set()
    all_requests_failed = True

    for stop_id, requested_type, requested_direction in sorted(requests):
        try:
            rows = _fetch_eta_rows(stop_id, points[0]["route"], requested_type)
            all_requests_failed = False
        except ApiError:
            failed_directions.add(requested_direction)
            continue

        for row in rows:
            if str(row.get("route", "")).casefold() != points[0]["route"].casefold():
                continue
            bound_value = str(row.get("dir", "")).upper()
            direction = _direction(bound_value)
            sequence = _as_int(row.get("seq"))
            actual_type = str(row.get("service_type", ""))
            row_stop = str(row.get("stop") or stop_id)
            if (
                row_stop != stop_id
                or not direction
                or sequence is None
                or direction != requested_direction
            ):
                continue
            point = point_by_service.get((stop_id, bound_value, actual_type, sequence))
            if point is None:
                continue
            route_record = route_index.get((bound_value, actual_type))
            if route_record is None:
                continue
            destination = str(row.get("dest_en") or "")
            expected_destination = str(route_record.get("dest_en") or "")
            if expected_destination and destination and _normalise(destination) != _normalise(expected_destination):
                continue

            group = groups[_point_key(point)]
            eta_value = row.get("eta")
            eta_time = _parse_eta(eta_value)
            remarks = {
                "remark_en": row.get("rmk_en") or None,
                "remark_tc": row.get("rmk_tc") or None,
                "remark_sc": row.get("rmk_sc") or None,
            }
            if eta_time is None:
                if any(remarks.values()):
                    group["remarks"].append(remarks)
                continue
            if eta_time < fetched_at:
                continue
            dedupe_key = (
                actual_type,
                row.get("eta_seq"),
                eta_time.isoformat(),
            )
            if dedupe_key in group["_seen"]:
                continue
            group["_seen"].add(dedupe_key)
            minutes = max(0, int((eta_time - fetched_at).total_seconds() // 60))
            group["etas"].append({
                "eta": eta_time.isoformat(timespec="seconds"),
                "minutes": minutes,
                **remarks,
            })

    output = []
    for group in groups.values():
        point = group["point"]
        group["etas"].sort(key=lambda eta: eta["eta"])
        output.append({
            "stop_id": point["stop_id"],
            "name_en": point["name_en"],
            "name_tc": point["name_tc"],
            "direction": point["direction"],
            "sequence": point["sequence"],
            "destination_en": point.get("destination_en"),
            "destination_tc": point.get("destination_tc"),
            "match_type": "exact",
            "etas": group["etas"],
            "remarks": group["remarks"],
        })
    output.sort(key=lambda match: (match["direction"], match["sequence"]))
    return output, sorted(failed_directions), all_requests_failed and bool(requests)


def _is_location_ambiguous(
    candidates: Sequence[Tuple[Dict[str, Any], str, int]],
) -> bool:
    locations_by_direction: Dict[str, set] = {}
    for point, _, _ in candidates:
        locations_by_direction.setdefault(point["direction"], set()).add(
            (point["stop_id"], point["sequence"])
        )
    return any(len(locations) > 1 for locations in locations_by_direction.values())


def get_arrival(
    route_input: str,
    stop_name: str,
    direction: Optional[str] = None,
    _include_etas: bool = True,
) -> Dict[str, Any]:
    route = route_input.upper()
    stop_name = stop_name.strip()
    query = {"stop_name": stop_name}
    if direction:
        query["direction"] = direction
    error = _valid_inputs(route, stop_name)
    if error:
        return _set_error(
            _base_result("INVALID_INPUT", route, query), error
        )
    if direction not in (None, "outbound", "inbound"):
        return _set_error(
            _base_result("INVALID_INPUT", route, query),
            "Direction must be outbound or inbound.",
        )

    data = load_static_data()
    if not data.any_data:
        result = _base_result("UPSTREAM_UNAVAILABLE", route, query)
        _attach_data_state(result, data)
        return result

    route_records = _route_records(data, route)
    if not route_records and data.complete:
        result = _base_result("ROUTE_NOT_FOUND", route, query)
        _attach_data_state(result, data)
        return result
    if not route_records:
        result = _base_result("PARTIAL_DATA", route, query)
        _attach_data_state(result, data)
        return result

    points, failed_directions, _ = _route_points(data, route, direction)
    candidates = _candidate_points(points, stop_name)
    if not candidates:
        status = "PARTIAL_DATA" if not data.complete or failed_directions else "STOP_NOT_SERVED"
        result = _base_result(status, route, query)
        if failed_directions:
            result["failed_directions"] = failed_directions
        _attach_data_state(result, data)
        return result

    if any(match_type != "exact" for _, match_type, _ in candidates) or _is_location_ambiguous(candidates):
        status = "AMBIGUOUS_STOP" if data.complete and not failed_directions else "PARTIAL_DATA"
        return _candidate_result(
            status, route, query, candidates, data, failed_directions
        )

    exact_points = [point for point, _, _ in candidates]
    fetched_at = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))
    if not _include_etas:
        result = _base_result("SERVED", route, query)
        result["matches"] = [
            _public_point(point, "exact")
            for point in exact_points
        ]
        if failed_directions:
            result["failed_directions"] = failed_directions
            result["status"] = "PARTIAL_DATA"
        elif not data.complete:
            result["status"] = "PARTIAL_DATA"
        _attach_data_state(result, data, fetched_at)
        return result

    # A missing direction or stale static index makes even an exact match provisional.
    matches, eta_failures, all_eta_failed = _eta_matches(
        exact_points, route_records, fetched_at
    )
    result = _base_result("OK", route, query)
    result["matches"] = matches
    combined_failures = sorted(set(failed_directions) | set(eta_failures))
    if combined_failures:
        result["failed_directions"] = combined_failures
    if not data.complete or failed_directions:
        result["status"] = "PARTIAL_DATA"
    elif all_eta_failed:
        result["status"] = "UPSTREAM_UNAVAILABLE"
    elif eta_failures:
        result["status"] = "PARTIAL_DATA"
    elif not any(match["etas"] for match in matches):
        result["status"] = "NO_ETA_AVAILABLE"
    _attach_data_state(result, data, fetched_at)
    return result


def validate_stop(
    route_input: str,
    stop_name: str,
    direction: Optional[str] = None,
) -> Dict[str, Any]:
    return get_arrival(route_input, stop_name, direction, _include_etas=False)


def list_route_stops(
    route_input: str,
    direction: Optional[str] = None,
) -> Dict[str, Any]:
    route = route_input.upper()
    error = _valid_inputs(route, None)
    if error:
        return _set_error(_base_result("INVALID_INPUT", route), error)
    if direction not in (None, "outbound", "inbound"):
        return _set_error(
            _base_result("INVALID_INPUT", route),
            "Direction must be outbound or inbound.",
        )
    data = load_static_data()
    if not data.any_data:
        result = _base_result("UPSTREAM_UNAVAILABLE", route)
        _attach_data_state(result, data)
        return result
    route_records = _route_records(data, route)
    if not route_records and data.complete:
        result = _base_result("ROUTE_NOT_FOUND", route)
        _attach_data_state(result, data)
        return result
    if not route_records:
        result = _base_result("PARTIAL_DATA", route)
        _attach_data_state(result, data)
        return result
    points, failed_directions, _ = _route_points(data, route, direction)
    result = _base_result("OK", route)
    if data.stale or failed_directions or not data.complete:
        result["status"] = "PARTIAL_DATA"
    if failed_directions:
        result["failed_directions"] = failed_directions
    result["route_info"] = [
        {
            "direction": _direction(row.get("bound")),
            "origin_en": row.get("orig_en"),
            "origin_tc": row.get("orig_tc"),
            "destination_en": row.get("dest_en"),
            "destination_tc": row.get("dest_tc"),
        }
        for row in route_records
        if not direction or _direction(row.get("bound")) == direction
    ]
    public_stops = []
    seen_stops = set()
    for point in points:
        key = (
            point["stop_id"],
            point["direction"],
            point["sequence"],
            point.get("destination_en"),
            point.get("destination_tc"),
        )
        if key in seen_stops:
            continue
        seen_stops.add(key)
        public_stops.append({
            "stop_id": point["stop_id"],
            "name_en": point["name_en"],
            "name_tc": point["name_tc"],
            "direction": point["direction"],
            "sequence": point["sequence"],
            "destination_en": point.get("destination_en"),
            "destination_tc": point.get("destination_tc"),
        })
    result["stops"] = public_stops
    _attach_data_state(result, data)
    return result


def _exit_code(status: str) -> int:
    if status in (
        "OK", "SERVED", "STOP_NOT_SERVED", "AMBIGUOUS_STOP", "NO_ETA_AVAILABLE"
    ):
        return 0
    if status == "INVALID_INPUT":
        return 2
    if status == "ROUTE_NOT_FOUND":
        return 3
    if status in ("PARTIAL_DATA", "UPSTREAM_UNAVAILABLE"):
        return 4
    return 1


def _finalize_result(result: Dict[str, Any]) -> Dict[str, Any]:
    status = result.get("status")
    instructions = {
        "OK": "Answer using only the verified results. Preserve stop order, destination, and direction.",
        "SERVED": "State that the route serves the stop, using only the verified matches.",
        "STOP_NOT_SERVED": "State that the route does not serve the stop; do not infer nearby coverage.",
        "AMBIGUOUS_STOP": "Ask the user to choose from the candidates. Do not select one silently.",
        "NO_ETA_AVAILABLE": "State that the stop is served but no current ETA is available.",
        "PARTIAL_DATA": "Say the information could not be fully verified. Identify unavailable or stale data; do not claim the stop is not served.",
        "UPSTREAM_UNAVAILABLE": "Say the information could not be verified. Do not infer ETAs or coverage.",
        "ROUTE_NOT_FOUND": "State that the requested route could not be found.",
        "INVALID_INPUT": "Explain the input error and ask for corrected input.",
    }
    result["agent_instruction"] = instructions.get(
        status, "Do not infer results beyond the verified data."
    )
    if status == "OK" and "stops" in result:
        result["agent_instruction"] = (
            "Answer route coverage and stop-order questions using only the ordered stops returned."
        )

    if status in ("OK", "NO_ETA_AVAILABLE") and result.get("matches"):
        display_lines = []
        for match in result["matches"]:
            destination = (
                match.get("destination_en")
                or match.get("destination_tc")
                or "unknown destination"
            )
            stop_name = match.get("name_en") or match.get("name_tc") or match["stop_id"]
            display_lines.append(
                "{} ({}) — {} — {}".format(
                    result.get("route", ""),
                    match.get("direction", ""),
                    stop_name,
                    destination,
                )
            )
            if match.get("etas"):
                display_lines.extend(
                    "- {} HKT ({} min)".format(
                        datetime.fromisoformat(eta["eta"]).strftime("%H:%M"),
                        eta["minutes"],
                    )
                    for eta in match["etas"]
                    if eta.get("eta") is not None
                )
            else:
                display_lines.append("No ETA currently available.")
        result["display_text"] = "\n".join(display_lines)
    return result


def _emit_json(result: Dict[str, Any]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(_finalize_result(result), ensure_ascii=False, indent=2))


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = JsonArgumentParser(add_help=False)
    parser.add_argument("command", choices=("getArrival", "validateStop", "listRouteStops"))
    parser.add_argument("route")
    parser.add_argument("arguments", nargs="*")
    parser.add_argument("--direction", choices=("outbound", "inbound"))
    return parser.parse_args(list(argv))


def _take_direction(arguments: List[str], explicit: Optional[str]) -> Optional[str]:
    if explicit:
        return explicit
    if arguments and arguments[-1] in ("outbound", "inbound"):
        return arguments.pop()
    if arguments and arguments[-1].casefold() in ("", "none", "null"):
        arguments.pop()
    return None


def main(argv: Optional[Sequence[str]] = None) -> int:
    global _request_deadline
    _reset_api_call_budget()
    _request_deadline = time.monotonic() + TOTAL_TIMEOUT_SECONDS
    if not _rate_limit_check():
        result = _base_result("UPSTREAM_UNAVAILABLE", "")
        result["error"] = "Rate limit exceeded."
        _emit_json(result)
        return 4

    actual_argv = list(sys.argv[1:] if argv is None else argv)
    if "-h" in actual_argv or "--help" in actual_argv:
        print(
            "Usage: kmb_bus.py getArrival <route> <stop_name> "
            "[--direction outbound|inbound]\n"
            "       kmb_bus.py validateStop <route> <stop_name> "
            "[--direction outbound|inbound]\n"
            "       kmb_bus.py listRouteStops <route> "
            "[--direction outbound|inbound]"
        )
        return 0
    try:
        arguments = _parse_args(actual_argv)
    except ValueError:
        result = _base_result("INVALID_INPUT", "")
        result["error"] = "Invalid command or arguments."
        _emit_json(result)
        return 2

    if arguments.command == "listRouteStops":
        direction = _take_direction(arguments.arguments, arguments.direction)
        if arguments.arguments:
            result = _base_result("INVALID_INPUT", arguments.route)
            result["error"] = "listRouteStops accepts a route and optional direction only."
        else:
            result = list_route_stops(arguments.route, direction)
    else:
        direction = _take_direction(arguments.arguments, arguments.direction)
        stop_name = " ".join(arguments.arguments)
        if not stop_name:
            result = _base_result("INVALID_INPUT", arguments.route)
            result["error"] = "A stop name is required."
        elif arguments.command == "validateStop":
            result = validate_stop(arguments.route, stop_name, direction)
        else:
            result = get_arrival(arguments.route, stop_name, direction)

    _emit_json(result)
    return _exit_code(result["status"])


if __name__ == "__main__":
    sys.exit(main())
