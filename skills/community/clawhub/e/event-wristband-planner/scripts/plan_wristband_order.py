#!/usr/bin/env python3
"""Event Wristband Calculator: Works out an order of custom engraved NFC event wristbands from a guest count: the quantity to order, the price per band, the order total and the cost per guest, from WearableEvents' published price list.

Calls the WearableEvents tool `plan_wristband_order` on https://wearableevents.com/api/mcp (no key, no sign-in) and prints its answer with the link to finish the job on wearableevents.com. Standard library only.

    python scripts/plan_wristband_order.py --guests 120
    python scripts/plan_wristband_order.py --help
"""
import json as _json

ENDPOINT = 'https://wearableevents.com/api/mcp'
TOOL = 'plan_wristband_order'
SCHEMA = _json.loads('{"type": "object", "properties": {"guests": {"type": "integer", "minimum": 1, "maximum": 25000, "description": "Number of guests or attendees who each get a wristband, for example 120"}, "style": {"type": "string", "enum": ["beaded", "woven_cotton"], "default": "beaded", "x-enum-labels": {"beaded": "Beaded", "woven_cotton": "Woven cotton"}, "description": "Band style: beaded (wood, stone or crystal beads) or woven_cotton (a woven cotton band). Both carry the engraved wood tag. For example beaded"}, "bead_types": {"type": "integer", "minimum": 1, "maximum": 12, "default": 2, "description": "How many different bead materials the design uses, for example 2. Applies to beaded bands."}, "spares": {"type": "integer", "minimum": 0, "maximum": 500, "default": 0, "description": "Extra bands on top of the guest count, for example 5"}, "budget_usd": {"type": "number", "minimum": 1, "maximum": 10000000, "description": "Budget in US dollars, for example 1500. When given, the answer also says how many bands it buys."}}, "required": ["guests"], "additionalProperties": false}')

import argparse
import ipaddress
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

PROTOCOL = "2025-11-25"
TIMEOUT = 30


def _bool(v):
    if str(v).lower() in ("true", "yes", "1"):
        return True
    if str(v).lower() in ("false", "no", "0"):
        return False
    raise argparse.ArgumentTypeError("use true or false")


def _number(v):
    n = float(v)
    if n != n or n in (float("inf"), float("-inf")):
        raise argparse.ArgumentTypeError("use a finite number")
    return n


def _parser():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                epilog="Exit codes: 0 answer printed, 1 the tool answered with an error, 2 invalid "
                                       "arguments, 3 the server could not be reached.")
    props = SCHEMA.get("properties") or {}
    required = set(SCHEMA.get("required") or [])
    RESERVED = {"--help", "--dry-run"}
    taken = set()
    for name, spec in props.items():
        kind = spec.get("type")
        if isinstance(kind, list):
            kind = next((k for k in kind if k != "null"), "string")
        kw = {"dest": name, "required": name in required,
              "help": str(spec.get("description") or name).replace("%", "%%")}   # argparse formats help with %
        if kind == "integer":
            kw["type"] = int
        elif kind == "number":
            kw["type"] = _number
        elif kind == "boolean":
            kw["type"] = _bool
        elif kind in ("array", "object"):
            kw["type"] = json.loads
            kw["help"] += " (as JSON)"
        if spec.get("enum") and kind not in ("array", "object"):
            kw["choices"] = spec["enum"]
        flags = [f for f in ["--" + name] + (["--" + name.replace("_", "-")] if "_" in name else [])
                 if f not in RESERVED and f not in taken]
        if not flags:       # an input named like a control flag (help, dry-run) is reached as --arg-<name>
            flags = ["--arg-" + name]
        taken.update(flags)
        p.add_argument(*flags, **kw)
    p.add_argument("--dry-run", dest="__dry_run__", action="store_true",
                   help="print the request instead of sending it")
    return p


def _url_problem(args):
    """Addresses on this computer or a private network are refused for any URL argument."""
    for name, spec in (SCHEMA.get("properties") or {}).items():
        v = args.get(name)
        if spec.get("format") not in ("uri", "url") or not isinstance(v, str):
            continue
        u = urllib.parse.urlsplit(v)
        host = (u.hostname or "").lower()
        if u.scheme not in ("http", "https") or not host:
            return f"--{name} must be a full http(s) address"
        if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
            return f"--{name}: local addresses are refused"
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            continue
        if not ip.is_global:
            return f"--{name}: local and private addresses are refused"
    return None


def _range_problem(args):
    """The limits the tool declares for its inputs, checked before anything is sent."""
    for name, spec in (SCHEMA.get("properties") or {}).items():
        v = args.get(name)
        if isinstance(v, bool) or v is None:
            continue
        if isinstance(v, (int, float)):
            if "minimum" in spec and v < spec["minimum"]:
                return f"--{name} must be at least {spec['minimum']}"
            if "maximum" in spec and v > spec["maximum"]:
                return f"--{name} must be at most {spec['maximum']}"
        elif isinstance(v, str):
            if "minLength" in spec and len(v) < spec["minLength"]:
                return f"--{name} needs at least {spec['minLength']} characters"
            if "maxLength" in spec and len(v) > spec["maxLength"]:
                return f"--{name} takes at most {spec['maxLength']} characters"
    return None


def _is_answer(m):
    """The JSON-RPC answer to this script's one request (id 1); a parse error may carry a null id."""
    if not isinstance(m, dict) or m.get("jsonrpc") != "2.0":
        return False
    if isinstance(m.get("error"), dict):
        return m.get("id") in (1, None)
    return m.get("id") == 1 and isinstance(m.get("result"), dict)


def _message(raw):
    text = raw.decode("utf-8", "replace").strip()
    try:
        m = json.loads(text)
        return m if _is_answer(m) else None
    except ValueError:
        pass
    for line in text.splitlines():
        if line.startswith("data:"):
            try:
                m = json.loads(line[5:].strip())
            except ValueError:
                continue
            if _is_answer(m):
                return m
    return None


def main(argv=None):
    p = _parser()
    a = p.parse_args(argv)
    args = {k: v for k, v in vars(a).items() if k != "__dry_run__" and v is not None}
    problem = _url_problem(args) or _range_problem(args)
    if problem:
        p.error(problem)
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": TOOL, "arguments": args}}
    if getattr(a, "__dry_run__"):
        print(json.dumps({"url": ENDPOINT, "body": body}, indent=2, ensure_ascii=False))
        return 0
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body, allow_nan=False).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json, text/event-stream",
                                          "MCP-Protocol-Version": PROTOCOL, "User-Agent": "skill-script/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read(4000000)
    except urllib.error.HTTPError as e:
        raw = e.read(4000000) or b""
        if not raw:
            print(f"The server answered HTTP {e.code}.", file=sys.stderr)
            return 3
    except (urllib.error.URLError, OSError) as e:
        print(f"{ENDPOINT} could not be reached: {e}", file=sys.stderr)
        return 3
    msg = _message(raw)
    if not isinstance(msg, dict):
        print("The server's answer could not be read.", file=sys.stderr)
        return 3
    if msg.get("error"):
        print(msg["error"].get("message") or "The tool answered with an error.", file=sys.stderr)
        return 1
    res = msg["result"]
    content = res.get("content") if isinstance(res.get("content"), list) else []
    text = "\n".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
    if not text and res.get("structuredContent") is None:
        print("The server's answer could not be read.", file=sys.stderr)
        return 3
    print(text or json.dumps(res.get("structuredContent"), indent=2, ensure_ascii=False))
    return 1 if res.get("isError") else 0


if __name__ == "__main__":
    sys.exit(main())
