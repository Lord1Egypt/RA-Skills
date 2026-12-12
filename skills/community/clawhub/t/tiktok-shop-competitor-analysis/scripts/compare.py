#!/usr/bin/env python3
"""Read 3+ TikTok videos by one creator and get one creator report (LinkDigest API).

Mixed creators get a plain comparison page instead.

    python3 compare.py link1 link2 link3                # read all, then one report
    python3 compare.py --file links.txt                 # one link (or share text) per line
    python3 compare.py link1 link2 --format json        # the batch JSON instead of Markdown

Standard library only. Reads LINKDIGEST_API_KEY; talks only to linkdigest.dev.
Cached links are free; each new link is billed like a single read; the report
is billed once per started ten links.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linkdigest as ld  # noqa: E402

BATCH = "https://linkdigest.dev/api/v1/digest/batch"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Read 3+ TikTok videos by one creator, get one creator report")
    p.add_argument("links", nargs="*", help="links or whole share texts, 3+ by the same creator")
    p.add_argument("--file", help="a text file with one link per line")
    p.add_argument("--label", default="", help="a name for this batch, to find it later in the console")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--timeout", type=int, default=900, help="how many seconds to wait at most (default 900)")
    args = p.parse_args(argv)

    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    if not key:
        ld.log(f"Needs LINKDIGEST_API_KEY: create one at {ld.KEYS_URL} (5 free credits on sign-up, no card), then export LINKDIGEST_API_KEY=ld_live_...")
        return ld.EXIT_USAGE
    links = list(args.links)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            links += [line.strip() for line in f if line.strip()]
    if len(links) < 2:
        ld.log("Give at least 2 links (3+ by one creator for a creator report).")
        return ld.EXIT_USAGE

    body = {"urls": links, "synthesis": True, **({"label": args.label} if args.label else {})}
    try:
        status, _, payload = ld.call("POST", BATCH, key, body, timeout=120)
    except (urllib.error.URLError, OSError) as err:
        ld.log(f"Cannot reach linkdigest.dev: {err}{ld.net_hint(err)}")
        return ld.EXIT_ERROR
    if status == 401:
        ld.log(f"Invalid key (401). Create a new one at {ld.KEYS_URL}.")
        return ld.EXIT_AUTH
    if status == 402:
        ld.log(f"Not enough credits (402, nothing charged): {ld.field(payload, 'error', '')} Top up: {ld.field(payload, 'starter_url', '') or ld.field(payload, 'buy_url', '')}")
        return ld.EXIT_PAYMENT
    if status not in (200, 202):
        ld.log(f"Submit failed (HTTP {status}): {ld.field(payload, 'error', payload)}")
        return ld.EXIT_ERROR

    batch_id = ld.field(payload, "batch_id", "")
    ld.log(f"Submitted {len(links)} links, batch {batch_id}, reading…")
    deadline = time.time() + args.timeout
    state = payload
    while time.time() < deadline:
        status, _, state = ld.call("GET", f"{BATCH}/{batch_id}", key, None, timeout=60)
        synth = ld.field(state, "synthesis", None) or {}
        if ld.field(state, "status", "") == "done" and (not synth or synth.get("status") not in ("running", "pending")):
            break
        ld.log(f"Read {ld.field(state, 'done', 0)}/{ld.field(state, 'total', len(links))}…")
        time.sleep(6)
    else:
        ld.log(f"Not finished yet. Fetch the same batch later: GET {BATCH}/{batch_id}")
        return ld.EXIT_TIMEOUT

    # The full digests come back keyed by link when asked for; the plain poll only lists items.
    try:
        _, _, full = ld.call("GET", f"{BATCH}/{batch_id}?include=digests", key, None, timeout=60)
        if isinstance(full, dict) and isinstance(full.get("digests"), dict):
            state = full
    except (urllib.error.URLError, OSError):
        pass

    if args.format == "json":
        print(json.dumps(state, ensure_ascii=False, indent=2))
    else:
        synth = ld.field(state, "synthesis", None) or {}
        text = synth.get("raw_markdown") or synth.get("summary") or ""
        print(f"# Report: {args.label or batch_id}\n")
        if text:
            print(text)
        else:
            err = ld.field(state, "synthesis_error", "")
            print(f"(No report was written{': ' + str(err) if err else ''}. At least 2 links must read.)")
        digests = ld.field(state, "digests", None)
        digests = digests if isinstance(digests, dict) else {}
        print("\n## Each link\n")
        for item in ld.field(state, "items", []) or []:
            url = item.get("url", "")
            d = digests.get(url) or {}
            title = d.get("title") or (d.get("caption") or "").split("\n")[0][:40] or "(no title)"
            if item.get("status") in ("done", "cached"):
                print(f"- {title} — {d.get('author') or ''} — {url}")
            else:
                print(f"- Not read ({item.get('error_code') or item.get('status')}, not charged) — {url}")
    failed = ld.field(state, "failed", 0)
    ld.log(f"Done: {ld.field(state, 'done', 0)} read, {failed} not read; {ld.field(state, 'credits_total', 0)} credits in all.")
    return ld.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
