#!/usr/bin/env python3
"""Optional, consent-gated client for Miaob's public Chinese rule check."""

import argparse
import json
import sys
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


ENDPOINT = "https://miaob.net/api/check"
MAX_UNITS = 20_000
MODES = {
    "check": ["errors"],
    "idioms": ["idioms"],
    "phrases": ["phrases"],
    "all": ["errors", "idioms", "phrases"],
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_text(stream):
    # One UTF-16 unit needs at most three UTF-8 bytes. Reject, never truncate.
    raw = stream.read(3 * MAX_UNITS + 1)
    too_long = "input exceeds 20,000 UTF-16 code units; select a shorter passage"
    if len(raw) > 3 * MAX_UNITS:
        raise ValueError(too_long)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("input must be valid UTF-8") from None
    if not text or text.isspace():
        raise ValueError("input is empty or whitespace-only")
    units = len(text.encode("utf-16-le")) // 2
    if units > MAX_UNITS:
        raise ValueError(too_long)
    return text, units


def check(text, mode, strictness):
    body = {"text": text, "lang": "zh", "strictness": strictness, "only": MODES[mode]}
    request = Request(ENDPOINT, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json", "Accept": "application/json"})
    # No proxy credentials, cookie store, authentication handlers or redirects.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=20) as response:
        if response.status != 200:
            raise ValueError("unexpected HTTP status: %d" % response.status)
        return response.read()


def invalid_constant(value):
    raise ValueError("invalid JSON number")


def validate(raw, units):
    try:
        result = json.loads(raw.decode("utf-8"), parse_constant=invalid_constant)
    except (ValueError, RecursionError):
        raise ValueError("miaob.net returned invalid JSON") from None
    if not isinstance(result, dict) or not isinstance(result.get("processedAt"), str) \
            or result.get("quota", False) is not None:
        raise ValueError("invalid response schema: expected a timestamp and null quota")
    stats = result.get("stats")
    for key in ("total", "typo", "grammar", "punctuation", "sensitive", "idioms", "phrases"):
        if not isinstance(stats, dict) or type(stats.get(key)) is not int or stats[key] < 0:
            raise ValueError("invalid response schema: stats." + key)
    if result.get("expressions") != []:
        raise ValueError("invalid response schema: expected empty expressions")
    for key, fields in (("errors", ("type", "original", "message")),
                        ("idioms", ("idiom",)), ("phrases", ("text", "type"))):
        items = result.get(key)
        if not isinstance(items, list):
            raise ValueError("invalid response schema: expected array " + key)
        for item in items:
            if not isinstance(item, dict) or any(not isinstance(item.get(f), str) for f in fields):
                raise ValueError("invalid response schema: malformed item in " + key)
            start, end = item.get("start"), item.get("end")
            if type(start) is not int or type(end) is not int or not 0 <= start <= end <= units:
                raise ValueError("invalid response schema: invalid offsets in " + key)


def main():
    parser = argparse.ArgumentParser(
        description="Send one authorized Chinese passage to https://miaob.net/api/check. "
                    "Returns raw JSON; rule findings are candidates, not verified errors.",
        allow_abbrev=False,
    )
    parser.add_argument("--file", metavar="PATH", help="UTF-8 input file (default: UTF-8 stdin)")
    parser.add_argument("--mode", choices=MODES, default="check",
                        help="check: rule candidates (default); idioms: 成语; "
                             "phrases: 名句/歇后语; all: all three")
    parser.add_argument("--strictness", choices=("basic", "standard", "strict"),
                        default="standard", help="rule strictness (default: standard)")
    parser.add_argument("--allow-network", action="store_true",
                        help="required: explicitly authorize sending this exact input to miaob.net")
    args = parser.parse_args()
    if not args.allow_network:
        parser.error("network disabled; use --allow-network only with explicit user consent")
    try:
        if args.file is None:
            text, units = read_text(sys.stdin.buffer)
        else:
            with open(args.file, "rb") as stream:
                text, units = read_text(stream)
    except OSError as exc:
        parser.error("cannot read input: " + str(exc))
    except ValueError as exc:
        parser.error(str(exc))

    try:
        raw = check(text, args.mode, args.strictness)
        validate(raw, units)
    except HTTPError as exc:
        sys.exit("miaob.net: HTTP %d (redirects are not followed)" % exc.code)
    except (OSError, HTTPException) as exc:
        sys.exit("miaob.net: network request failed (%s)" % type(exc).__name__)
    except ValueError as exc:
        sys.exit(str(exc))
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
