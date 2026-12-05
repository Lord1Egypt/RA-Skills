#!/usr/bin/env python3
"""lemlist connector, read only.

Endpoint: GET https://api.lemlist.com/api/team/senders (Basic auth, empty user name, API
key as password). Doc: https://developer.lemlist.com/api-reference/endpoints/team/get-team-senders
Mailbox shape per the user object: https://developer.lemlist.com/api-reference/objects-definitions/user
Fields used: mailboxes[].email (or email on the sender) and mailbox status (CONNECTED,
ERROR, DISCONNECTED). Env: LEMLIST_API_KEY.
Field mapping not confirmed against a live response; check one real response before you
rely on it and adjust _emails() if the shape differs.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import http_get, require_env, empty_row, domain_of, utc_now, cli

URL = "https://api.lemlist.com/api/team/senders"


def fetch(env):
    key = require_env(env, "LEMLIST_API_KEY")
    return http_get(URL, basic=":" + key)


def _emails(sender):
    boxes = sender.get("mailboxes") or []
    if boxes:
        return [(b.get("email"), b.get("status")) for b in boxes]
    return [(sender.get("email"), None)]


def to_rows(raw, now=None):
    now = now or utc_now()
    by_domain = {}
    for sender in raw:
        for email, status in _emails(sender):
            d = domain_of(email)
            if not d:
                continue
            row = by_domain.setdefault(d, empty_row(d, "lemlist", now))
            row["inboxes"] += 1
            if status and status != "CONNECTED":
                row["errors"].append("%s mailbox status %s" % (email, status))
    return [by_domain[d] for d in sorted(by_domain)]


if __name__ == "__main__":
    sys.exit(cli("lemlist", fetch, to_rows))
