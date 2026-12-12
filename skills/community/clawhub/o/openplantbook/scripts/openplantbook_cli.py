#!/usr/bin/env python3
"""Small direct-HTTP Open Plantbook CLI helper for the Open Plantbook skill.

Supported commands:
  search QUERY
  list                                   all of the caller's user plants
  detail PID [PID ...]                   one or more plants in one run
  create --from-dossier DOSSIER.json [--dry-run]
  update --from-json CHANGES.json [--dry-run]
  delete --pid PID [--dry-run]
  schema [--component NAME]

Every run has a call budget (--max-calls, default 20, the OAuth token request
included) and a pause between API calls (--delay, default 2 seconds), because the
API enforces a daily per-account quota.

Credentials come from process environment variables, or from a private env file
named by OPENPLANTBOOK_ENV_FILE that is owned by the current user and not readable
by other users. The helper never depends on openplantbook-sdk.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import stat
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEFAULT_API_BASE = "https://open.plantbook.io"
USER_AGENT = "openplantbook-agent-skill/1.0 (+https://open.plantbook.io/docs/)"


class _NoRedirectHandler(HTTPRedirectHandler):
    """Refuse every redirect.

    urllib copies the Authorization header onto the redirected request, even when
    the new address is another host. The API does not need redirects, so refusing
    them keeps API keys and OAuth tokens on DEFAULT_API_BASE.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, f"redirect to {newurl} refused", headers, fp)


_OPENER = build_opener(_NoRedirectHandler)

CREDENTIAL_NAMES = (
    "OPENPLANTBOOK_CLIENT_ID",
    "OPENPLANTBOOK_CLIENT_SECRET",
    "OPENPLANTBOOK_OAUTH_CREDENTIALS",
    "OPENPLANTBOOK_API_KEY",
)
DEFAULT_MAX_CALLS = 20
DEFAULT_DELAY_SECONDS = 2.0


