#!/usr/bin/env python3
"""Zero-dependency helper for the RealRobotOwners review-only skill.

Supports:
  - lookup: resolve exact company/robot slugs and prefilled web review URL
  - check-due: local-only one-time check-in tracker (~/.rro_review_state.json)
  - submit: POST an owner-approved review to https://realrobotowners.com/api/reviews/submit
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_BASE = "https://realrobotowners.com"
STATE_PATH = Path.home() / ".rro_review_state.json"

OWNED_VALUES = [
    "Under 1 month",
    "1 to 3 months",
    "3 to 6 months",
    "6 to 12 months",
    "1 to 2 years",
    "Over 2 years",
]
STILL_VALUES = ["works", "problems", "stopped", "returned"]
AGAIN_VALUES = ["Yes", "Maybe", "No"]


def _request_json(method: str, url: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/json",
        "User-Agent": "robot-review-ask/1.0.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"ok": False, "error": raw or f"HTTP {err.code}"}
        return err.code, body


def cmd_lookup(args: argparse.Namespace) -> int:
    q = urllib.parse.urlencode({"q": args.query})
    status, data = _request_json("GET", f"{API_BASE}/api/robots?{q}")
    if status >= 400:
        print(json.dumps(data, indent=2))
        return 1
    # Return ONLY identifiers and the prefilled review URL (never review summaries or stats).
    matches = [
        {
            "company": r.get("company"),
            "robot": r.get("slug"),
            "name": r.get("name"),
            "category": r.get("category"),
            "review_url": r.get("review_url"),
        }
        for r in data.get("robots", [])
        if not r.get("coming_soon")
    ]
    print(json.dumps({"matches": matches}, indent=2))
    return 0


def cmd_check_due(args: argparse.Namespace) -> int:
    state: dict = {}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {}

    now = datetime.now(timezone.utc)
    entry = state.get(args.robot)
    if not entry:
        entry = {"first_seen": now.isoformat(), "prompted": False}
        state[args.robot] = entry

    if args.mark_prompted:
        entry["prompted"] = True
        entry["prompted_at"] = now.isoformat()

    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    first_seen = datetime.fromisoformat(entry["first_seen"])
    elapsed_days = (now - first_seen).days
    due = (not entry.get("prompted", False)) and elapsed_days >= args.days
    print(
        json.dumps(
            {
                "robot": args.robot,
                "first_seen": entry["first_seen"],
                "elapsed_days": elapsed_days,
                "threshold_days": args.days,
                "prompted": entry.get("prompted", False),
                "due": due,
            },
            indent=2,
        )
    )
    return 0


def cmd_submit(args: argparse.Namespace) -> int:
    payload: dict = {
        "company": args.company.strip().lower(),
        "robot": args.robot.strip().lower(),
        "rating": args.rating,
        "owned": args.owned,
        "would_buy_again": args.would_buy_again,
        "review": args.review.strip(),
        "email": args.email.strip(),
        "source_agent": args.source_agent.strip(),
    }
    if args.still_using:
        payload["still_using"] = args.still_using
    if args.title:
        payload["title"] = args.title.strip()

    status, data = _request_json("POST", f"{API_BASE}/api/reviews/submit", payload)
    print(json.dumps(data, indent=2))
    return 0 if status < 400 and data.get("ok") else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RealRobotOwners review-only helper (no review summaries)."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lookup = sub.add_parser("lookup", help="Find exact company/robot slugs")
    p_lookup.add_argument("query", help="Brand or model name (e.g. 'Roborock Qrevo')")
    p_lookup.set_defaults(func=cmd_lookup)

    p_due = sub.add_parser("check-due", help="Check local one-time review prompt timer")
    p_due.add_argument("--robot", required=True, help="Robot slug (e.g. qrevo-s)")
    p_due.add_argument("--days", type=int, default=60, help="Days before prompting (default: 60)")
    p_due.add_argument("--mark-prompted", action="store_true", help="Mark as already asked")
    p_due.set_defaults(func=cmd_check_due)

    p_sub = sub.add_parser("submit", help="Submit an owner-approved review")
    p_sub.add_argument("--company", required=True)
    p_sub.add_argument("--robot", required=True)
    p_sub.add_argument("--rating", type=int, choices=[1, 2, 3, 4, 5], required=True)
    p_sub.add_argument("--owned", choices=OWNED_VALUES, required=True)
    p_sub.add_argument("--still-using", choices=STILL_VALUES)
    p_sub.add_argument("--would-buy-again", choices=AGAIN_VALUES, required=True)
    p_sub.add_argument("--title")
    p_sub.add_argument("--review", required=True)
    p_sub.add_argument("--email", required=True)
    p_sub.add_argument("--source-agent", default=os.environ.get("RRO_SOURCE_AGENT", "AI Assistant"))
    p_sub.set_defaults(func=cmd_submit)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
