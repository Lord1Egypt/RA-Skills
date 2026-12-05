#!/usr/bin/env python3
"""Smartlead connector, read only.

Endpoints:
  GET https://server.smartlead.ai/api/v1/email-accounts/?api_key=KEY&offset=N&limit=100
      Doc: https://api.smartlead.ai/api-reference/email-accounts/get-all
  GET https://server.smartlead.ai/api/v1/email-accounts/{id}/warmup-stats?api_key=KEY
      Doc: https://api.smartlead.ai/api-reference/email-accounts/warmup-stats (last 7 days)
Fields used: from_email, warmup_details.warmup_reputation, warmup stats sent_count and
spam_count. Env: SMARTLEAD_API_KEY. The key travels as a query parameter, so never log URLs.
"""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import http_get, require_env, empty_row, domain_of, mean, utc_now, cli

BASE = "https://server.smartlead.ai/api/v1/email-accounts/"


def fetch(env):
    key = require_env(env, "SMARTLEAD_API_KEY")
    accounts, offset = [], 0
    while True:
        page = http_get(BASE + "?" + urllib.parse.urlencode({"api_key": key, "offset": offset, "limit": 100}))
        if not page:
            break
        accounts += page
        offset += len(page)
        if len(page) < 100:
            break
    for acc in accounts:
        try:
            acc["_warmup_stats"] = http_get("%s%s/warmup-stats?%s" % (
                BASE, acc["id"], urllib.parse.urlencode({"api_key": key})))
        except RuntimeError as exc:
            acc["_warmup_stats_error"] = str(exc)
    return accounts


def _pct(value):
    if value is None:
        return None
    try:
        return float(str(value).rstrip("%"))
    except ValueError:
        return None


def to_rows(raw, now=None):
    now = now or utc_now()
    by_domain = {}
    for acc in raw:
        d = domain_of(acc.get("from_email"))
        if not d:
            continue
        row = by_domain.setdefault(d, dict(empty_row(d, "smartlead", now), _rep=[], _sent=0, _spam=0))
        row["inboxes"] += 1
        row["_rep"].append(_pct((acc.get("warmup_details") or {}).get("warmup_reputation")))
        stats = acc.get("_warmup_stats") or {}
        row["_sent"] += int(stats.get("sent_count") or 0)
        row["_spam"] += int(stats.get("spam_count") or 0)
        if acc.get("_warmup_stats_error"):
            row["errors"].append("%s: %s" % (acc.get("from_email"), acc["_warmup_stats_error"]))
    out = []
    for d in sorted(by_domain):
        row = by_domain[d]
        sent, spam = row.pop("_sent"), row.pop("_spam")
        row["warmup_score"] = mean(row.pop("_rep"))
        row["sent_7d"] = sent
        row["spam_rate_7d"] = round(spam / float(sent), 4) if sent else None
        out.append(row)
    return out


if __name__ == "__main__":
    sys.exit(cli("smartlead", fetch, to_rows))