class ApiError(Exception):
    """An API call failed. `status` is None for network errors and refused redirects."""

    def __init__(self, message: str, status: int | None = None, retry_after: str | None = None, body: Any = None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.body = body


class BudgetExceeded(ApiError):
    """The run already made --max-calls API calls."""


class _Budget:
    """Counts API calls in one run and pauses between them."""

    def __init__(self, max_calls: int = DEFAULT_MAX_CALLS, delay: float = DEFAULT_DELAY_SECONDS):
        self.max_calls = max_calls
        self.delay = delay
        self.used = 0
        self._last_was_data_call = False

    def spend(self, *, token_request: bool = False) -> None:
        if self.used >= self.max_calls:
            raise BudgetExceeded(
                f"Call budget of {self.max_calls} API calls for this run is used up. "
                "Ask the user before running more calls (--max-calls raises the limit)."
            )
        # Pause between data calls only; the token request is part of the first call.
        if self._last_was_data_call and not token_request and self.delay > 0:
            time.sleep(self.delay)
        self.used += 1
        self._last_was_data_call = not token_request


_BUDGET = _Budget()


def _configure_output() -> None:
    """Print UTF-8 even when a pipe uses a legacy code page (common on Windows)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _parse_env_value(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _check_env_file(path: Path) -> None:
    """Refuse an env file that is not a private, user-owned regular file.

    OPENPLANTBOOK_ENV_FILE makes the helper read a file. Only a file the user
    owns and keeps private is accepted, so the variable cannot point the helper
    at someone else's file or at a world-readable copy of the secrets.
    """
    try:
        info = path.stat()
    except OSError as exc:
        print(f"OPENPLANTBOOK_ENV_FILE could not be read: {exc.strerror}.", file=sys.stderr)
        raise SystemExit(2) from exc
    if not stat.S_ISREG(info.st_mode):
        print("OPENPLANTBOOK_ENV_FILE must name a regular file.", file=sys.stderr)
        raise SystemExit(2)
    if os.name == "posix":
        if info.st_uid != os.getuid():
            print("OPENPLANTBOOK_ENV_FILE must be owned by the current user.", file=sys.stderr)
            raise SystemExit(2)
        if info.st_mode & 0o077:
            print(
                "OPENPLANTBOOK_ENV_FILE is readable or writable by other users. "
                "Run: chmod 600 <file>",
                file=sys.stderr,
            )
            raise SystemExit(2)


def _load_private_env_file() -> None:
    env_file = os.getenv("OPENPLANTBOOK_ENV_FILE", "").strip()
    if not env_file:
        return
    path = Path(env_file).expanduser()
    _check_env_file(path)

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export ") :].lstrip()
        if "=" not in stripped:
            continue
        key, raw_value = stripped.split("=", 1)
        key = key.strip()
        if key in CREDENTIAL_NAMES:
            os.environ.setdefault(key, _parse_env_value(raw_value))


def _get_oauth_credentials() -> tuple[str | None, str | None]:
    client_id = os.getenv("OPENPLANTBOOK_CLIENT_ID")
    client_secret = os.getenv("OPENPLANTBOOK_CLIENT_SECRET")
    if client_id and client_secret:
        return client_id, client_secret

    bundled = os.getenv("OPENPLANTBOOK_OAUTH_CREDENTIALS", "").strip()
    if not bundled:
        return client_id, client_secret

    if bundled.startswith("{"):
        try:
            parsed = json.loads(bundled)
        except json.JSONDecodeError as exc:
            print("OPENPLANTBOOK_OAUTH_CREDENTIALS contains invalid JSON.", file=sys.stderr)
            raise SystemExit(2) from exc
        return parsed.get("client_id"), parsed.get("client_secret")

    if ":" in bundled:
        bundled_client_id, bundled_client_secret = bundled.split(":", 1)
        return bundled_client_id.strip(), bundled_client_secret.strip()

    print(
        "OPENPLANTBOOK_OAUTH_CREDENTIALS must be JSON with client_id/client_secret "
        "or a colon-separated client_id:client_secret pair.",
        file=sys.stderr,
    )
    raise SystemExit(2)


def _get_api_key() -> str | None:
    _load_private_env_file()
    api_key = os.getenv("OPENPLANTBOOK_API_KEY")
    if api_key:
        return api_key
    return None


def _api_base() -> str:
    return DEFAULT_API_BASE


def _request_json(
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    query: dict[str, str] | None = None,
    body: bytes | None = None,
    allow_http_error: bool = False,
    return_status: bool = False,
    raise_errors: bool = False,
    token_request: bool = False,
) -> Any:
    """Send one API call. Errors print and exit, or raise ApiError with raise_errors=True."""
    try:
        _BUDGET.spend(token_request=token_request)
    except BudgetExceeded as exc:
        if raise_errors:
            raise
        print(str(exc), file=sys.stderr)
        raise SystemExit(3) from exc
    url = f"{_api_base()}{path}"
    if query:
        clean_query = {key: value for key, value in query.items() if value is not None}
        if clean_query:
            url = f"{url}?{urlencode(clean_query)}"
    request = Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            **(headers or {}),
        },
    )
    try:
        with _OPENER.open(request, timeout=30) as response:
            status = response.status
            payload = response.read().decode("utf-8")
    except HTTPError as exc:
        body_text = exc.read().decode("utf-8", errors="replace")
        if allow_http_error:
            data = _parse_json_response(body_text)
            if return_status:
                return exc.code, data
            return data
        if 300 <= exc.code < 400:
            message = (
                f"Open Plantbook API sent a redirect (HTTP {exc.code}). It was refused so "
                f"credentials are only ever sent to {DEFAULT_API_BASE}."
            )
        else:
            message = f"Open Plantbook API returned HTTP {exc.code}: {body_text}"
        if raise_errors:
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            raise ApiError(message, exc.code, retry_after, _parse_json_response(body_text)) from exc
        print(message, file=sys.stderr)
        raise SystemExit(1) from exc
    except URLError as exc:
        message = f"Open Plantbook API request failed: {exc.reason}"
        if raise_errors:
            raise ApiError(message) from exc
        print(message, file=sys.stderr)
        raise SystemExit(1) from exc
    if not payload:
        data = None
    else:
        data = json.loads(payload)
    if return_status:
        return status, data
    return data


def _parse_json_response(payload: str) -> Any:
    if not payload:
        return None
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        return payload


def _oauth_token() -> str | None:
    _load_private_env_file()
    client_id, client_secret = _get_oauth_credentials()
    if not client_id or not client_secret:
        return None
    body = urlencode(
        {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }
    ).encode("utf-8")
    data = _request_json(
        "POST",
        "/api/v1/token/",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        body=body,
        token_request=True,
    )
    token = data.get("access_token") if isinstance(data, dict) else None
    if not token:
        print("Open Plantbook OAuth token response did not include access_token.", file=sys.stderr)
        raise SystemExit(1)
    return token


def _auth_headers() -> dict[str, str]:
    api_key = _get_api_key()
    if api_key:
        return {"Authorization": f"Token {api_key}"}

    token = _oauth_token()
    if token:
        return {"Authorization": f"Bearer {token}"}

    print(
        "Set OPENPLANTBOOK_API_KEY, or set OPENPLANTBOOK_CLIENT_ID and "
        "OPENPLANTBOOK_CLIENT_SECRET. Supported sources: process environment "
        "or explicit OPENPLANTBOOK_ENV_FILE. Do not use public Browse DB HTML "
        "as a fallback.",
        file=sys.stderr,
    )
    raise SystemExit(2)


def _oauth_auth_headers() -> dict[str, str]:
    token = _oauth_token()
    if token:
        return {"Authorization": f"Bearer {token}"}

    print(
        "Writes need OAuth credentials. Set OPENPLANTBOOK_CLIENT_ID and "
        "OPENPLANTBOOK_CLIENT_SECRET in the process environment or explicit "
        "OPENPLANTBOOK_ENV_FILE.",
        file=sys.stderr,
    )
    raise SystemExit(2)


def _schema_component(schema: dict[str, Any], name: str) -> dict[str, Any]:
    component = schema.get("components", {}).get("schemas", {}).get(name)
    if not isinstance(component, dict):
        print(f"Open Plantbook schema did not include components.schemas.{name}.", file=sys.stderr)
        raise SystemExit(1)
    return component


def _coerce_schema_value(field: str, value: Any, spec: dict[str, Any]) -> Any:
    if value is None:
        if spec.get("nullable"):
            return None
        raise ValueError(f"{field} is not nullable")

    field_type = spec.get("type")
    if field_type == "string":
        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string")
        return value

    if field_type == "integer":
        if isinstance(value, bool):
            raise ValueError(f"{field} must be an integer")
        if isinstance(value, int):
            coerced = value
        elif isinstance(value, float) and value.is_integer():
            coerced = int(value)
        elif isinstance(value, str) and value.strip().lstrip("-").isdigit():
            coerced = int(value.strip())
        else:
            raise ValueError(f"{field} must be an integer")

        minimum = spec.get("minimum")
        maximum = spec.get("maximum")
        if minimum is not None and coerced < minimum:
            raise ValueError(f"{field} is below schema minimum {minimum}")
        if maximum is not None and coerced > maximum:
            raise ValueError(f"{field} is above schema maximum {maximum}")
        return coerced

    return value


def _build_payload(
    data: dict[str, Any],
    component: dict[str, Any],
    component_name: str,
    *,
    truncate: bool,
    required: list[str] | None = None,
    keep_read_only: tuple[str, ...] = (),
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Keep only fields the schema component accepts, validated and size-checked.

    Read-only schema fields (for example a server-assigned `pid`) are never sent,
    unless named in keep_read_only.
    """
    properties = component.get("properties", {})
    if not isinstance(properties, dict):
        print(f"{component_name} schema did not include a properties object.", file=sys.stderr)
        raise SystemExit(1)

    payload: dict[str, Any] = {}
    errors: list[str] = []
    truncated: dict[str, dict[str, int]] = {}
    read_only_fields: list[str] = []

    for field, raw_spec in properties.items():
        if field not in data:
            continue
        spec = raw_spec if isinstance(raw_spec, dict) else {}
        if spec.get("readOnly") and field not in keep_read_only:
            read_only_fields.append(field)
            continue
        try:
            value = _coerce_schema_value(field, data[field], spec)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        max_length = spec.get("maxLength")
        if isinstance(value, str) and isinstance(max_length, int) and len(value) > max_length:
            if not truncate:
                errors.append(f"{field} length {len(value)} exceeds maxLength {max_length}")
                continue
            original_length = len(value)
            value = value[:max_length].rstrip()
            truncated[field] = {"from": original_length, "to": len(value)}
        payload[field] = value

    if required is None:
        schema_required = component.get("required", [])
        required = schema_required if isinstance(schema_required, list) else []
    for field in required:
        if field not in payload:
            errors.append(f"{field} is required by {component_name}")

    if errors:
        for error in errors:
            print(f"Invalid payload: {error}", file=sys.stderr)
        raise SystemExit(2)

    ignored_fields = sorted(set(data) - set(properties))
    report = {
        "payload_keys": sorted(payload),
        "ignored_fields": ignored_fields,
        "read_only_fields_not_sent": sorted(read_only_fields),
        "truncated_fields": truncated,
    }
    return payload, report


def _build_create_payload(
    dossier: dict[str, Any],
    create_schema: dict[str, Any],
    *,
    truncate: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    return _build_payload(dossier, create_schema, "PlantCreateRequest", truncate=truncate)


def _build_update_payload(
    changes: dict[str, Any],
    update_schema: dict[str, Any],
    *,
    truncate: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    # The endpoint needs `pid` to find the plant even where the patch schema marks it optional.
    payload, report = _build_payload(
        changes, update_schema, "PatchedPlantUpdateRequest",
        truncate=truncate, required=["pid"], keep_read_only=("pid",),
    )
    if len(payload) < 2:
        print("Invalid payload: update needs `pid` plus at least one field to change.", file=sys.stderr)
        raise SystemExit(2)
    return payload, report


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True))


def _read_json_object(path_text: str, label: str) -> dict[str, Any]:
    path = Path(path_text).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"Could not read {label} {path}: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    except json.JSONDecodeError as exc:
        print(f"{label.capitalize()} {path} is not valid JSON: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    if not isinstance(data, dict):
        print(f"{label.capitalize()} JSON must be an object.", file=sys.stderr)
        raise SystemExit(2)
    return data


def _fetch_schema() -> dict[str, Any]:
    schema = _request_json("GET", "/api/schema/")
    if not isinstance(schema, dict):
        print("Open Plantbook schema response was not a JSON object.", file=sys.stderr)
        raise SystemExit(1)
    return schema


async def _search(args: argparse.Namespace) -> None:
    query = {"alias": args.query}
    if args.userplant is not None:
        query["userplant"] = str(args.userplant).lower()
    if args.limit is not None:
        query["limit"] = str(args.limit)
    if args.offset is not None:
        query["offset"] = str(args.offset)
    results = _request_json("GET", "/api/v1/plant/search", headers=_auth_headers(), query=query)
    _print_json(results)


async def _list(args: argparse.Namespace) -> None:
    """All of the caller's user plants, page by page, within the call budget."""
    headers = _auth_headers()
    plants: list[Any] = []
    offset = 0
    stopped: dict[str, Any] | None = None
    while True:
        query = {"alias": "", "userplant": "true", "limit": str(args.page_size), "offset": str(offset)}
        try:
            page = _request_json("GET", "/api/v1/plant/search", headers=headers, query=query, raise_errors=True)
        except ApiError as exc:
            stopped = {"reason": str(exc), "status": exc.status, "retry_after": exc.retry_after}
            break
        if isinstance(page, dict) and isinstance(page.get("results"), list):
            results = page["results"]
            plants.extend(results)
            if not page.get("next") or len(results) < args.page_size:
                break
            offset += len(results)
        else:
            if isinstance(page, list):
                plants.extend(page)
            break
    output: dict[str, Any] = {"count": len(plants), "results": plants}
    if stopped:
        output["stopped"] = stopped
    _print_json(output)
    if stopped:
        raise SystemExit(1)


async def _detail(args: argparse.Namespace) -> None:
    query = {}
    if args.lang:
        query["lang"] = args.lang
    if args.include:
        query["include"] = args.include
    headers = _auth_headers()

    if len(args.plant) == 1:
        details = _request_json(
            "GET",
            f"/api/v1/plant/detail/{quote(args.plant[0], safe='')}/",
            headers=headers,
            query=query,
        )
        _print_json(details)
        return

    # Several plants: one run, one budget. A 404 is recorded and the run goes on.
    # Any other failure stops the run; what was fetched is still printed.
    results: dict[str, Any] = {}
    not_found: list[str] = []
    stopped: dict[str, Any] | None = None
    for index, plant in enumerate(args.plant):
        try:
            results[plant] = _request_json(
                "GET",
                f"/api/v1/plant/detail/{quote(plant, safe='')}/",
                headers=headers,
                query=query,
                raise_errors=True,
            )
        except ApiError as exc:
            if exc.status == 404 and not isinstance(exc, BudgetExceeded):
                not_found.append(plant)
                continue
            stopped = {
                "reason": str(exc),
                "status": exc.status,
                "retry_after": exc.retry_after,
                "skipped": args.plant[index:],
            }
            break
    output: dict[str, Any] = {"results": results, "not_found": not_found}
    if stopped:
        output["stopped"] = stopped
    _print_json(output)
    if stopped:
        raise SystemExit(1)


async def _create(args: argparse.Namespace) -> None:
    dossier = _read_json_object(args.from_dossier, "dossier")
    create_schema = _schema_component(_fetch_schema(), "PlantCreateRequest")
    payload, report = _build_create_payload(dossier, create_schema, truncate=not args.no_truncate)

    if args.dry_run:
        _print_json({"dry_run": True, "payload": payload, **report})
        return

    await _send_write("POST", "/api/v1/plant/create", payload, report, ok={200, 201})


async def _update(args: argparse.Namespace) -> None:
    changes = _read_json_object(args.from_json, "changes file")
    update_schema = _schema_component(_fetch_schema(), "PatchedPlantUpdateRequest")
    payload, report = _build_update_payload(changes, update_schema, truncate=not args.no_truncate)

    if args.dry_run:
        _print_json({"dry_run": True, "method": "PATCH", "payload": payload, **report})
        return

    await _send_write("PATCH", "/api/v1/plant/update", payload, report, ok={200})


async def _delete(args: argparse.Namespace) -> None:
    pid = args.pid.strip()
    if not pid:
        print("delete needs a non-empty --pid.", file=sys.stderr)
        raise SystemExit(2)
    payload = {"pid": pid}
    if args.dry_run:
        _print_json({"dry_run": True, "method": "DELETE", "payload": payload})
        return
    await _send_write("DELETE", "/api/v1/plant/delete", payload, {}, ok={200, 204})


async def _send_write(method: str, path: str, payload: dict[str, Any], report: dict[str, Any], *, ok: set[int]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, result = _request_json(
        method,
        path,
        headers={**_oauth_auth_headers(), "Content-Type": "application/json"},
        body=body,
        allow_http_error=True,
        return_status=True,
    )
    _print_json({"status": status, "result": result, **report})
    if status not in ok:
        raise SystemExit(1)


async def _schema(args: argparse.Namespace) -> None:
    schema = _fetch_schema()
    if args.component:
        _print_json(_schema_component(schema, args.component))
    else:
        _print_json(schema)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Open Plantbook direct-HTTP helper CLI")
    parser.add_argument(
        "--max-calls", type=int, default=DEFAULT_MAX_CALLS,
        help=f"Most API calls this run may make, the OAuth token request included (default {DEFAULT_MAX_CALLS})",
    )
    parser.add_argument(
        "--delay", type=float, default=DEFAULT_DELAY_SECONDS,
        help=f"Seconds to wait between API calls (default {DEFAULT_DELAY_SECONDS:g})",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    search = subparsers.add_parser("search", help="Search plants by name (substring match)")
    search.add_argument("query", help="Plant search query, e.g. abelia")
    search.add_argument("--userplant", choices=("true", "false"), help="Scope search to user/public plants")
    search.add_argument("--limit", type=int, help="Optional result limit")
    search.add_argument("--offset", type=int, help="Optional result offset")
    search.set_defaults(func=_search)

    list_cmd = subparsers.add_parser("list", help="List all of the caller's user plants")
    list_cmd.add_argument("--page-size", type=int, default=100, help="Plants per API call (default 100)")
    list_cmd.set_defaults(func=_list)

    detail = subparsers.add_parser("detail", help="Get details for one or more plants by PID")
    detail.add_argument("plant", nargs="+", help="One or more plant PIDs, e.g. 'abelia chinensis'")
    detail.add_argument("--lang", help="Optional ISO 639-1 language code, e.g. en, de, es")
    detail.add_argument("--include", help="Optional include value such as care, care,poison, or *")
    detail.set_defaults(func=_detail)

    create = subparsers.add_parser("create", help="Create a user plant from a schema-aligned dossier JSON")
    create.add_argument("--from-dossier", required=True, help="Path to an Open Plantbook dossier JSON")
    create.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print the outgoing create payload without calling the create endpoint",
    )
    create.add_argument(
        "--no-truncate",
        action="store_true",
        help="Fail instead of truncating overlong string fields to schema maxLength",
    )
    create.set_defaults(func=_create)

    update = subparsers.add_parser("update", help="Update a user plant (PATCH) from a JSON file with pid and changes")
    update.add_argument("--from-json", required=True, help="Path to a JSON object with `pid` and the fields to change")
    update.add_argument("--dry-run", action="store_true", help="Validate and print the payload without sending it")
    update.add_argument(
        "--no-truncate",
        action="store_true",
        help="Fail instead of truncating overlong string fields to schema maxLength",
    )
    update.set_defaults(func=_update)

    delete = subparsers.add_parser("delete", help="Delete a user plant by exact PID")
    delete.add_argument("--pid", required=True, help="Exact, case-sensitive PID of the user plant")
    delete.add_argument("--dry-run", action="store_true", help="Print the request without sending it")
    delete.set_defaults(func=_delete)

    schema = subparsers.add_parser("schema", help="Print the live OpenAPI schema, or one component of it")
    schema.add_argument("--component", help="Schema component name, e.g. PatchedPlantUpdateRequest")
    schema.set_defaults(func=_schema)

    return parser


def main() -> None:
    _configure_output()
    parser = build_parser()
    args = parser.parse_args()
    if args.max_calls < 1:
        parser.error("--max-calls must be at least 1")
    if args.delay < 0:
        parser.error("--delay cannot be negative")
    _BUDGET.max_calls = args.max_calls
    _BUDGET.delay = args.delay
    if isinstance(getattr(args, "userplant", None), str):
        args.userplant = args.userplant == "true"
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
