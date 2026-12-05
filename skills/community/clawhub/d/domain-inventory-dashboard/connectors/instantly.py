#!/usr/bin/env python3
"""Instantly connector, read only.

Endpoint: GET https://api.instantly.ai/api/v2/accounts (Bearer key, paginated with
starting_after). Doc: https://developer.instantly.ai/api-reference/account/list-account
Fields used: email, stat_warmup_score. Env: INSTANTLY_API_KEY (API v2 key with read scope).
Instantly does not return a per domain spam rate on this endpoint, so spam_rate_7d stays
null here; use placement tests or the warmup analytics endpoint if you need it.
"""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import http_get, require_env, empty_row, domain_of, mean, utc_now, cli

BASE = "https://api.instantly.ai/api/v2/accounts"


def fetch(env):
    key = require_env(env, "INSTANTLY_API_KEY")
    items, cursor = [], None
    while True:
        q = {"limit": 100}
        if cursor:
            q["starting_after"] = cursor
        page = http_get(BASE + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + key})
        items += page.get("items", [])
        cursor = page.get("next_starting_after")
        if not cursor:
            return {"items": items}


def to_rows(raw, now=None):
    now = now or utc_now()
    by_domain = {}
    for acc in raw.get("items", []):
        d = domain_of(acc.get("email"))
        if not d:
            continue
        row = by_domain.setdefault(d, dict(empty_row(d, "instantly", now), _scores=[]))
        row["inboxes"] += 1
        row["_scores"].append(acc.get("stat_warmup_score"))
    out = []
    for d in sorted(by_domain):
        row = by_domain[d]
        row["warmup_score"] = mean(row.pop("_scores"))
        out.append(row)
    return out


if __name__ == "__main__":
    sys.exit(cli("instantly", fetch, to_rows))
