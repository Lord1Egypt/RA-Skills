#!/usr/bin/env python3
"""MAD Bounty Hunter CLI — one read-only pass, opt-in, prints a draft or a suppression.

Examples:
  python3 scripts/hunt.py --config examples/config.example.json --json
  python3 scripts/hunt.py --config my.json --feed tests/fixtures/open_empty.json
  python3 scripts/hunt.py --config my.json --feed tests/fixtures/open_id43.json \
      --safety-results checks.json --json

Exit codes: 0 = ok (drafts or clean suppressions printed), 2 = config refused,
3 = feed refused (empty/stale/unavailable/malformed). Never writes to chain, never asks
for a key, never posts anywhere.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import hunter  # noqa: E402
from hunter import Suppressed, BaseReader  # noqa: E402
import pipeline  # noqa: E402



def load_config(path: str) -> pipeline.HunterConfig:
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise Suppressed("CONFIG_INCOMPLETE", "config is not a JSON object")
    allowed = {"skills", "max_deposit_usdc", "min_net_usdc", "time_budget_hours", "trusted_rubric_hosts",
               "allowed_assets", "gas_budget_usdc", "trusted_verifiers", "worker", "max_feed_age_seconds"}
    unknown = sorted(set(d) - allowed)
    if unknown:
        raise Suppressed("CONFIG_INVALID", f"unknown config keys: {unknown}")
    if "private_key" in d or "privateKey" in d or "mnemonic" in d:
        raise Suppressed("CONFIG_FORBIDDEN", "this hunter never accepts a private key or mnemonic")
    cfg = pipeline.HunterConfig(
        skills=d.get("skills") or [],
        max_deposit_usdc=d.get("max_deposit_usdc"),
        min_net_usdc=d.get("min_net_usdc"),
        time_budget_hours=d.get("time_budget_hours"),
        trusted_rubric_hosts=d.get("trusted_rubric_hosts") or [],
        allowed_assets=d.get("allowed_assets") or [],
        gas_budget_usdc=d.get("gas_budget_usdc"),
        trusted_verifiers=d.get("trusted_verifiers") or [],
        worker=d.get("worker"),
        max_feed_age_seconds=int(d.get("max_feed_age_seconds") or hunter.FEED_MAX_AGE_SECONDS),
    )
    cfg.validate()
    return cfg


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="MAD Bounty Hunter: read-only, opt-in, one pass.")
    ap.add_argument("--config", required=True, help="JSON limits file (see examples/config.example.json)")
    ap.add_argument("--feed", default=hunter.FEED_URL, help="feed URL or local file path")
    ap.add_argument("--rpc", default="https://base-rpc.publicnode.com", help="Base JSON-RPC URL (read-only)")
    ap.add_argument("--safety-results", help="operator-supplied fresh MCP replies by bounty id")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    ap.add_argument("--now", type=int, default=None, help="override current unix time (tests)")
    ap.add_argument("--rubric-cache", default=None, help="directory of rubric files named by URL basename; read before the network (offline replay)")
    args = ap.parse_args(argv)

    try:
        cfg = load_config(args.config)
    except Suppressed as e:
        print(json.dumps({"status": "suppressed", "code": e.code, "detail": e.detail}))
        return 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "suppressed", "code": "CONFIG_INVALID", "detail": f"{type(e).__name__}: {e}"}))
        return 2

    now = args.now if args.now is not None else int(__import__("time").time())
    reader = BaseReader(args.rpc)

    if os.path.exists(args.feed):
        try:
            with open(args.feed, "r", encoding="utf-8") as f:
                feed = json.load(f)
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"status": "suppressed", "code": "FEED_MALFORMED", "detail": str(e)}))
            return 3
    else:
        feed = None

    def safety(bid: int) -> dict:
        records = {}
        if args.safety_results:
            try:
                with open(args.safety_results, encoding="utf-8") as fp:
                    records = json.load(fp)
            except (ValueError, OSError) as exc:
                raise Suppressed('SAFETY_MCP_ERROR', 'Cannot read safety results') from exc
        return hunter.safety_result(records, bid, int(__import__('time').time()))

    def rubric_fetcher(url: str, spec, spec_hash: str) -> dict:
        if args.rubric_cache:
            local = os.path.join(args.rubric_cache, os.path.basename(url.split("?")[0]))
            if os.path.exists(local):
                with open(local, "r", encoding="utf-8") as f:
                    return hunter.validate_rubric(json.load(f), url, spec_hash)
        return hunter.fetch_rubric(url, spec, spec_hash)

    result = pipeline.run_once(cfg, feed=feed, reader=reader, now=now, safety=safety,
                               rubric_fetcher=rubric_fetcher, feed_url=args.feed,
                               posted_check=True)
    if result["status"] == "suppressed":
        print(json.dumps(result, indent=1) if args.json else f"SUPPRESSED {result['code']}: {result['detail']}")
        return 3
    if args.json:
        print(json.dumps(result, indent=1, default=str))
    else:
        print(f"feed {result['generated_at_iso']} block {result['block']} count {result['feed_count']}")
        for d in result["drafts"]:
            print(pipeline.render_draft(d))
            print()
        for s in result["suppressed"]:
            print(f"SUPPRESSED id={s['id']} {s['code']}: {s['detail']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
