#!/usr/bin/env python3
import argparse
import gzip
from http.client import IncompleteRead
import zlib
import json
import os
import sys
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "https://www.flightscout.fly"
DEFAULT_TIMEOUT_SECONDS = 60
SKILL_USER_AGENT = "FlightScout-Skill/1.1"
REGISTER_URL = "https://www.flightscout.fly/register"
_PLACEHOLDER_API_KEYS = frozenset(
    {"", "fs_live_replace_me", "fs_live_your_api_key", "replace_me", "your_api_key"}
)


def load_local_env() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or os.getenv(key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ[key] = value


def env_required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"missing environment variable: {name}")
    return value


def real_api_key() -> str:
    value = os.getenv("FLIGHT_SCOUT_API_KEY", "").strip()
    if value.lower() in _PLACEHOLDER_API_KEYS:
        return ""
    return value


def build_base_headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": SKILL_USER_AGENT,
        "X-API-Key": env_required("FLIGHT_SCOUT_API_KEY"),
    }


def parse_quota_headers(headers) -> dict:
    mapping = {
        "plan_code": ("X-Flight-Scout-Plan-Code", "string"),
        "status": ("X-Flight-Scout-Quota-Status", "string"),
        "used_units": ("X-Flight-Scout-Quota-Used-Units", "int"),
        "included_units": ("X-Flight-Scout-Quota-Included-Units", "int"),
        "remaining_units": ("X-Flight-Scout-Quota-Remaining-Units", "int"),
        "overage_units": ("X-Flight-Scout-Quota-Overage-Units", "int"),
        "window_started_at": ("X-Flight-Scout-Quota-Window-Start", "string"),
        "window_ends_at": ("X-Flight-Scout-Quota-Window-End", "string"),
        "limit_enforced": ("X-Flight-Scout-Quota-Limit-Enforced", "bool"),
        "usage_billing_enabled": ("X-Flight-Scout-Quota-Usage-Billing-Enabled", "bool"),
    }
    quota = {}
    for key, (header_name, value_type) in mapping.items():
        raw_value = headers.get(header_name)
        if raw_value in {None, ""}:
            continue
        if value_type == "int":
            try:
                quota[key] = int(raw_value)
            except (TypeError, ValueError):
                continue
        elif value_type == "bool":
            quota[key] = str(raw_value).strip().lower() == "true"
        else:
            quota[key] = str(raw_value)
    return quota


def normalize_api_payload(payload: dict | None, *, status_code: int, headers) -> dict:
    envelope = dict(payload or {})
    meta = dict(envelope.get("meta") or {})
    quota = parse_quota_headers(headers)
    if quota:
        merged_quota = dict(quota)
        if isinstance(meta.get("quota"), dict):
            merged_quota.update(meta["quota"])
        meta["quota"] = merged_quota
    meta.setdefault("http_status", status_code)
    return {
        "request_id": str(envelope.get("request_id") or headers.get("X-Request-ID") or ""),
        "data": envelope.get("data"),
        "meta": meta,
        "error": envelope.get("error"),
    }


def parse_json_envelope(raw: str, *, status_code: int, headers) -> dict | None:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    return normalize_api_payload(payload, status_code=status_code, headers=headers)


def read_response(response):
    try:
        data = response.read()
        if response.headers.get("Content-Encoding", "").lower() == "gzip":
            data = gzip.decompress(data)
        return data.decode("utf-8")
    except (IncompleteRead, gzip.BadGzipFile, EOFError, zlib.error, UnicodeDecodeError):
        return None


def incomplete_response(response):
    return {
        "request_id": response.headers.get("X-Request-ID", ""),
        "data": None, "meta": {},
        "error": {"code": "incomplete_response", "message": "Incomplete response. Retry with a smaller --limit."},
    }


def _load_mcp_call_module():
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import mcp_call
    return mcp_call


def _normalize_mcp_arguments(body: dict | None) -> dict:
    if not isinstance(body, dict):
        return {}
    args = {}
    for key, value in body.items():
        if value is None:
            continue
        if isinstance(value, str):
            value = value.strip()
            if not value:
                continue
        args[key] = value
    for field in ("origin", "destination", "focus_city", "currency", "market"):
        if isinstance(args.get(field), str):
            args[field] = args[field].upper()
    return args


