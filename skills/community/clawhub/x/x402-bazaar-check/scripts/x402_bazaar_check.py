#!/usr/bin/env python3
"""Unpaid discoverability check for Coinbase x402 Bazaar metadata.

Probes one or more resource URLs with GET, HEAD, and OPTIONS. It does not
send a wallet, a payment header, a request body, or a settlement. Coinbase
x402 Bazaar has no submit form. A route is indexed only when the 402 challenge
exposes valid extensions.bazaar metadata and one payment has settled through
the CDP facilitator with paymentPayload.resource. This program checks the
unpaid challenge only.
"""

from __future__ import annotations

import argparse
import base64
import errno
import ipaddress
import json
from decimal import Decimal, InvalidOperation
import os
import re
import socket
import ssl
import sys
import urllib.parse
from http import client as http_client

CHECKER = "x402-bazaar-check"
VERSION = "0.1.2"
PRICE_COMPARISON = "https://gist.github.com/epistemedeus/ae7573b6cabde6e8c4f7ef93dccca6ab/9442714cfc0c5d074a3179ed44b4cd387e47ffb8"
CONTACT = "contact@neomorphic.io"
USER_AGENT = f"{CHECKER}/{VERSION} (unpaid read-only; {CONTACT})"
ACCEPT = "application/json, text/plain;q=0.1, */*;q=0.05"
PILOT_HEADER = "X-Pilot-QA"
PILOT_VALUE = "1"

LINE_LIMIT = 8190
LINE_WARN = 6500
MAX_URLS = 16
MAX_REDIRECTS = 3
MAX_BODY = 262144
MAX_SAVED = 262144
MAX_OFFERS = 8
MAX_JSON_DEPTH = 64
STD_B64_RE = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")
MAX_SCHEMA_DEPTH = 12
MAX_MISMATCHES = 8
SAVED_NEXT = {
    "body_only": "Put the same extensions.bazaar object on the PAYMENT-REQUIRED header, save payment-required.b64, and compare again.",
    "missing_header": "Save the PAYMENT-REQUIRED header value as payment-required.b64.",
    "missing_extension": "Add extensions.bazaar to the PAYMENT-REQUIRED header JSON.",
    "differing": "Make the header and body Bazaar declarations the same, including JSON types.",
    "malformed": "Make extensions.bazaar a JSON object on each saved document that declares it.",
    "wrong_version": "Save an x402Version 2 document.",
}

BAZAAR_SPEC = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md"
V2_SPEC = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/x402-specification-v2.md"
HTTP_V2_SPEC = "https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md"
CDP_BAZAAR = "https://docs.cdp.coinbase.com/x402/bazaar"
CDP_FAQ = "https://docs.cdp.coinbase.com/x402/support/faq"
CAIP2_SPEC = "https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md"
ISSUE_3803 = "https://github.com/x402-foundation/x402/issues/3803"
DRAFT_2020 = "https://json-schema.org/draft/2020-12/schema"

CONFORMANCE_URL = "https://neomorphic.io/lab/conformance-index/"
START_URL = "https://samedaydesk.com/start.md"

NEXT_STEP = {
    "summary": (
        "Coinbase x402 Bazaar has no submit form. Indexing requires a 402 that "
        "exposes valid extensions.bazaar metadata and one settled payment through "
        "the CDP facilitator with paymentPayload.resource. This check did not send "
        "a payment. Review the conformance index, then use the seller handoff if a "
        "person should apply the fix."
    ),
    "links": [CONFORMANCE_URL, START_URL],
}

QUERY_METHODS = {"GET", "HEAD", "DELETE"}
BODY_METHODS = {"POST", "PUT", "PATCH"}
HTTP_METHODS = QUERY_METHODS | BODY_METHODS
BODY_TYPES = {"json", "form-data", "text"}
MCP_TRANSPORTS = {"streamable-http", "sse"}
REDIRECTS = {301, 302, 303, 307, 308}
PROBE_METHODS = ("GET", "HEAD", "OPTIONS")

CAIP2_RE = re.compile(r"^[-a-z0-9]{3,8}:[-a-zA-Z0-9]{1,32}$")
AMOUNT_RE = re.compile(r"^(0|[1-9][0-9]{0,77})$")
SCHEME_RE = re.compile(r"^[A-Za-z0-9._-]{1,32}$")
ROUTE_RE = re.compile(r"^/[a-zA-Z0-9_/:.\-~%]+$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._:-]{1,256}$")
MIME_RE = re.compile(r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$")

CREDENTIAL_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization", "password",
    "sig", "signature", "token", "x-amz-signature", "x-goog-signature",
}
SKIPPED_KEYWORDS = {
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else", "pattern",
    "patternProperties", "format", "dependentRequired", "dependentSchemas",
    "prefixItems", "unevaluatedProperties", "unevaluatedItems",
    "contentMediaType", "contentEncoding", "contentSchema",
}
LOOPBACK_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
BANNED_DASHES = ("\u2013", "\u2014")

FIX_NOTE = (
    "Replace every angle-bracket value with this server's own terms. "
    "An angle-bracket value is not a price, a payee, an asset, or a network. "
    "Empty objects are shape examples, not a quoted response."
)


class UsageError(Exception):
    """The command line cannot be used."""


def band(size):
    if size > LINE_LIMIT:
        return "error"
    if size > LINE_WARN:
        return "warning"
    return None


def split_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            parts.extend(split_list(item))
        return parts
    out = []
    for part in str(value).replace("\n", ",").split(","):
        item = part.strip()
        if item:
            out.append(item)
    return out


def truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def printable_ascii(value, limit):
    return (
        isinstance(value, str)
        and 1 <= len(value) <= limit
        and all(32 <= ord(ch) <= 126 for ch in value)
    )


def has_banned_dash(value):
    return isinstance(value, str) and any(mark in value for mark in BANNED_DASHES)


def json_size(value):
    try:
        return len(json.dumps(value, separators=(",", ":")).encode("utf-8"))
    except (TypeError, ValueError):
        return None


def finding(severity, code, message, spec):
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "spec": list(spec),
    }


def add(findings, severity, code, message, spec):
    findings.append(finding(severity, code, message, spec))


def checked_parts(url):
    try:
        parsed = urllib.parse.urlsplit(url)
        parsed.port
    except ValueError as exc:
        raise UsageError("URL has an invalid host or port.") from exc
    return parsed


def checked_url(url, allow_loopback):
    if not isinstance(url, str) or not url or len(url) > 2048:
        return "The URL is missing or longer than 2048 characters.", None
    try:
        parsed = checked_parts(url)
    except UsageError as exc:
        return str(exc), None
    host = parsed.hostname
    if parsed.scheme not in {"https", "http"} or not host:
        return "Only https URLs are probed. Loopback http is available with --allow-loopback.", None
    if parsed.username is not None or parsed.password is not None:
        return "Refusing a URL that contains userinfo.", None
    if parsed.fragment:
        return "Refusing a URL that contains a fragment.", None
    if any(key.lower() in CREDENTIAL_QUERY_KEYS for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)):
        return "Refusing a URL that contains credential query parameters.", None
    literal_host = host.strip("[]")
    literal_ip = None
    try:
        literal_ip = ipaddress.ip_address(literal_host)
    except ValueError:
        literal_ip = None
    named_loopback = host.lower().rstrip(".") in LOOPBACK_NAMES
    if parsed.scheme != "https" and literal_ip is None and not named_loopback:
        return "Only https URLs are probed. Loopback http is available with --allow-loopback.", None
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return "DNS lookup failed.", None
    ips = []
    records = []
    for info in infos:
        raw = info[4][0].split("%", 1)[0]
        if raw.startswith("::ffff:"):
            raw = raw.removeprefix("::ffff:")
        try:
            ips.append(ipaddress.ip_address(raw))
        except ValueError:
            return "DNS returned an unreadable address.", None
        records.append(info)
    if not ips:
        return "DNS returned no addresses.", None
    if all(ip.is_loopback for ip in ips):
        if not allow_loopback:
            return "Loopback is allowed only with --allow-loopback.", None
        return None, records
    if not all(ip.is_global for ip in ips):
        return "The host resolves to a non-public address. This check does not send to that address.", None
    if parsed.scheme != "https":
        return "Only https URLs are probed. Loopback http is available with --allow-loopback.", None
    return None, records


def guard_url(url, allow_loopback):
    refusal, _records = checked_url(url, allow_loopback)
    return refusal


def request_target(parsed):
    path = parsed.path or "/"
    if parsed.query:
        return f"{path}?{parsed.query}"
    return path


