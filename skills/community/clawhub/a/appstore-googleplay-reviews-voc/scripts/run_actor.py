#!/usr/bin/env python3
"""Runner for ClearStream Apify Actor: clearstream/appstore-googleplay-reviews-api"""
import json
import os
import sys
import urllib.error
import urllib.request

ACTOR_ID = "clearstream/appstore-googleplay-reviews-api".replace("/", "~")
DEFAULT_PAYLOAD = {'appleAppIds': ['324684580'], 'googlePlayIds': ['com.spotify.music'], 'country': 'US', 'language': 'en', 'sortBy': 'newest', 'maxReviewsPerApp': 20, 'includeAppMetadata': True}


def run_actor(payload: dict) -> list:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print(
            "Error: APIFY_TOKEN environment variable is required. "
            "Get a free token ($5/mo credit, no card) at https://console.apify.com/settings/integrations",
            file=sys.stderr,
        )
        sys.exit(1)

    url = (
        f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items"
        f"?token={token}&clean=true"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "clearstream-agent-skills/1.2.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        print(f"Apify HTTP {exc.code}: {body}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    payload = dict(DEFAULT_PAYLOAD)
    if len(sys.argv) > 1 and sys.argv[1].strip():
        payload.update(json.loads(sys.argv[1]))
    items = run_actor(payload)
    print(json.dumps(items, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