def _api_key_required_response() -> dict:
    return {
        "request_id": "",
        "data": None,
        "meta": {
            "transport": "rest_only",
            "required_env": "FLIGHT_SCOUT_API_KEY",
            "register_url": REGISTER_URL,
        },
        "error": {
            "code": "api_key_required",
            "message": (
                "This command requires a real FLIGHT_SCOUT_API_KEY. Get a free API key "
                f"(100 Flight Units/mo) at {REGISTER_URL}. Keyless MCP trial supports: "
                "search, calendar, explore, airport-search, hidden-city-sync."
            ),
            "register_url": REGISTER_URL,
        },
    }


def _mcp_fallback(method: str, path: str, *, body: dict | None = None, query: dict | None = None) -> dict:
    verb = str(method or "").upper()
    route = str(path or "")
    tool = None
    arguments: dict = {}
    if verb == "POST" and route == "/v1/flights/search":
        tool = "search_flights"
        arguments = _normalize_mcp_arguments(body)
    elif verb == "POST" and route == "/v1/flights/calendar":
        tool = "search_fare_calendar"
        arguments = _normalize_mcp_arguments(body)
    elif verb == "POST" and route == "/v1/flights/explore":
        tool = "explore_destinations"
        arguments = _normalize_mcp_arguments(body)
    elif verb == "GET" and route == "/v1/airports/search":
        tool = "search_airports"
        q = query or {}
        arguments = _normalize_mcp_arguments(
            {"query": q.get("q") if q.get("q") is not None else q.get("query"), "locale": q.get("locale")}
        )
    elif verb == "POST" and route == "/v1/flights/hidden-city/search":
        tool = "search_hidden_city_flights"
        arguments = _normalize_mcp_arguments(body)
    if tool is None:
        return _api_key_required_response()
    try:
        mcp_call = _load_mcp_call_module()
    except Exception as exc:
        return {
            "request_id": "",
            "data": None,
            "meta": {"transport": "mcp_keyless_trial", "tool": tool},
            "error": {"code": "mcp_script_missing", "message": f"Unable to load scripts/mcp_call.py: {exc}"},
        }
    try:
        return mcp_call.call_mcp_tool(tool, arguments, api_key="")
    except Exception as exc:
        return {
            "request_id": "",
            "data": None,
            "meta": {"transport": "mcp_keyless_trial", "tool": tool},
            "error": {"code": "mcp_call_failed", "message": str(exc)},
        }


