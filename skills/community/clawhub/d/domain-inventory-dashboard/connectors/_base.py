"""Shared helpers for sending tool connectors.

Every connector exposes two functions:
  fetch(env) -> list of raw records from the tool's API (read only GET calls)
  to_rows(raw, now=None) -> list of health rows in connectors/schema.json format
and a command line: python3 connectors/<tool>.py [--fixture] [--json]

Health rows never carry tag fields (brand, purpose, status, client). Tags are set by
people; a sync only writes health.
"""
import argparse
import base64
import datetime
import json
import os
import sys
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
TAG_FIELDS = ("brand", "purpose", "status", "client", "status_since", "next_action", "rest_until")


def utc_now():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def domain_of(email):
    return email.split("@", 1)[1].strip().lower() if email and "@" in email else None


def empty_row(domain, source, now):
    return {"domain": domain, "source": source, "checked_at": now, "inboxes": 0, "sent_7d": None,
            "bounce_rate_7d": None, "spam_rate_7d": None, "warmup_score": None,
            "blocklists": [], "dns": {}, "errors": []}


def mean(values):
    vals = [v for v in values if v is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def http_get(url, headers=None, basic=None, timeout=30):
    """Read only GET. Returns parsed JSON. Raises RuntimeError with the status on failure."""
    req = urllib.request.Request(url, method="GET")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    if basic is not None:
        req.add_header("Authorization", "Basic " + base64.b64encode(basic.encode()).decode())
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GET %s returned HTTP %s" % (url.split("?")[0], exc.code))


def require_env(env, name):
    val = env.get(name)
    if not val:
        raise SystemExit("%s is not set. Put the key in the server environment, never in page code." % name)
    return val


def load_fixture(tool):
    with open(os.path.join(HERE, "fixtures", tool + ".json")) as fh:
        return json.load(fh)


def check_no_tags(rows):
    for r in rows:
        bad = [k for k in TAG_FIELDS if k in r]
        if bad:
            raise ValueError("connector row carries tag fields %s" % bad)
    return rows


def cli(tool, fetch, to_rows):
    ap = argparse.ArgumentParser(description="%s health connector (read only)" % tool)
    ap.add_argument("--fixture", action="store_true", help="read connectors/fixtures/%s.json, no API call" % tool)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    raw = load_fixture(tool) if args.fixture else fetch(dict(os.environ))
    rows = check_no_tags(to_rows(raw))
    for r in rows:
        print(json.dumps(r) if args.json else "%-28s inboxes %-3s spam7d %-6s warmup %s" % (
            r["domain"], r["inboxes"], r["spam_rate_7d"], r["warmup_score"]))
    return 0
