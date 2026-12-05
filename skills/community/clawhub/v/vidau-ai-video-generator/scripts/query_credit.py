#!/usr/bin/env python3
"""
Query Vidau account credit balance via GET /v1/credits/balance.
Prints JSON with decimal-string fields general_available, restricted_available, and total_available.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
from urllib.error import URLError


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query Vidau credit balance. Reads VIDAU_API_KEY from the environment. If unset, also reads ~/.openclaw/openclaw.json."
    )
    parser.parse_args()

    api_key = api_client.get_api_key()
    if not api_key:
        print(api_client.missing_key_message(), file=sys.stderr)
        sys.exit(1)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    url = f"{api_client.get_api_base()}/v1/credits/balance"
    try:
        raw, _status = api_client.read_request("GET", url, headers=headers, timeout=30)
        raw_str = raw.decode("utf-8")
        out = json.loads(raw_str)
        if not isinstance(out, dict) or "total_available" not in out:
            print(
                f"API returned no credit balance: {api_client.error_text(raw_str)}",
                file=sys.stderr,
            )
            sys.exit(1)
        print(raw_str)
    except api_client.APIError as e:
        print(f"HTTP {e.code}: {api_client.error_text(e.body) or e}", file=sys.stderr)
        sys.exit(1)
    except URLError as e:
        print(f"Request failed: {e.reason}", file=sys.stderr)
        sys.exit(1)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        print(f"Response is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
