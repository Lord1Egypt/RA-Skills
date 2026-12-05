#!/usr/bin/env python3
"""Apollo connector, read only.

Endpoint: GET https://api.apollo.io/api/v1/email_accounts (header X-Api-Key; needs a
master API key, otherwise Apollo returns 403; uses no credits).
Doc: https://docs.apollo.io/reference/get-a-list-of-email-accounts
Fields used: email_accounts[].email, active. Env: APOLLO_API_KEY.
This endpoint gives inbox counts only; Apollo reports deliverability per sequence, so the
other health fields stay null.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import http_get, require_env, empty_row, domain_of, utc_now, cli

URL = "https://api.apollo.io/api/v1/email_accounts"


def fetch(env):
    key = require_env(env, "APOLLO_API_KEY")
    return http_get(URL, headers={"X-Api-Key": key, "Cache-Control": "no-cache"})


def to_rows(raw, now=None):
    now = now or utc_now()
    by_domain = {}
    for acc in raw.get("email_accounts", []):
        d = domain_of(acc.get("email"))
        if not d:
            continue
        row = by_domain.setdefault(d, empty_row(d, "apollo", now))
        row["inboxes"] += 1
        if acc.get("active") is False:
            row["errors"].append("%s is inactive in Apollo" % acc.get("email"))
    return [by_domain[d] for d in sorted(by_domain)]


if __name__ == "__main__":
    sys.exit(cli("apollo", fetch, to_rows))