def display_url(url):
    try:
        parsed = checked_parts(url)
    except UsageError:
        return "[invalid URL]"
    host = parsed.hostname or ""
    port = parsed.port
    if port and not ((parsed.scheme == "https" and port == 443) or (parsed.scheme == "http" and port == 80)):
        netloc = f"{host}:{port}"
    else:
        netloc = host
    query = parsed.query
    if parsed.username is not None or any(
        key.lower() in CREDENTIAL_QUERY_KEYS for key, _ in urllib.parse.parse_qsl(query, keep_blank_values=True)
    ):
        query = ""
    return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path, query, ""))


def resolve_pointer(document, pointer):
    if pointer == "#":
        return document
    if not isinstance(pointer, str) or not pointer.startswith("#/"):
        raise KeyError(pointer)
    node = document
    for part in pointer[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            raise KeyError(pointer)
    return node


def type_ok(expected, instance):
    names = expected if isinstance(expected, list) else [expected]
    for name in names:
        if name == "object" and isinstance(instance, dict):
            return True
        if name == "array" and isinstance(instance, list):
            return True
        if name == "string" and isinstance(instance, str):
            return True
        if name == "boolean" and isinstance(instance, bool):
            return True
        if name == "integer" and isinstance(instance, int) and not isinstance(instance, bool):
            return True
        if name == "number" and isinstance(instance, (int, float)) and not isinstance(instance, bool):
            return True
        if name == "null" and instance is None:
            return True
    return False


def validate_instance(schema, instance, document, path, out, depth, seen_refs):
    if len(out) >= MAX_MISMATCHES:
        return
    if depth > MAX_SCHEMA_DEPTH:
        out.append(f"{path} exceeded schema depth")
        return
    if isinstance(schema, bool):
        if schema is False:
            out.append(f"{path} is rejected by a false schema")
        return
    if not isinstance(schema, dict):
        out.append(f"{path} schema is not an object")
        return
    ref = schema.get("$ref")
    if isinstance(ref, str):
        if ref in seen_refs:
            out.append(f"{path} has a cyclic $ref")
            return
        try:
            target = resolve_pointer(document, ref)
        except KeyError:
            out.append(f"{path} $ref does not resolve")
            return
        validate_instance(target, instance, document, path, out, depth + 1, seen_refs | {ref})
    expected = schema.get("type")
    if expected is not None and not type_ok(expected, instance):
        shown = expected if isinstance(expected, str) else "listed type"
        out.append(f"{path} does not match type {shown}")
        return
    if "const" in schema and instance != schema["const"]:
        out.append(f"{path} does not equal const")
        return
    enum = schema.get("enum")
    if isinstance(enum, list) and instance not in enum:
        out.append(f"{path} is not in enum")
        return
    if isinstance(instance, str):
        min_length = schema.get("minLength")
        max_length = schema.get("maxLength")
        if isinstance(min_length, int) and not isinstance(min_length, bool) and len(instance) < min_length:
            out.append(f"{path} is shorter than minLength")
        if isinstance(max_length, int) and not isinstance(max_length, bool) and len(instance) > max_length:
            out.append(f"{path} is longer than maxLength")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if isinstance(minimum, (int, float)) and not isinstance(minimum, bool) and instance < minimum:
            out.append(f"{path} is below minimum")
        if isinstance(maximum, (int, float)) and not isinstance(maximum, bool) and instance > maximum:
            out.append(f"{path} is above maximum")
    if isinstance(instance, dict):
        required = schema.get("required")
        if isinstance(required, list):
            for key in required:
                if isinstance(key, str) and key not in instance:
                    out.append(f"{path}.{key} is required")
        properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        additional = schema.get("additionalProperties", True)
        for key, value in list(instance.items())[:40]:
            child = f"{path}.{key}"
            if key in properties:
                validate_instance(properties[key], value, document, child, out, depth + 1, seen_refs)
            elif additional is False:
                out.append(f"{child} is not allowed")
            elif isinstance(additional, dict):
                validate_instance(additional, value, document, child, out, depth + 1, seen_refs)
    if isinstance(instance, list):
        items = schema.get("items")
        if isinstance(items, (dict, bool)):
            for index, value in enumerate(instance[:40]):
                validate_instance(items, value, document, f"{path}[{index}]", out, depth + 1, seen_refs)


def walk_schema(node, document, path, problems, keywords, seen):
    if isinstance(node, list):
        for index, item in enumerate(node[:80]):
            walk_schema(item, document, f"{path}[{index}]", problems, keywords, seen)
        return
    if not isinstance(node, dict):
        return
    marker = id(node)
    if marker in seen:
        return
    seen.add(marker)
    for key, value in node.items():
        if key in SKIPPED_KEYWORDS:
            keywords.add(key)
        if key == "$ref" and isinstance(value, str):
            if value != "#" and not value.startswith("#/"):
                problems.append(f"{path} $ref is not a same-document JSON pointer")
            else:
                try:
                    resolve_pointer(document, value)
                except KeyError:
                    problems.append(f"{path} $ref does not resolve")
        elif key == "$id" and isinstance(value, str) and not value.startswith("#"):
            problems.append(f"{path} $id is not a same-document fragment")
        walk_schema(value, document, f"{path}.{key}", problems, keywords, seen)


def canonical_amount(value):
    return isinstance(value, str) and AMOUNT_RE.fullmatch(value) is not None


def caip2_network(value):
    return isinstance(value, str) and CAIP2_RE.fullmatch(value) is not None


def positive_timeout(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def token_value(value):
    return isinstance(value, str) and TOKEN_RE.fullmatch(value) is not None and not has_banned_dash(value)


def route_template_problem(value):
    if not isinstance(value, str) or not value:
        return "routeTemplate must be a non-empty string"
    if not value.startswith("/"):
        return "routeTemplate must start with /"
    if ROUTE_RE.fullmatch(value) is None:
        return "routeTemplate has characters outside the bazaar path set"
    decoded = urllib.parse.unquote(value)
    if ".." in decoded or "://" in decoded:
        return "routeTemplate decodes to a traversal or a scheme"
    return None


def icon_problem(value):
    if not isinstance(value, str) or not value or len(value) > 2048:
        return "iconUrl must be a string of at most 2048 characters"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return "iconUrl contains a control character"
    try:
        parsed = urllib.parse.urlsplit(value)
        parsed.port
    except ValueError:
        return "iconUrl is not a URL"
    host = parsed.hostname
    if parsed.scheme not in {"http", "https"} or not host or parsed.username is not None:
        return "iconUrl must be an absolute http or https URL without userinfo"
    decoded = urllib.parse.unquote(host).lower().rstrip(".")
    if decoded in LOOPBACK_NAMES or decoded.isdigit() or decoded.startswith("0x"):
        return "iconUrl host is not public"
    try:
        ipaddress.ip_address(decoded)
        return "iconUrl host is an IP literal"
    except ValueError:
        return None


def resource_meta_notes(resource):
    notes = []
    if "serviceName" in resource:
        if not printable_ascii(resource.get("serviceName"), 32):
            notes.append("serviceName is not printable ASCII of 1 to 32 characters")
    if "tags" in resource:
        tags = resource.get("tags")
        if not isinstance(tags, list):
            notes.append("tags is not an array")
        else:
            seen = set()
            if len(tags) > 5:
                notes.append("tags has more than 5 entries")
            for tag in tags:
                if not printable_ascii(tag, 32):
                    notes.append("a tag is not printable ASCII of 1 to 32 characters")
                    break
                key = tag.lower()
                if key in seen:
                    notes.append("tags repeats a value under case-insensitive comparison")
                    break
                seen.add(key)
    if "iconUrl" in resource:
        problem = icon_problem(resource.get("iconUrl"))
        if problem:
            notes.append(problem)
    if "description" in resource and not isinstance(resource.get("description"), str):
        notes.append("description is not a string")
    if "mimeType" in resource and not isinstance(resource.get("mimeType"), str):
        notes.append("mimeType is not a string")
    return notes


def lint_input(payload):
    messages = []
    if not isinstance(payload, dict):
        return ["extensions.bazaar.info.input must be an object"]
    kind = payload.get("type")
    if kind == "http":
        method = payload.get("method")
        if not isinstance(method, str) or method not in HTTP_METHODS:
            messages.append("input.method must be GET, HEAD, DELETE, POST, PUT, or PATCH")
            return messages
        if method in QUERY_METHODS and ("body" in payload or "bodyType" in payload):
            messages.append(f"input.method is {method} and the object also has a body field")
        if method in BODY_METHODS:
            body_type = payload.get("bodyType")
            if not isinstance(body_type, str) or body_type not in BODY_TYPES or "body" not in payload:
                messages.append("body methods require bodyType json, form-data, or text, and body")
        if "queryParams" in payload and not isinstance(payload.get("queryParams"), dict):
            messages.append("input.queryParams must be an object when it is present")
        if "pathParams" in payload and not isinstance(payload.get("pathParams"), dict):
            messages.append("input.pathParams must be an object when it is present")
        headers = payload.get("headers")
        if "headers" in payload:
            if not isinstance(headers, dict) or any(not isinstance(item, str) for item in headers.values()):
                messages.append("input.headers must be an object of strings when it is present")
        return messages
    if kind == "mcp":
        tool_name = payload.get("toolName")
        if not isinstance(tool_name, str) or not tool_name.strip() or len(tool_name) > 128:
            messages.append("MCP input requires a toolName string of 1 to 128 characters")
        schema = payload.get("inputSchema")
        if not isinstance(schema, dict):
            messages.append("MCP input requires an inputSchema object")
        elif "type" in schema and schema.get("type") != "object":
            messages.append("MCP inputSchema.type must be object when it is present")
        transport = payload.get("transport")
        if transport is not None and (not isinstance(transport, str) or transport not in MCP_TRANSPORTS):
            messages.append("MCP input.transport must be streamable-http or sse when it is present")
        if "description" in payload and not isinstance(payload.get("description"), str):
            messages.append("MCP input.description must be a string when it is present")
        if "example" in payload and not isinstance(payload.get("example"), dict):
            messages.append("MCP input.example must be an object when it is present")
        return messages
    return ["extensions.bazaar.info.input.type must be http or mcp"]


def safe_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return False
    try:
        parsed = checked_parts(value)
    except UsageError:
        return False
    return (parsed.scheme in {"https", "http"} and bool(parsed.hostname) and parsed.username is None
            and not parsed.fragment and not any(
                key.lower() in CREDENTIAL_QUERY_KEYS
                for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
            ))


def same_url(left, right):
    def norm(value):
        parsed = checked_parts(value)
        path = parsed.path or "/"
        if path != "/" and path.endswith("/"):
            path = path[:-1]
        port = parsed.port
        host = (parsed.hostname or "").lower()
        netloc = host if port is None else f"{host}:{port}"
        return (parsed.scheme.lower(), netloc, path, parsed.query)

    try:
        return norm(left) == norm(right)
    except UsageError:
        return False


def offer_summary(index, offer):
    if not isinstance(offer, dict):
        return {"index": index, "validShape": False}
    amount = offer.get("amount")
    return {
        "index": index,
        "scheme": offer.get("scheme") if isinstance(offer.get("scheme"), str) else None,
        "network": offer.get("network") if isinstance(offer.get("network"), str) else None,
        "amount": amount if isinstance(amount, str) and len(amount) <= 80 else None,
        "amountType": type(amount).__name__,
        "asset": offer.get("asset") if token_value(offer.get("asset")) else None,
        "payTo": offer.get("payTo") if token_value(offer.get("payTo")) else None,
        "maxTimeoutSeconds": offer.get("maxTimeoutSeconds") if positive_timeout(offer.get("maxTimeoutSeconds")) else None,
    }


def lint_offers(document, findings):
    accepts = document.get("accepts") if isinstance(document, dict) else None
    if not isinstance(accepts, list) or not accepts:
        add(findings, "error", "accepts_missing", "PaymentRequired.accepts must be a non-empty array.", [V2_SPEC])
        return
    if len(accepts) > MAX_OFFERS:
        add(
            findings,
            "warning",
            "accepts_capped",
            f"accepts has {len(accepts)} entries. This check validated the first {MAX_OFFERS}.",
            [V2_SPEC],
        )
    for index, offer in enumerate(accepts[:MAX_OFFERS]):
        prefix = f"accepts[{index}]"
        if not isinstance(offer, dict):
            add(findings, "error", "offer_scheme", f"{prefix} must be an object.", [V2_SPEC])
            continue
        scheme = offer.get("scheme")
        if SCHEME_RE.fullmatch(scheme) is None if isinstance(scheme, str) else True:
            add(findings, "error", "offer_scheme", f"{prefix}.scheme must be a short scheme token.", [V2_SPEC])
        network = offer.get("network")
        if not caip2_network(network):
            shown = network if isinstance(network, str) and len(network) <= 64 else type(network).__name__
            add(
                findings,
                "error",
                "offer_network",
                f"{prefix}.network is {shown}. x402 v2 requires a CAIP-2 id, namespace:reference.",
                [V2_SPEC, CAIP2_SPEC],
            )
        if not canonical_amount(offer.get("amount")):
            add(
                findings,
                "error",
                "offer_amount",
                (
                    f"{prefix}.amount must be a decimal string of atomic token units with no "
                    "leading zero, sign, or fraction. This check does not convert it."
                ),
                [V2_SPEC],
            )
        if not token_value(offer.get("asset")):
            add(findings, "error", "offer_asset", f"{prefix}.asset must be a non-empty token string.", [V2_SPEC])
        if not token_value(offer.get("payTo")):
            add(findings, "error", "offer_payto", f"{prefix}.payTo must be a non-empty recipient string.", [V2_SPEC])
        if not positive_timeout(offer.get("maxTimeoutSeconds")):
            add(
                findings,
                "error",
                "offer_timeout",
                f"{prefix}.maxTimeoutSeconds must be a positive whole number.",
                [V2_SPEC],
            )
        if "extra" in offer and not isinstance(offer.get("extra"), dict):
            add(findings, "error", "offer_extra", f"{prefix}.extra must be an object when it is present.", [V2_SPEC])


def lint_bazaar(document, findings):
    extensions = document.get("extensions") if isinstance(document, dict) else None
    bazaar = extensions.get("bazaar") if isinstance(extensions, dict) else None
    version = document.get("x402Version") if isinstance(document, dict) else None
    if not isinstance(bazaar, dict):
        if version == 1:
            add(
                findings,
                "error",
                "bazaar_v1",
                "The 402 says x402Version 1 and has no extensions.bazaar object. Current Bazaar indexing reads extensions.bazaar on an x402 v2 402.",
                [BAZAAR_SPEC, CDP_BAZAAR, CDP_FAQ],
            )
        else:
            add(
                findings,
                "error",
                "bazaar_missing",
                "402 challenge has no extensions.bazaar object. Coinbase Bazaar indexing reads that discovery metadata. There is no submit form.",
                [BAZAAR_SPEC, CDP_BAZAAR, CDP_FAQ],
            )
        return
    if version == 1:
        add(
            findings,
            "error",
            "bazaar_v1",
            "The 402 says x402Version 1 and also carries extensions.bazaar. Declare discovery on x402 v2.",
            [BAZAAR_SPEC, CDP_BAZAAR],
        )
    info = bazaar.get("info")
    if not isinstance(info, dict):
        add(findings, "error", "bazaar_info", "extensions.bazaar.info must be an object.", [BAZAAR_SPEC])
        payload = None
    else:
        payload = info.get("input")
        messages = lint_input(payload)
        query_body = [item for item in messages if "body field" in item]
        other = [item for item in messages if item not in query_body]
        for item in query_body:
            add(findings, "error", "bazaar_query_body", item + ".", [BAZAAR_SPEC])
        for item in other:
            add(findings, "error", "bazaar_input", item + ".", [BAZAAR_SPEC])
        if "output" in info:
            output = info.get("output")
            if not isinstance(output, dict) or not isinstance(output.get("type"), str) or not output.get("type").strip():
                add(
                    findings,
                    "error",
                    "bazaar_output",
                    "extensions.bazaar.info.output must be an object with a type string when it is present.",
                    [BAZAAR_SPEC],
                )
            elif json_size(output.get("example")) and json_size(output.get("example")) > 8192:
                add(findings, "warning", "bazaar_output", "info.output.example is larger than 8192 bytes.", [BAZAAR_SPEC])
    schema = bazaar.get("schema")
    if not isinstance(schema, dict):
        add(findings, "error", "bazaar_schema", "extensions.bazaar.schema must be a JSON Schema object.", [BAZAAR_SPEC, DRAFT_2020])
    else:
        if schema.get("$schema") != DRAFT_2020:
            add(
                findings,
                "warning",
                "bazaar_schema_draft",
                f"extensions.bazaar.schema $schema should be {DRAFT_2020}.",
                [BAZAAR_SPEC, DRAFT_2020],
            )
        required = schema.get("required")
        properties = schema.get("properties")
        has_input = isinstance(required, list) and "input" in required and isinstance(properties, dict) and "input" in properties
        if not has_input:
            add(findings, "error", "bazaar_schema", "extensions.bazaar.schema must require input and define properties.input.", [BAZAAR_SPEC, DRAFT_2020])
        problems = []
        keywords = set()
        walk_schema(schema, schema, "schema", problems, keywords, set())
        if problems:
            add(
                findings,
                "error",
                "bazaar_schema_ref",
                "extensions.bazaar.schema has an external or unresolved $ref or $id. " + problems[0] + ".",
                [BAZAAR_SPEC],
            )
        elif keywords:
            names = ", ".join(sorted(keywords))
            add(
                findings,
                "warning",
                "schema_keyword_skipped",
                f"The bazaar schema uses JSON Schema keywords this check does not evaluate: {names}. Those constraints were not applied.",
                [BAZAAR_SPEC, DRAFT_2020],
            )
        if not problems and isinstance(info, dict):
            mismatches = []
            validate_instance(schema, info, schema, "info", mismatches, 0, set())
            if mismatches:
                shown = "; ".join(mismatches[:MAX_MISMATCHES])
                add(
                    findings,
                    "error",
                    "bazaar_schema_mismatch",
                    "extensions.bazaar.info does not match extensions.bazaar.schema. " + shown + ".",
                    [BAZAAR_SPEC, DRAFT_2020],
                )
    template = bazaar.get("routeTemplate")
    if "routeTemplate" in bazaar:
        problem = route_template_problem(template)
        if problem:
            add(
                findings,
                "warning",
                "route_template",
                problem + ". Facilitators discard an invalid routeTemplate and fall back to the concrete path.",
                [BAZAAR_SPEC],
            )


def lint_document(document, probed_url, findings):
    if not isinstance(document, dict):
        add(findings, "error", "payment_required_undecodable", "PAYMENT-REQUIRED did not decode to an object.", [V2_SPEC])
        return
    version = document.get("x402Version")
    if isinstance(version, bool) or not isinstance(version, int):
        add(findings, "error", "x402_version", "x402Version must be the number 2.", [V2_SPEC])
    elif version != 2 and version != 1:
        add(findings, "error", "x402_version", f"x402Version is {version}. Bazaar discovery uses version 2.", [V2_SPEC, BAZAAR_SPEC])
    resource = document.get("resource")
    if not isinstance(resource, dict):
        add(findings, "error", "resource_missing", "PaymentRequired.resource must be an object with a url.", [V2_SPEC])
    else:
        url = resource.get("url")
        if not safe_url(url):
            add(findings, "error", "resource_url", "resource.url must be an absolute http or https URL without userinfo.", [V2_SPEC])
        elif probed_url and safe_url(probed_url) and not same_url(url, probed_url):
            add(
                findings,
                "warning",
                "resource_url_differs",
                "resource.url does not match the probed URL. Dynamic routes can differ. The observed value was kept.",
                [V2_SPEC],
            )
        notes = resource_meta_notes(resource)
        if notes:
            add(
                findings,
                "warning",
                "resource_meta",
                "Facilitators soft-drop invalid service metadata. " + "; ".join(notes) + ".",
                [BAZAAR_SPEC, V2_SPEC],
            )
    lint_offers(document, findings)
    lint_bazaar(document, findings)


def document_summary(document):
    summary = {
        "x402Version": None,
        "bazaar": False,
        "inputType": None,
        "inputMethod": None,
        "toolName": None,
        "outputPresent": False,
        "schemaPresent": False,
        "networks": [],
        "offers": [],
        "routeTemplatePresent": False,
        "challengeReady": False,
    }
    if not isinstance(document, dict):
        return summary
    version = document.get("x402Version")
    if isinstance(version, int) and not isinstance(version, bool):
        summary["x402Version"] = version
    extensions = document.get("extensions")
    bazaar = extensions.get("bazaar") if isinstance(extensions, dict) else None
    if isinstance(bazaar, dict):
        summary["bazaar"] = True
        summary["schemaPresent"] = isinstance(bazaar.get("schema"), dict)
        summary["routeTemplatePresent"] = "routeTemplate" in bazaar
        info = bazaar.get("info") if isinstance(bazaar.get("info"), dict) else {}
        payload = info.get("input") if isinstance(info.get("input"), dict) else {}
        if payload.get("type") in ("http", "mcp"):
            summary["inputType"] = payload.get("type")
        if isinstance(payload.get("method"), str):
            summary["inputMethod"] = payload.get("method")
        if isinstance(payload.get("toolName"), str):
            summary["toolName"] = payload.get("toolName")[:128]
        summary["outputPresent"] = isinstance(info.get("output"), dict)
    accepts = document.get("accepts")
    if isinstance(accepts, list):
        for index, offer in enumerate(accepts[:MAX_OFFERS]):
            summary["offers"].append(offer_summary(index, offer))
            if isinstance(offer, dict) and isinstance(offer.get("network"), str):
                summary["networks"].append(offer.get("network")[:64])
    return summary


def placeholder(path, token, placeholders):
    placeholders.append(path)
    return token


def copy_description(resource):
    value = resource.get("description") if isinstance(resource, dict) else None
    if printable_ascii(value, 240) and "<" not in value and not has_banned_dash(value):
        return value, False
    return "<what-this-route-returns>", True


def sanitized_input(payload):
    if lint_input(payload):
        return None
    if json_size(payload) is None or json_size(payload) > 4096:
        return None
    if has_banned_dash(json.dumps(payload, ensure_ascii=False)):
        return None
    return json.loads(json.dumps(payload))


def minimal_input(payload):
    if isinstance(payload, dict) and payload.get("type") == "mcp":
        tool_name = payload.get("toolName")
        name = tool_name if isinstance(tool_name, str) and tool_name.strip() and len(tool_name) <= 128 else None
        return {
            "type": "mcp",
            "toolName": name,
            "inputSchema": {"type": "object", "properties": {}},
        }
    method = "GET"
    if isinstance(payload, dict) and isinstance(payload.get("method"), str) and payload["method"] in HTTP_METHODS:
        method = payload["method"]
    if method in BODY_METHODS:
        return {"type": "http", "method": method, "bodyType": "json", "body": {}}
    return {"type": "http", "method": method, "queryParams": {}}


def schema_for_input(payload):
    if payload.get("type") == "mcp":
        properties = {
            "type": {"type": "string", "const": "mcp"},
            "toolName": {"type": "string"},
            "inputSchema": {"type": "object"},
        }
        required = ["type", "toolName", "inputSchema"]
        if "description" in payload:
            properties["description"] = {"type": "string"}
        if "transport" in payload:
            properties["transport"] = {"type": "string", "enum": ["streamable-http", "sse"]}
        if "example" in payload:
            properties["example"] = {"type": "object"}
    else:
        method = payload.get("method")
        group = ["GET", "HEAD", "DELETE"] if method in QUERY_METHODS else ["POST", "PUT", "PATCH"]
        properties = {
            "type": {"type": "string", "const": "http"},
            "method": {"type": "string", "enum": group},
        }
        required = ["type", "method"]
        for key in ("queryParams", "headers", "pathParams"):
            if key in payload:
                properties[key] = {"type": "object"}
        if method in BODY_METHODS:
            properties["bodyType"] = {"type": "string", "enum": ["json", "form-data", "text"]}
            properties["body"] = {}
            required.extend(["bodyType", "body"])
    return {
        "$schema": DRAFT_2020,
        "type": "object",
        "properties": {
            "input": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
            "output": {
                "type": "object",
                "properties": {
                    "type": {"type": "string"},
                    "example": {},
                },
                "required": ["type"],
            },
        },
        "required": ["input"],
    }


def output_for(info):
    output = info.get("output") if isinstance(info, dict) else None
    if not isinstance(output, dict) or not isinstance(output.get("type"), str) or not output.get("type").strip():
        return {"type": "json", "example": {}}
    example = output.get("example", {})
    if "example" in output and (json_size(example) is None or json_size(example) > 1024 or has_banned_dash(json.dumps(example, ensure_ascii=False))):
        example = {}
    cleaned = {"type": output["type"][:64]}
    if "example" in output:
        cleaned["example"] = example
    return cleaned


def fix_offer(offer, index, placeholders):
    source = offer if isinstance(offer, dict) else {}
    prefix = f"accepts[{index}]"
    scheme = source.get("scheme")
    network = source.get("network")
    amount = source.get("amount")
    asset = source.get("asset")
    pay_to = source.get("payTo")
    timeout = source.get("maxTimeoutSeconds")
    fixed = {
        "scheme": scheme if isinstance(scheme, str) and SCHEME_RE.fullmatch(scheme) else placeholder(f"{prefix}.scheme", "<scheme>", placeholders),
        "network": network if caip2_network(network) else placeholder(f"{prefix}.network", "<caip-2-network>", placeholders),
        "amount": amount if canonical_amount(amount) else placeholder(f"{prefix}.amount", "<atomic-units-decimal-string>", placeholders),
        "asset": asset if token_value(asset) else placeholder(f"{prefix}.asset", "<asset>", placeholders),
        "payTo": pay_to if token_value(pay_to) else placeholder(f"{prefix}.payTo", "<payee>", placeholders),
        "maxTimeoutSeconds": timeout if positive_timeout(timeout) else placeholder(f"{prefix}.maxTimeoutSeconds", "<positive-integer-seconds>", placeholders),
    }
    extra = source.get("extra")
    if isinstance(extra, dict):
        size = json_size(extra)
        if size is not None and size <= 4096:
            fixed["extra"] = json.loads(json.dumps(extra))
    return fixed


def build_fix_snippet(document, probed_url):
    placeholders = []
    resource_in = document.get("resource") if isinstance(document, dict) and isinstance(document.get("resource"), dict) else {}
    if safe_url(resource_in.get("url")) and urllib.parse.urlsplit(resource_in.get("url")).scheme == "https":
        resource_url = resource_in.get("url")
    elif isinstance(probed_url, str) and safe_url(probed_url) and urllib.parse.urlsplit(probed_url).scheme == "https":
        resource_url = probed_url
    else:
        resource_url = placeholder("resource.url", "<resource-url>", placeholders)
    description, invented_description = copy_description(resource_in)
    if invented_description:
        placeholders.append("resource.description")
    resource = {"url": resource_url, "description": description}
    mime = resource_in.get("mimeType")
    if isinstance(mime, str) and MIME_RE.fullmatch(mime) and len(mime) <= 128:
        resource["mimeType"] = mime
    if printable_ascii(resource_in.get("serviceName"), 32):
        resource["serviceName"] = resource_in["serviceName"]
    tags = resource_in.get("tags")
    if isinstance(tags, list) and tags and not resource_meta_notes({"tags": tags}):
        resource["tags"] = list(tags)
    if "iconUrl" in resource_in and icon_problem(resource_in.get("iconUrl")) is None:
        resource["iconUrl"] = resource_in["iconUrl"]
    accepts_in = document.get("accepts") if isinstance(document, dict) and isinstance(document.get("accepts"), list) else []
    if not accepts_in:
        accepts = [fix_offer({}, 0, placeholders)]
    else:
        accepts = [fix_offer(offer, index, placeholders) for index, offer in enumerate(accepts_in[:MAX_OFFERS])]
    extensions = document.get("extensions") if isinstance(document, dict) and isinstance(document.get("extensions"), dict) else {}
    bazaar = extensions.get("bazaar") if isinstance(extensions.get("bazaar"), dict) else {}
    info = bazaar.get("info") if isinstance(bazaar.get("info"), dict) else {}
    payload = info.get("input") if isinstance(info.get("input"), dict) else {}
    cleaned = sanitized_input(payload)
    if cleaned is None:
        cleaned = minimal_input(payload)
        if cleaned.get("type") == "mcp" and not cleaned.get("toolName"):
            cleaned["toolName"] = placeholder("extensions.bazaar.info.input.toolName", "<tool-name>", placeholders)
    else:
        cleaned = dict(cleaned)
    if cleaned.get("type") == "mcp" and not isinstance(cleaned.get("inputSchema"), dict):
        cleaned["inputSchema"] = {"type": "object", "properties": {}}
    extension = {
        "info": {"input": cleaned, "output": output_for(info)},
        "schema": schema_for_input(cleaned),
    }
    template = bazaar.get("routeTemplate")
    if "routeTemplate" in bazaar and route_template_problem(template) is None:
        extension["routeTemplate"] = template
    payment = {
        "x402Version": 2,
        "error": "Payment required",
        "resource": resource,
        "accepts": accepts,
        "extensions": {"bazaar": extension},
    }
    return {
        "note": FIX_NOTE,
        "placeholders": placeholders,
        "paymentRequired": payment,
    }


def reject_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError("JSON object has a duplicate key.")
        seen[key] = value
    return seen


def reject_json_constant(_name):
    raise ValueError("JSON number exceeds the saved input limit.")


def saved_decimal(text):
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Invalid number.") from exc


def saved_json_problem(value):
    stack = [(value, 1)]
    while stack:
        node, depth = stack.pop()
        if depth > MAX_JSON_DEPTH:
            return "JSON is nested too deeply."
        if isinstance(node, Decimal) and not node.is_zero() and abs(node.adjusted()) > 308:
            return "JSON number exceeds the saved input limit."
        if isinstance(node, dict):
            stack.extend((child, depth + 1) for child in node.values())
        elif isinstance(node, list):
            stack.extend((child, depth + 1) for child in node)
    return None


def parse_json_object(text, strict=False):
    if strict:
        parsed = json.loads(
            text,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_json_constant,
            parse_float=saved_decimal,
        )
        problem = saved_json_problem(parsed)
        if problem:
            raise ValueError(problem)
    else:
        parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("JSON did not decode to an object.")
    return parsed


def decode_standard_b64(text):
    if any(ch.isspace() for ch in text) or not STD_B64_RE.fullmatch(text) or len(text) % 4:
        raise ValueError("PAYMENT-REQUIRED is not standard base64.")
    try:
        decoded = base64.b64decode(text, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("PAYMENT-REQUIRED is not standard base64.") from exc
    if base64.b64encode(decoded).decode("ascii") != text:
        raise ValueError("PAYMENT-REQUIRED is not standard base64.")
    return decoded


def decode_payment_required(value, saved_standard=False):
    text = str(value).strip().lstrip("\ufeff")
    if not text:
        raise ValueError("PAYMENT-REQUIRED is empty.")
    if saved_standard:
        decoded = decode_standard_b64(text)
        return parse_json_object(decoded.decode("utf-8").lstrip("\ufeff").strip(), strict=True)
    if len(text) >= 2 and text[0] == text[-1] == '"':
        try:
            loaded = json.loads(text)
        except json.JSONDecodeError:
            loaded = None
        if isinstance(loaded, dict):
            return loaded
        if isinstance(loaded, str):
            text = loaded.strip()
    if text.startswith("{") or text.startswith("["):
        parsed = json.loads(text)
    else:
        compact = "".join(text.split())
        padded = compact.replace("-", "+").replace("_", "/")
        padded += "=" * ((-len(padded)) % 4)
        try:
            decoded = base64.b64decode(padded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise ValueError("PAYMENT-REQUIRED is not base64 JSON.") from exc
        parsed = json.loads(decoded.decode("utf-8").lstrip("\ufeff").strip())
    if not isinstance(parsed, dict):
        raise ValueError("PAYMENT-REQUIRED did not decode to an object.")
    return parsed


def response_message(raw_lines):
    messages = []
    current = []
    for line in raw_lines or []:
        current.append(line)
        if line in (b"\r\n", b"\n", b""):
            messages.append(current)
            current = []
    if current:
        messages.append(current)
    chosen = None
    for message in messages:
        if message and message[0].upper().startswith(b"HTTP/"):
            chosen = message
    if chosen is None and messages:
        chosen = messages[-1]
    return chosen or []


def header_fields(message):
    fields = []
    body = message[1:-1] if len(message) >= 2 else message[1:]
    for raw in body:
        if not raw or raw in (b"\r\n", b"\n"):
            continue
        if raw[:1] in (b" ", b"\t") and fields:
            fields[-1]["raw"].append(raw)
            extra = raw.strip(b" \t\r\n")
            if extra:
                fields[-1]["valueRaw"] += b" " + extra
            continue
        if b":" not in raw:
            continue
        name, rest = raw.split(b":", 1)
        fields.append({
            "name": name.decode("iso-8859-1").strip(),
            "raw": [raw],
            "valueRaw": rest.strip(b" \t\r\n"),
        })
    return fields


def summarize_capture(raw_lines):
    message = response_message(raw_lines)
    block = sum(len(line) for line in message)
    fields = header_fields(message)
    payment = [field for field in fields if field["name"].lower() == "payment-required"]
    chosen = max(payment, key=lambda field: len(field["valueRaw"])) if payment else None
    other = []
    for field in fields:
        if field["name"].lower() == "payment-required":
            continue
        other.append({
            "name": field["name"][:80],
            "rawLineBytes": sum(len(part) for part in field["raw"]),
        })
    status_bytes = len(message[0]) if message else 0
    return {
        "rawLineBytes": 0 if chosen is None else sum(len(part) for part in chosen["raw"]),
        "valueBytes": 0 if chosen is None else len(chosen["valueRaw"]),
        "headerBlockBytes": block,
        "paymentRequiredPresent": chosen is not None,
        "statusLineBytes": status_bytes,
        "otherLines": other,
    }


def public_accounting(accounting):
    return {
        "rawLineBytes": int(accounting.get("rawLineBytes") or 0),
        "valueBytes": int(accounting.get("valueBytes") or 0),
        "headerBlockBytes": int(accounting.get("headerBlockBytes") or 0),
        "paymentRequiredPresent": bool(accounting.get("paymentRequiredPresent")),
    }


class AccountingResponse(http_client.HTTPResponse):
    def begin(self):
        self.captured = []
        original = self.fp.readline

        def tap(limit=-1):
            line = original(limit)
            self.captured.append(line)
            return line

        self.fp.readline = tap
        try:
            super().begin()
        finally:
            self.fp.readline = original


def empty_probe(method, url):
    return {
        "method": method,
        "url": display_url(url),
        "finalUrl": display_url(url),
        "status": None,
        "redirects": 0,
        "headerAccounting": public_accounting({}),
        "allow": None,
        "error": None,
    }


def read_body(response, method):
    if method != "GET":
        response.read(4096)
        return b"", False
    raw = response.read(MAX_BODY + 1)
    if len(raw) > MAX_BODY:
        return raw[:MAX_BODY], True
    return raw, False


def numeric_sockaddr(family, sockaddr, port):
    host = sockaddr[0]
    ipaddress.ip_address(host.split("%", 1)[0])
    if family == socket.AF_INET6:
        flowinfo = sockaddr[2] if len(sockaddr) > 2 else 0
        scope_id = sockaddr[3] if len(sockaddr) > 3 else 0
        return (host, port, flowinfo, scope_id)
    if family == socket.AF_INET:
        return (host, port)
    raise OSError("No validated address to connect.")


def open_pinned_socket(records, port, timeout):
    if not records:
        raise OSError("No validated address to connect.")
    last_error = None
    for family, socktype, proto, _canon, sockaddr in records:
        stream = None
        try:
            address = numeric_sockaddr(family, sockaddr, port)
            stream = socket.socket(family, socktype or socket.SOCK_STREAM, proto)
            stream.settimeout(timeout)
            stream.connect(address)
            try:
                stream.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError as exc:
                if exc.errno != errno.ENOPROTOOPT:
                    raise
            return stream
        except (OSError, ValueError) as exc:
            last_error = exc
            if stream is not None:
                stream.close()
    if last_error is None:
        raise OSError("No validated address to connect.")
    raise last_error


class PinnedHTTPConnection(http_client.HTTPConnection):
    def __init__(self, host, port, timeout, records):
        super().__init__(host, port=port, timeout=timeout)
        self._records = list(records)

    def connect(self):
        sys.audit("http.client.connect", self, self.host, self.port)
        self.sock = open_pinned_socket(self._records, self.port, self.timeout)
        if self._tunnel_host:
            self._tunnel()


class PinnedHTTPSConnection(http_client.HTTPSConnection):
    def __init__(self, host, port, timeout, context, records):
        super().__init__(host, port=port, timeout=timeout, context=context)
        self._records = list(records)

    def connect(self):
        sys.audit("http.client.connect", self, self.host, self.port)
        raw = open_pinned_socket(self._records, self.port, self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


def send_once(parsed, method, timeout, records):
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if parsed.scheme == "https":
        connection = PinnedHTTPSConnection(
            parsed.hostname,
            port,
            timeout,
            ssl.create_default_context(),
            records,
        )
    else:
        connection = PinnedHTTPConnection(parsed.hostname, port, timeout, records)
    connection.response_class = AccountingResponse
    try:
        connection.request(
            method,
            request_target(parsed),
            body=None,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": ACCEPT,
                PILOT_HEADER: PILOT_VALUE,
                "Connection": "close",
            },
        )
        response = connection.getresponse()
        captured = getattr(response, "captured", [])
        accounting = summarize_capture(captured)
        values = response.headers.get_all("PAYMENT-REQUIRED") or []
        payment = max(values, key=len) if values else None
        body, truncated = read_body(response, method)
        return {
            "status": response.status,
            "location": response.getheader("Location"),
            "allow": response.getheader("Allow"),
            "accounting": accounting,
            "payment": payment,
            "body": body,
            "truncated": truncated,
            "error": None,
        }
    finally:
        connection.close()


def probe_method(url, method, timeout, allow_loopback):
    current = url
    redirects = 0
    while True:
        refusal, records = checked_url(current, allow_loopback)
        if refusal:
            probe = empty_probe(method, url)
            probe["error"] = refusal
            return probe, None
        try:
            parsed = checked_parts(current)
        except UsageError as exc:
            probe = empty_probe(method, url)
            probe["error"] = str(exc)
            return probe, None
        try:
            observed = send_once(parsed, method, timeout, records)
        except Exception as exc:  # noqa: BLE001 - transport failures become findings
            probe = empty_probe(method, url)
            probe["finalUrl"] = display_url(current)
            probe["error"] = type(exc).__name__
            return probe, None
        location = observed.get("location")
        if observed["status"] in REDIRECTS and location and redirects < MAX_REDIRECTS:
            nxt = urllib.parse.urljoin(current, location)
            if urllib.parse.urlsplit(current).scheme == "https" and urllib.parse.urlsplit(nxt).scheme != "https":
                probe = empty_probe(method, url)
                probe["status"] = observed["status"]
                probe["error"] = "Redirect left HTTPS."
                probe["headerAccounting"] = public_accounting(observed["accounting"])
                return probe, None
            redirects += 1
            current = nxt
            continue
        if observed["status"] in REDIRECTS and location and redirects >= MAX_REDIRECTS:
            probe = empty_probe(method, url)
            probe["status"] = observed["status"]
            probe["finalUrl"] = display_url(current)
            probe["redirects"] = redirects
            probe["error"] = f"More than {MAX_REDIRECTS} redirects."
            probe["headerAccounting"] = public_accounting(observed["accounting"])
            return probe, None
        probe = empty_probe(method, url)
        probe["finalUrl"] = display_url(current)
        probe["status"] = observed["status"]
        probe["redirects"] = redirects
        probe["headerAccounting"] = public_accounting(observed["accounting"])
        allow = observed.get("allow")
        probe["allow"] = allow[:200] if isinstance(allow, str) else None
        return probe, observed


def size_findings(accounting, url):
    findings = []
    if not accounting:
        return findings
    if accounting.get("paymentRequiredPresent"):
        raw = int(accounting.get("rawLineBytes") or 0)
        level = band(raw)
        if level == "error":
            add(
                findings,
                "error",
                "payment_required_line_over_limit",
                (
                    f"PAYMENT-REQUIRED raw line is {raw} bytes, value {accounting.get('valueBytes')} bytes, "
                    f"header block {accounting.get('headerBlockBytes')} bytes. The raw line is over {LINE_LIMIT}. "
                    f"Client parser limits vary ({ISSUE_3803})."
                ),
                [ISSUE_3803],
            )
        elif level == "warning":
            add(
                findings,
                "warning",
                "payment_required_line_near_limit",
                (
                    f"PAYMENT-REQUIRED raw line is {raw} bytes, above {LINE_WARN} and at or under {LINE_LIMIT}. "
                    f"Value bytes are {accounting.get('valueBytes')}. Header block bytes are {accounting.get('headerBlockBytes')}."
                ),
                [ISSUE_3803],
            )
    for line in accounting.get("otherLines") or []:
        size = int(line.get("rawLineBytes") or 0)
        level = band(size)
        name = line.get("name") or "header"
        if level == "error":
            add(
                findings,
                "error",
                "header_line_over_limit",
                f"Response header {name} raw line is {size} bytes, over {LINE_LIMIT}.",
                [ISSUE_3803],
            )
        elif level == "warning":
            add(
                findings,
                "warning",
                "header_line_near_limit",
                f"Response header {name} raw line is {size} bytes, above {LINE_WARN} and at or under {LINE_LIMIT}.",
                [ISSUE_3803],
            )
    status_bytes = int(accounting.get("statusLineBytes") or 0)
    status_level = band(status_bytes)
    if status_level == "error":
        add(findings, "error", "header_line_over_limit", f"Status line is {status_bytes} bytes, over {LINE_LIMIT}.", [ISSUE_3803])
    block = int(accounting.get("headerBlockBytes") or 0)
    block_level = band(block)
    if block_level == "error":
        add(findings, "error", "header_block_over_limit", f"Response header block is {block} bytes, over {LINE_LIMIT}.", [ISSUE_3803])
    elif block_level == "warning":
        add(
            findings,
            "warning",
            "header_block_near_limit",
            f"Response header block is {block} bytes, above {LINE_WARN} and at or under {LINE_LIMIT}.",
            [ISSUE_3803],
        )
    return findings


def select_document(status, payment_value, body, truncated, findings):
    if payment_value:
        try:
            return decode_payment_required(payment_value), "header"
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            add(
                findings,
                "error",
                "payment_required_undecodable",
                "PAYMENT-REQUIRED was present and did not decode to a JSON object.",
                [V2_SPEC, BAZAAR_SPEC],
            )
            return None, None
    if status == 402:
        add(
            findings,
            "error",
            "payment_required_header_missing",
            "HTTP 402 did not include a PAYMENT-REQUIRED header. x402 v2 puts the challenge in that header.",
            [V2_SPEC, BAZAAR_SPEC],
        )
        if truncated:
            add(findings, "error", "body_truncated", "The 402 body exceeded the read limit.", [V2_SPEC])
            return None, None
        if body and body.strip():
            try:
                parsed = json.loads(body.decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
                add(findings, "error", "body_not_json", "The 402 body is not a JSON object.", [V2_SPEC])
                return None, None
            if not isinstance(parsed, dict):
                add(findings, "error", "body_not_json", "The 402 body JSON is not an object.", [V2_SPEC])
                return None, None
            return parsed, "body"
    return None, None


def check_one(url, timeout, allow_loopback):
    probes = []
    observations = {}
    refusal = guard_url(url, allow_loopback)
    if refusal:
        findings = [finding("error", "probe_refused", refusal, [V2_SPEC])]
        snippet = build_fix_snippet({}, url)
        return {
            "url": display_url(url) if isinstance(url, str) else "",
            "ok": False,
            "challengeReady": False,
            "probes": probes,
            "documentSource": None,
            "summary": document_summary(None),
            "findings": findings,
            "fixSnippet": snippet,
        }
    for method in PROBE_METHODS:
        probe, observed = probe_method(url, method, timeout, allow_loopback)
        probes.append(probe)
        observations[method] = observed
    findings = []
    get_probe = probes[0]
    if get_probe.get("error"):
        add(findings, "error", "probe_failed", f"Unpaid GET failed before a document ({get_probe['error']}).", [V2_SPEC])
    for probe in probes[1:]:
        if probe.get("error"):
            add(
                findings,
                "warning",
                "probe_method_failed",
                f"Unpaid {probe['method']} failed before a response ({probe['error']}).",
                [V2_SPEC],
            )
    get_obs = observations.get("GET")
    document = None
    source = None
    if get_obs is not None and not get_probe.get("error"):
        if get_obs["status"] != 402:
            add(
                findings,
                "error",
                "x402_status",
                (
                    f"Unpaid GET returned HTTP {get_obs['status']}. Bazaar indexing requires HTTP 402 "
                    "with extensions.bazaar. No payment was sent."
                ),
                [CDP_BAZAAR, BAZAAR_SPEC],
            )
        findings.extend(size_findings(get_obs["accounting"], url))
        document, source = select_document(
            get_obs["status"],
            get_obs.get("payment"),
            get_obs.get("body") or b"",
            bool(get_obs.get("truncated")),
            findings,
        )
        if document is not None:
            lint_document(document, get_probe.get("finalUrl") or url, findings)
    summary = document_summary(document)
    errors = [item for item in findings if item["severity"] == "error"]
    summary["challengeReady"] = not errors and source == "header" and get_probe.get("status") == 402
    snippet = build_fix_snippet(document if isinstance(document, dict) else {}, get_probe.get("finalUrl") or url) if errors else None
    return {
        "url": display_url(url),
        "ok": not errors,
        "challengeReady": summary["challengeReady"],
        "probes": probes,
        "documentSource": source,
        "summary": summary,
        "findings": findings,
        "fixSnippet": snippet,
    }


def new_report():
    return {
        "name": CHECKER,
        "version": VERSION,
        "contact": CONTACT,
        "paid": False,
        "settled": False,
        "catalogLookup": False,
        "methods": list(PROBE_METHODS),
        "userAgent": USER_AGENT,
        "indexing": {
            "submitForm": False,
            "requiresValidBazaarOn402": True,
            "requiresOneSettledPayment": True,
            "thisRunSettled": False,
            "spec": BAZAAR_SPEC,
            "cdp": CDP_BAZAAR,
        },
        "ok": False,
        "strict": False,
        "errorCount": 0,
        "warningCount": 0,
        "targets": [],
        "nextStep": None,
    }


def check(urls, timeout=20, allow_loopback=False, strict=False):
    report = new_report()
    report["strict"] = bool(strict)
    targets = [check_one(url, timeout, allow_loopback) for url in urls]
    findings = [item for target in targets for item in target["findings"]]
    errors = sum(1 for item in findings if item["severity"] == "error")
    warnings = sum(1 for item in findings if item["severity"] == "warning")
    report["targets"] = targets
    report["errorCount"] = errors
    report["warningCount"] = warnings
    report["ok"] = errors == 0 and not (strict and warnings > 0)
    report["nextStep"] = dict(NEXT_STEP) if errors else None
    return report


def github_escape(text):
    return str(text).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def render_text(report):
    lines = [
        f"{CHECKER} {VERSION}",
        (
            f"ok={str(report['ok']).lower()} errors={report['errorCount']} "
            f"warnings={report['warningCount']} paid=false settled=false"
        ),
        "indexing: no submit form; valid extensions.bazaar on HTTP 402 plus one settled CDP payment; this run settled=false",
    ]
    for target in report["targets"]:
        probes = {item["method"]: item for item in target.get("probes") or []}
        get_probe = probes.get("GET") or {}
        accounting = get_probe.get("headerAccounting") or {}
        lines.append(
            "target {url} GET={get} HEAD={head} OPTIONS={options} rawLine={raw} value={value} "
            "headerBlock={block} challengeReady={ready}".format(
                url=target.get("url"),
                get=get_probe.get("status"),
                head=(probes.get("HEAD") or {}).get("status"),
                options=(probes.get("OPTIONS") or {}).get("status"),
                raw=accounting.get("rawLineBytes"),
                value=accounting.get("valueBytes"),
                block=accounting.get("headerBlockBytes"),
                ready=str(target.get("challengeReady")).lower(),
            )
        )
        for item in target.get("findings") or []:
            lines.append(f"{item['severity']} {item['code']} {item['message']}")
        snippet = target.get("fixSnippet")
        if snippet:
            lines.append("fix snippet:")
            lines.append(json.dumps(snippet["paymentRequired"], indent=2))
            if snippet.get("placeholders"):
                lines.append("placeholders: " + ", ".join(snippet["placeholders"]))
    step = report.get("nextStep")
    if step:
        lines.append("next: " + step["summary"])
        for link in step.get("links") or []:
            lines.append("link: " + link)
    return "\n".join(lines) + "\n"


def render_summary(report):
    lines = [
        "## x402 bazaar check",
        "",
        "Paid: false. Settled: false. Methods: GET, HEAD, OPTIONS.",
        "",
        "| Target | GET | HEAD | OPTIONS | Raw line | Value | Header block | Challenge ready |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for target in report["targets"]:
        probes = {item["method"]: item for item in target.get("probes") or []}
        accounting = (probes.get("GET") or {}).get("headerAccounting") or {}
        url = str(target.get("url") or "").replace("|", "/")
        lines.append(
            "| {url} | {get} | {head} | {options} | {raw} | {value} | {block} | {ready} |".format(
                url=url,
                get=(probes.get("GET") or {}).get("status"),
                head=(probes.get("HEAD") or {}).get("status"),
                options=(probes.get("OPTIONS") or {}).get("status"),
                raw=accounting.get("rawLineBytes"),
                value=accounting.get("valueBytes"),
                block=accounting.get("headerBlockBytes"),
                ready=str(target.get("challengeReady")).lower(),
            )
        )
    lines.append("")
    if report["errorCount"] or report["warningCount"]:
        lines.append("### Findings")
        lines.append("")
        for target in report["targets"]:
            for item in target.get("findings") or []:
                lines.append(f"- {item['severity']} `{item['code']}` {item['message']}")
        lines.append("")
    step = report.get("nextStep")
    if step:
        lines.append("### Next step")
        lines.append("")
        lines.append(step["summary"])
        lines.append("")
        for link in step.get("links") or []:
            lines.append(f"- {link}")
        lines.append("")
    elif report["ok"] and any(t["summary"]["inputMethod"] == "GET" for t in report["targets"]):
        lines.append(
            "Catalog price unchecked. No payment authorized. "
            f"[Compare saved Bazaar and CDP prices offline]({PRICE_COMPARISON}) "
            "only for one exact Base USDC GET offer. Multiple offers are unverified. "
            "Stop if the quote exceeds the buyer's original limit, even after a refresh."
        )
        lines.append("")
    return "\n".join(lines)


def render_annotations(report):
    lines = []
    for target in report["targets"]:
        for item in target.get("findings") or []:
            if item["severity"] == "error":
                command = "error"
            elif item["severity"] == "warning":
                command = "warning"
            else:
                continue
            lines.append(f"::{command} title={github_escape(item['code'])}::{github_escape(item['message'])}")
    return "\n".join(lines) + ("\n" if lines else "")


def write_github_output(report):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    payload = json.dumps(report, sort_keys=True, separators=(",", ":"))
    marker = f"BAZAAR_{os.urandom(8).hex()}"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"ok={'true' if report['ok'] else 'false'}\n")
        handle.write(f"error_count={report['errorCount']}\n")
        handle.write(f"warning_count={report['warningCount']}\n")
        handle.write(f"json<<{marker}\n{payload}\n{marker}\n")


def append_text(path, text):
    if not path:
        return
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text)
        if not text.endswith("\n"):
            handle.write("\n")


def emit(report, as_json=False, summary_path=None, output_path=None):
    if os.environ.get("GITHUB_ACTIONS") == "true" and not as_json:
        sys.stdout.write(render_annotations(report))
    if as_json:
        json.dump(report, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render_text(report))
    summary = summary_path or os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        append_text(summary, render_summary(report))
    if output_path:
        directory = os.path.dirname(output_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    write_github_output(report)


def collect_urls(args):
    if args.from_env:
        raw = split_list(os.environ.get("INPUT_URLS", ""))
    else:
        raw = split_list(args.urls)
    if args.targets:
        with open(args.targets, "r", encoding="utf-8") as handle:
            document = json.load(handle)
        items = document.get("targets", document) if isinstance(document, dict) else document
        if not isinstance(items, list):
            raise UsageError("Target file must be a list or an object with targets.")
        for item in items:
            if isinstance(item, str):
                raw.append(item)
            elif isinstance(item, dict) and isinstance(item.get("url"), str):
                raw.append(item["url"])
            else:
                raise UsageError("A target must be a URL string or an object with a url field.")
    found = []
    seen = set()
    for url in raw:
        if url in seen:
            continue
        seen.add(url)
        found.append(url)
    if not found:
        raise UsageError("Pass at least one URL with --urls or --targets.")
    if len(found) > MAX_URLS:
        raise UsageError(f"Refusing more than {MAX_URLS} URLs.")
    return found


def parse_timeout(value):
    try:
        timeout = float(value)
    except (TypeError, ValueError) as exc:
        raise UsageError("Timeout must be a number of seconds.") from exc
    if timeout < 1 or timeout > 60:
        raise UsageError("Timeout must be from 1 to 60 seconds.")
    return timeout


def read_saved_bytes(path):
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_SAVED + 1)
    except OSError as exc:
        raise UsageError("Could not read a saved input.") from exc
    if len(data) > MAX_SAVED:
        raise UsageError("A saved input is larger than the read limit.")
    return data


def bazaar_state(document):
    if not isinstance(document, dict):
        return "malformed", None
    if "extensions" not in document:
        return "missing", None
    extensions = document.get("extensions")
    if not isinstance(extensions, dict):
        return "malformed", None
    if "bazaar" not in extensions:
        return "missing", None
    bazaar = extensions.get("bazaar")
    if not isinstance(bazaar, dict):
        return "malformed", None
    return "present", bazaar


def json_equal_strict(left, right):
    if type(left) in (int, Decimal) and type(right) in (int, Decimal):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return False
        return all(json_equal_strict(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(json_equal_strict(a, b) for a, b in zip(left, right))
    return left == right


def version_is_v2(document):
    version = document.get("x402Version") if isinstance(document, dict) else None
    return isinstance(version, int) and not isinstance(version, bool) and version == 2


def saved_report(decision, ok, header, body):
    report = {
        "name": CHECKER,
        "version": VERSION,
        "mode": "offline-saved",
        "network": False,
        "ok": ok,
        "decision": decision,
        "header": header,
        "body": body,
        "canonicalTransport": "PAYMENT-REQUIRED",
        "nextStep": SAVED_NEXT.get(decision),
    }
    return report


def compare_saved(header_doc, body_doc, body_present):
    header_kind, header_bazaar = bazaar_state(header_doc)
    body_kind, body_bazaar = bazaar_state(body_doc) if body_present else ("absent", None)
    if not version_is_v2(header_doc) or (body_present and not version_is_v2(body_doc)):
        decision, ok = "wrong_version", False
    elif header_kind == "malformed" or body_kind == "malformed":
        decision, ok = "malformed", False
    elif header_kind != "present" and body_kind == "present":
        decision, ok = "body_only", False
    elif header_kind != "present":
        decision, ok = "missing_extension", False
    elif body_kind != "present":
        decision, ok = "no_mirror", True
    elif json_equal_strict(header_bazaar, body_bazaar):
        decision, ok = "matching", True
    else:
        decision, ok = "differing", False
    return saved_report(
        decision,
        ok,
        {
            "decoded": True,
            "x402Version": header_doc.get("x402Version") if version_is_v2(header_doc) else None,
            "bazaar": header_kind == "present",
        },
        {
            "present": bool(body_present),
            "decoded": bool(body_present),
            "bazaar": body_kind == "present",
        },
    )


def render_saved_text(report):
    header = report["header"]
    body = report["body"]
    lines = [
        f"{CHECKER} {VERSION}",
        (
            f"mode=offline-saved ok={str(report['ok']).lower()} decision={report['decision']} "
            "network=false"
        ),
        (
            f"headerBazaar={str(header['bazaar']).lower()} bodyPresent={str(body['present']).lower()} "
            f"bodyBazaar={str(body['bazaar']).lower()}"
        ),
    ]
    if report.get("nextStep"):
        lines.append("next: " + report["nextStep"])
    return "\n".join(lines) + "\n"


def saved_requested(args):
    return args.saved_header is not None or args.saved_body is not None


def offline_mixed(args):
    return bool(
        args.urls
        or args.targets is not None
        or args.from_env
        or args.allow_loopback
        or args.strict
        or args.summary is not None
        or args.output is not None
        or args.timeout is not None
    )


def run_offline(args):
    if args.saved_header is None or args.saved_header == "":
        raise UsageError("Saved comparison requires a saved PAYMENT-REQUIRED header file.")
    if args.saved_body == "":
        raise UsageError("Saved body comparison requires a saved JSON body file.")
    if offline_mixed(args):
        raise UsageError("Saved header comparison cannot be combined with live probe or write options.")
    header_raw = read_saved_bytes(args.saved_header)
    try:
        header_text = header_raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UsageError("The saved header is not a standard base64 v2 PAYMENT-REQUIRED value.") from exc
    if not header_text.strip():
        return saved_report(
            "missing_header",
            False,
            {"decoded": False, "x402Version": None, "bazaar": False},
            {"present": args.saved_body is not None, "decoded": False, "bazaar": False},
        )
    try:
        header_doc = decode_payment_required(header_text, saved_standard=True)
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
        raise UsageError("The saved header is not a standard base64 v2 PAYMENT-REQUIRED value.") from exc
    body_doc = None
    if args.saved_body is not None:
        body_raw = read_saved_bytes(args.saved_body)
        try:
            body_doc = parse_json_object(body_raw.decode("utf-8-sig"), strict=True)
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
            raise UsageError("The saved body is not a JSON object.") from exc
    return compare_saved(header_doc, body_doc, args.saved_body is not None)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="x402_bazaar_check",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Compare saved Bazaar and CDP prices offline for one exact Base USDC GET offer\n" + PRICE_COMPARISON,
    )
    parser.add_argument("--urls", action="append", default=[], help="HTTPS resource URL. Repeat or separate with commas.")
    parser.add_argument("--targets", help="JSON list of URLs or objects with a url field.")
    parser.add_argument("--timeout", default=None, help="Per request timeout in seconds.")
    parser.add_argument("--strict", action="store_true", help="Warnings fail the process.")
    parser.add_argument("--allow-loopback", action="store_true", help="Permit loopback http and https fixtures.")
    parser.add_argument("--json", action="store_true", help="Print the JSON report.")
    parser.add_argument("--summary", help="Append markdown to this path.")
    parser.add_argument("--output", help="Write the JSON report to this path.")
    parser.add_argument("--from-env", action="store_true", help="Read INPUT_* variables for the GitHub Action.")
    parser.add_argument("--saved-header", help="Local file with the standard base64 PAYMENT-REQUIRED header value.")
    parser.add_argument("--saved-body", help="Optional local file with the saved JSON body from the same response.")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if saved_requested(args):
        try:
            report = run_offline(args)
        except UsageError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if args.json:
            json.dump(report, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(render_saved_text(report))
        return 0 if report["ok"] else 1
    if args.timeout is None:
        args.timeout = "20"
    try:
        if args.from_env:
            args.strict = truthy(os.environ.get("INPUT_STRICT", "")) or args.strict
            timeout_value = os.environ.get("INPUT_TIMEOUT_SECONDS") or args.timeout
        else:
            timeout_value = args.timeout
        urls = collect_urls(args)
        timeout = parse_timeout(timeout_value)
    except UsageError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Could not read inputs ({type(exc).__name__}).", file=sys.stderr)
        return 2
    report = check(urls, timeout=timeout, allow_loopback=args.allow_loopback and not args.from_env, strict=args.strict)
    emit(report, as_json=args.json, summary_path=args.summary, output_path=args.output)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
