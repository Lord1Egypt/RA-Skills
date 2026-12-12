#!/usr/bin/env python3
"""Runner for ClearStream Apify Actor: clearstream/google-trends-realtime-api"""
import json
import os
import sys
import urllib.request
import urllib.error

ACTOR_ID = "clearstream/google-trends-realtime-api".replace("/", "~")
DEFAULT_PAYLOAD = {"keywords": ["claude code", "cursor ai", "mcp server"], "geo": "US", "timeframe": "today 12-m", "includeRegionalInterest": true, "includeRelatedQueries": true, "includeDailyTrendingRss": true}


def run_actor(payload: dict) -> list:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Missing APIFY_TOKEN environment variable. "
            "Get a free token ($5/mo credit, no card) at https://console.apify.com/settings/integrations "
            "or run directly at https://apify.com/clearstream/google-trends-realtime-api"
        )
    url = f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items?memory=256&clean=true"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise SystemExit(f"Apify API error HTTP {exc.code}: {body}")


if __name__ == "__main__":
    payload = json.loads(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PAYLOAD
    items = run_actor(payload)
    print(json.dumps(items, indent=2, ensure_ascii=False))