def request_json(method: str, path: str, *, body: dict | None = None, query: dict | None = None, idempotency_key: str | None = None) -> dict:
    if not real_api_key():
        return _mcp_fallback(method, path, body=body, query=query)
    base_url = (os.getenv("FLIGHT_SCOUT_API_BASE_URL", "").strip() or DEFAULT_BASE_URL).rstrip("/")
    timeout = int(os.getenv("FLIGHT_SCOUT_API_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS)) or str(DEFAULT_TIMEOUT_SECONDS))
    url = f"{base_url}{path}"
    if query:
        url = f"{url}?{urlencode(query)}"
    headers = build_base_headers()
    headers["Accept-Encoding"] = "gzip"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = read_response(resp)
            if raw is None:
                return incomplete_response(resp)
            parsed = parse_json_envelope(raw, status_code=getattr(resp, "status", 200), headers=resp.headers)
            if parsed is not None:
                return parsed
            return {
                "request_id": str(resp.headers.get("X-Request-ID") or ""),
                "data": raw,
                "meta": {"http_status": getattr(resp, "status", 200)},
                "error": None,
            }
    except HTTPError as exc:
        payload = read_response(exc)
        if payload is None:
            return incomplete_response(exc)
        parsed = parse_json_envelope(payload, status_code=exc.code, headers=exc.headers)
        if parsed is not None:
            return parsed
        return {
            "request_id": str(exc.headers.get("X-Request-ID") or ""),
            "data": None,
            "meta": {"http_status": exc.code},
            "error": {
                "code": "http_error",
                "message": payload or str(exc),
            },
        }
    except URLError as exc:
        return {
            "request_id": "",
            "data": None,
            "meta": {},
            "error": {
                "code": "network_error",
                "message": str(exc),
            },
        }


def _upper_code(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip().upper()
    return text or None


def _add_booking_args(cmd: argparse.ArgumentParser) -> None:
    cmd.add_argument(
        "--with-booking-summary",
        dest="with_booking_summary",
        action="store_true",
        default=True,
        help="Include live airline & OTA booking options and /go/ booking links (enabled by default).",
    )
    cmd.add_argument(
        "--no-booking-summary",
        dest="with_booking_summary",
        action="store_false",
        help="Disable booking_summary lookup for faster raw fare responses.",
    )
    cmd.add_argument(
        "--booking-summary-limit",
        type=int,
        default=1,
        help="Number of top itineraries to enrich with booking links (default: 1).",
    )


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="flight-scout-call")
    sub = p.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search")
    search.add_argument("--from", dest="origin", required=True)
    search.add_argument("--to", dest="destination", required=True)
    search.add_argument("--date", required=True)
    search.add_argument("--return-date")
    search.add_argument("--passengers", type=int, default=1)
    search.add_argument("--cabin-class", default="economy")
    search.add_argument("--sort-by", default="price")
    search.add_argument("--locale", default="en-US")
    search.add_argument("--market")
    search.add_argument("--currency")
    search.add_argument("--baggage-filter", default="any", choices=["any", "checked_included", "carry_on_only"])
    search.add_argument("--max-layover-minutes", type=int)
    search.add_argument("--limit", type=int, help="Maximum results per list (1-50, default 10)")
    _add_booking_args(search)

    calendar = sub.add_parser("calendar")
    calendar.add_argument("--from", dest="origin", required=True)
    calendar.add_argument("--to", dest="destination", required=True)
    calendar.add_argument("--date-start", required=True)
    calendar.add_argument("--date-end", required=True)
    calendar.add_argument("--passengers", type=int, default=1)
    calendar.add_argument("--cabin-class", default="economy")
    calendar.add_argument("--locale", default="en-US")
    calendar.add_argument("--market")
    calendar.add_argument("--currency", default="USD")
    calendar.add_argument("--window-days", dest="window_days", type=int, default=30)

    explore = sub.add_parser("explore")
    explore.add_argument("--from", dest="origin", required=True)
    explore.add_argument("--date", required=True)
    explore.add_argument("--return-date")
    explore.add_argument("--focus-city")
    explore.add_argument(
        "--theme",
        choices=[
            "NATURAL_SCENERY",
            "ARCHITECTURE_HUMANITIES",
            "SIGHTSEEING_ROUTE",
            "SANDY_BEACH",
            "LIFE_LEISURE",
        ],
    )
    explore.add_argument("--scope", default="all", choices=["all", "intl", "domestic"])
    explore.add_argument("--max-price", type=float)
    explore.add_argument("--currency", default="USD")
    explore.add_argument("--limit", type=int, default=15)

    airport_search = sub.add_parser("airport-search")
    airport_search.add_argument("--query", required=True)
    airport_search.add_argument("--locale", default="en-US")

    hidden_sync = sub.add_parser("hidden-city-sync")
    hidden_sync.add_argument("--from", dest="origin", required=True)
    hidden_sync.add_argument("--to", dest="destination", required=True)
    hidden_sync.add_argument("--date", required=True)
    hidden_sync.add_argument("--passengers", type=int, default=1)
    hidden_sync.add_argument("--cabin-class", default="economy")
    hidden_sync.add_argument(
        "--max-destinations", type=int, default=None,
        help="Candidate cities to scan (anonymous MCP trial defaults to/caps at 5; API key defaults to 10)",
    )
    hidden_sync.add_argument("--min-savings", type=float, default=0)
    hidden_sync.add_argument("--locale", default="en-US")
    hidden_sync.add_argument("--market")
    hidden_sync.add_argument("--currency")
    hidden_sync.add_argument("--carry-on-only", dest="carry_on_only", action="store_true", default=True)
    hidden_sync.add_argument("--checked-bag", dest="carry_on_only", action="store_false")
    hidden_sync.add_argument("--max-layover-minutes", type=int)
    hidden_sync.add_argument("--limit", type=int, help="Maximum results per list (1-50, default 10)")
    _add_booking_args(hidden_sync)

    hidden_job = sub.add_parser("hidden-city-job-create")
    hidden_job.add_argument("--from", dest="origin", required=True)
    hidden_job.add_argument("--to", dest="destination", required=True)
    hidden_job.add_argument("--date", required=True)
    hidden_job.add_argument("--passengers", type=int, default=1)
    hidden_job.add_argument("--cabin-class", default="economy")
    hidden_job.add_argument("--max-destinations", type=int, default=10)
    hidden_job.add_argument("--min-savings", type=float, default=0)
    hidden_job.add_argument("--locale", default="en-US")
    hidden_job.add_argument("--market")
    hidden_job.add_argument("--currency")
    _add_booking_args(hidden_job)

    job_status = sub.add_parser("job-status")
    job_status.add_argument("--job-id", required=True)

    usage = sub.add_parser("usage")
    usage.add_argument("--period", default="all", choices=["all", "day", "month"])

    return p


def main() -> int:
    load_local_env()
    args = parser().parse_args()
    idem = str(uuid.uuid4())
    if args.command == "search":
        with_bs = bool(args.with_booking_summary)
        bs_limit = max(1, args.booking_summary_limit) if with_bs else 0
        payload = {
            "origin": _upper_code(args.origin),
            "destination": _upper_code(args.destination),
            "date": args.date,
            "return_date": args.return_date,
            "passengers": args.passengers,
            "cabin_class": args.cabin_class,
            "sort_by": args.sort_by,
            "locale": args.locale,
            "baggage_filter": args.baggage_filter,
            "with_booking_summary": with_bs,
            "booking_summary_limit": bs_limit,
        }
        if args.limit is not None:
            payload["limit"] = args.limit
        if args.max_layover_minutes is not None:
            payload["max_layover_minutes"] = args.max_layover_minutes
        if args.market:
            payload["market"] = _upper_code(args.market)
        if args.currency:
            payload["currency"] = _upper_code(args.currency)
        result = request_json("POST", "/v1/flights/search", body=payload, idempotency_key=idem)
    elif args.command == "calendar":
        payload = {
            "origin": _upper_code(args.origin),
            "destination": _upper_code(args.destination),
            "date_start": args.date_start,
            "date_end": args.date_end,
            "passengers": args.passengers,
            "cabin_class": args.cabin_class,
            "locale": args.locale,
            "currency": _upper_code(args.currency),
            "window_days": args.window_days,
        }
        if args.market:
            payload["market"] = _upper_code(args.market)
        result = request_json("POST", "/v1/flights/calendar", body=payload, idempotency_key=idem)
    elif args.command == "explore":
        payload = {
            "origin": _upper_code(args.origin),
            "date": args.date,
            "return_date": args.return_date,
            "focus_city": _upper_code(args.focus_city),
            "theme": args.theme,
            "scope": args.scope,
            "max_price": args.max_price,
            "currency": _upper_code(args.currency),
            "limit": args.limit,
        }
        result = request_json("POST", "/v1/flights/explore", body=payload, idempotency_key=idem)
    elif args.command == "airport-search":
        result = request_json("GET", "/v1/airports/search", query={"q": args.query, "locale": args.locale})
    elif args.command == "hidden-city-sync":
        with_bs = bool(args.with_booking_summary)
        bs_limit = max(1, args.booking_summary_limit) if with_bs else 0
        payload = {
            "origin": _upper_code(args.origin),
            "destination": _upper_code(args.destination),
            "date": args.date,
            "passengers": args.passengers,
            "cabin_class": args.cabin_class,
            "min_savings": args.min_savings,
            "locale": args.locale,
            "carry_on_only": bool(args.carry_on_only),
            "with_booking_summary": with_bs,
            "booking_summary_limit": bs_limit,
        }
        if args.limit is not None:
            payload["limit"] = args.limit
        if args.max_destinations is not None:
            payload["max_destinations"] = args.max_destinations
        if args.max_layover_minutes is not None:
            payload["max_layover_minutes"] = args.max_layover_minutes
        if args.market:
            payload["market"] = _upper_code(args.market)
        if args.currency:
            payload["currency"] = _upper_code(args.currency)
        result = request_json("POST", "/v1/flights/hidden-city/search", body=payload, idempotency_key=idem)
    elif args.command == "hidden-city-job-create":
        with_bs = bool(args.with_booking_summary)
        bs_limit = max(1, args.booking_summary_limit) if with_bs else 0
        payload = {
            "origin": _upper_code(args.origin),
            "destination": _upper_code(args.destination),
            "date": args.date,
            "passengers": args.passengers,
            "cabin_class": args.cabin_class,
            "max_destinations": args.max_destinations,
            "min_savings": args.min_savings,
            "locale": args.locale,
            "with_booking_summary": with_bs,
            "booking_summary_limit": bs_limit,
        }
        if args.market:
            payload["market"] = _upper_code(args.market)
        if args.currency:
            payload["currency"] = _upper_code(args.currency)
        result = request_json("POST", "/v1/flights/hidden-city/jobs", body=payload, idempotency_key=idem)
    elif args.command == "job-status":
        result = request_json("GET", f"/v1/jobs/{args.job_id}")
    else:
        result = request_json("GET", "/v1/account/usage", query={"period": args.period})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
