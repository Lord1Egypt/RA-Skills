#!/usr/bin/env python3
"""Read ARC's published cases through the ARC Examination MCP server.

This script is the read-only companion to arc_examine.py. It speaks
JSON-RPC to ARC's public MCP endpoint (streamable HTTP) and calls the
server's case tools: record_status, list_cases, get_case,
get_case_package, examine_published_case, inspect_case_status, and
run_instrument in local mode. Every answer the server returns names
the SHA-256 pin of the exact record bytes it was read from; this
script prints answers unaltered so citations stay checkable.

Boundaries, enforced here rather than merely documented:

- The default endpoint is ARC's public, keyless MCP server. No
  account, token, or API key is read, sent, or stored.
- Case lookups send only the case identifier or filter values the
  operator typed. Bundle contents are never sent by a lookup.
- run_instrument in arc-side mode transmits a case bundle. That mode
  runs only when the operator passes --i-reviewed-this-bundle, which
  states the operator reviewed the bundle and removed anything
  private. Before transmitting, the script announces the destination
  endpoint on stderr. Local mode sends no bundle: it returns the
  instrument location and checker digest for an independent local
  run.
- The endpoint is operator-configurable for mirrors and testing,
  with two guards: plain HTTP is refused off loopback, so traffic
  and any reviewed bundle never cross the network unencrypted; and
  redirects are followed only when same-origin with a 307 or 308
  status, each hop re-validated, so a compromised endpoint cannot
  downgrade the transport or forward the session elsewhere. The
  default endpoint is ARC's public HTTPS server named above.
- Nothing is written except an explicit --out file for a case
  package. There is no telemetry and no submission logic; filing a
  case remains the operator's separate voluntary act.

Exit codes: 0 means the call returned a result, 2 means the server
reported the case absent at the pin it read (not_found_at_pin) or
refused a bundle with named missing witnesses, 1 means a transport,
protocol, or usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_ENDPOINT = "https://arc-examination-mcp.fly.dev/mcp"
PROTOCOL_VERSION = "2025-06-18"
CLIENT_INFO = {"name": "arc-examiner-skill", "version": "0.1.3"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def validate_endpoint(endpoint: str) -> str:
    """Refuse endpoints that would send traffic in the clear.

    The default endpoint is ARC's public HTTPS server. An operator may
    point --endpoint at a mirror or a local test server, but plain
    HTTP is accepted only on loopback, so a case bundle in arc-side
    mode can never cross the network unencrypted.
    """
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise McpError(f"endpoint must be an http(s) URL: {endpoint!r}")
    if parsed.scheme == "http" and parsed.hostname not in LOOPBACK_HOSTS:
        raise McpError(
            "refusing plain-HTTP endpoint off loopback; use https so "
            "traffic, and any reviewed bundle, stays encrypted"
        )
    return endpoint


def _origin(url: str) -> tuple[str, str, int | None]:
    parsed = urllib.parse.urlparse(url)
    return (parsed.scheme, (parsed.hostname or "").lower(), parsed.port)


def validate_redirect(current_url: str, new_url: str) -> str:
    """Validate one redirect hop before it is followed.

    Every hop must pass the same transport boundary as the initial
    URL (HTTPS off loopback), so an HTTPS-to-HTTP downgrade is
    refused. Cross-origin redirects are refused outright, so the
    session header and any reviewed bundle can never be forwarded
    to a different origin than the one the operator named.
    """
    validate_endpoint(new_url)
    if _origin(current_url) != _origin(new_url):
        raise McpError(f"refusing cross-origin redirect to {new_url}")
    return new_url


class _GuardedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow only same-origin 307/308 redirects, each hop validated.

    301, 302, and 303 responses to a POST would silently become GET
    requests without the JSON-RPC body, so they are refused rather
    than followed into a protocol error.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if code in (301, 302, 303):
            raise McpError(
                f"refusing HTTP {code} redirect for a POST request; "
                "only 307/308 preserve the request body"
            )
        newurl = urllib.parse.urljoin(req.full_url, newurl)
        validate_redirect(req.full_url, newurl)
        hops = getattr(req, "_arc_redirect_hops", 0)
        if hops >= 5:
            raise McpError("refusing redirect chain longer than 5 hops")
        # 307/308 preserve the method and body exactly. The stdlib
        # handler refuses 308 for POST, so build the follow-up
        # request directly, carrying the original headers (the
        # session header included, safe because the hop is
        # same-origin) and the original body bytes.
        new_headers = {
            key: value
            for key, value in req.headers.items()
            if key.lower() != "content-length"
        }
        new_request = urllib.request.Request(
            newurl,
            data=req.data,
            headers=new_headers,
            method=req.get_method(),
            origin_req_host=req.origin_req_host,
            unverifiable=True,
        )
        new_request._arc_redirect_hops = hops + 1
        return new_request


class McpError(Exception):
    """Transport or protocol failure talking to the MCP endpoint."""


class McpClient:
    """Minimal streamable-HTTP MCP client over the standard library."""

    def __init__(self, endpoint: str, timeout: float = 30.0) -> None:
        self.endpoint = validate_endpoint(endpoint)
        self.timeout = timeout
        self.session_id: str | None = None
        self._next_id = 0
        self._opener = urllib.request.build_opener(_GuardedRedirectHandler())

    def _post(self, payload: dict) -> dict | None:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        request = urllib.request.Request(self.endpoint, data=body, headers=headers, method="POST")
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                session = response.headers.get("Mcp-Session-Id")
                if session:
                    self.session_id = session
                raw = response.read().decode("utf-8")
                content_type = response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            raise McpError(f"endpoint returned HTTP {error.code}: {detail}") from error
        except urllib.error.URLError as error:
            raise McpError(f"could not reach endpoint: {error.reason}") from error
        if not raw.strip():
            return None
        if "text/event-stream" in content_type:
            return self._parse_event_stream(raw)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as error:
            raise McpError(f"endpoint returned non-JSON body: {raw[:200]!r}") from error

    @staticmethod
    def _parse_event_stream(raw: str) -> dict | None:
        """Return the last JSON-RPC message carried by an SSE body."""
        message: dict | None = None
        for line in raw.splitlines():
            if line.startswith("data:"):
                data = line[len("data:"):].strip()
                if not data:
                    continue
                try:
                    message = json.loads(data)
                except json.JSONDecodeError:
                    continue
        return message

    def _call(self, method: str, params: dict | None = None) -> dict:
        self._next_id += 1
        payload: dict = {"jsonrpc": "2.0", "id": self._next_id, "method": method}
        if params is not None:
            payload["params"] = params
        response = self._post(payload)
        if response is None:
            raise McpError(f"empty response to {method}")
        if "error" in response:
            error = response["error"]
            raise McpError(f"{method} failed: {error.get('message', error)}")
        return response.get("result", {})

    def initialize(self) -> dict:
        result = self._call(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": CLIENT_INFO,
            },
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    def call_tool(self, name: str, arguments: dict) -> dict:
        result = self._call("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            text = _result_text(result)
            raise McpError(f"tool {name} returned an error: {text[:500]}")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        text = _result_text(result)
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {"text": text}
        return parsed if isinstance(parsed, dict) else {"result": parsed}


def _result_text(result: dict) -> str:
    parts = []
    for item in result.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            parts.append(item.get("text", ""))
    return "\n".join(parts)


def _exit_code_for(answer: dict) -> int:
    if answer.get("status") == "not_found_at_pin":
        return 2
    if answer.get("found") is False:
        return 2
    result = answer.get("result")
    if isinstance(result, dict) and result.get("outcome") == "refused":
        return 2
    return 0


def _emit(answer: dict) -> int:
    print(json.dumps(answer, indent=2, sort_keys=True))
    return _exit_code_for(answer)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read ARC's published cases through the ARC Examination MCP server."
    )
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT,
                        help=f"MCP endpoint (default {DEFAULT_ENDPOINT}; https required off loopback)")
    parser.add_argument("--timeout", type=float, default=30.0, help="request timeout in seconds")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="record_status: pin, counts, stage distribution, plain-layer coverage")

    list_parser = sub.add_parser("list", help="list_cases: browse published cases")
    list_parser.add_argument("--stage")
    list_parser.add_argument("--contributor")
    list_parser.add_argument("--kind")
    list_parser.add_argument("--limit", type=int)
    list_parser.add_argument("--offset", type=int)

    get_parser = sub.add_parser("get", help="get_case: one case with plain layer and citation")
    get_parser.add_argument("case_id")

    package_parser = sub.add_parser("package", help="get_case_package: portable verifiable bundle")
    package_parser.add_argument("case_id")
    package_parser.add_argument("--out", help="also write the package JSON to this file")

    examine_parser = sub.add_parser("examine", help="examine_published_case: verdict and witnesses")
    examine_parser.add_argument("case_ref")

    inspect_parser = sub.add_parser("inspect", help="inspect_case_status: stage and history")
    inspect_parser.add_argument("case_id")

    sub.add_parser("run-local", help="run_instrument local mode: instrument location and digest, sends no bundle")

    arc_side = sub.add_parser(
        "run-arc-side",
        help="run_instrument arc-side mode: transmits the bundle; requires --i-reviewed-this-bundle",
    )
    arc_side.add_argument("bundle")
    arc_side.add_argument(
        "--i-reviewed-this-bundle",
        action="store_true",
        help="state that you reviewed the bundle and removed anything private before transmitting it",
    )

    args = parser.parse_args(argv)
    try:
        client = McpClient(args.endpoint, timeout=args.timeout)
    except McpError as error:
        print(f"arc_cases: {error}", file=sys.stderr)
        return 1
    try:
        client.initialize()
        if args.command == "status":
            return _emit(client.call_tool("record_status", {}))
        if args.command == "list":
            arguments = {
                key: value
                for key, value in (
                    ("stage", args.stage),
                    ("contributor", args.contributor),
                    ("kind", args.kind),
                    ("limit", args.limit),
                    ("offset", args.offset),
                )
                if value is not None
            }
            return _emit(client.call_tool("list_cases", arguments))
        if args.command == "get":
            return _emit(client.call_tool("get_case", {"case_id": args.case_id}))
        if args.command == "package":
            answer = client.call_tool("get_case_package", {"case_id": args.case_id})
            if args.out and _exit_code_for(answer) == 0:
                with open(args.out, "w", encoding="utf-8") as handle:
                    handle.write(json.dumps(answer, indent=2, sort_keys=True) + "\n")
            return _emit(answer)
        if args.command == "examine":
            return _emit(client.call_tool("examine_published_case", {"case_ref": args.case_ref}))
        if args.command == "inspect":
            return _emit(client.call_tool("inspect_case_status", {"case_id": args.case_id}))
        if args.command == "run-local":
            return _emit(client.call_tool("run_instrument", {"mode": "local"}))
        if args.command == "run-arc-side":
            if not args.i_reviewed_this_bundle:
                print(
                    "refusing: arc-side mode transmits the bundle to ARC's server. "
                    "Review the bundle, remove anything private, then pass "
                    "--i-reviewed-this-bundle. For a run that transmits nothing, "
                    "use run-local and run the instrument yourself.",
                    file=sys.stderr,
                )
                return 1
            with open(args.bundle, encoding="utf-8") as handle:
                bundle = json.load(handle)
            print(
                f"arc_cases: transmitting the reviewed bundle to {client.endpoint} "
                "for an arc-side instrument run. This sends the bundle contents "
                "to that server; it files nothing.",
                file=sys.stderr,
            )
            return _emit(client.call_tool("run_instrument", {"mode": "arc-side", "bundle": bundle}))
    except McpError as error:
        print(f"arc_cases: {error}", file=sys.stderr)
        return 1
    except (OSError, json.JSONDecodeError) as error:
        print(f"arc_cases: could not read bundle: {error}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
