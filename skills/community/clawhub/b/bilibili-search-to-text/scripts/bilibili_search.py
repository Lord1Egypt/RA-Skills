#!/usr/bin/env python3
"""Search Bilibili (B站) videos by topic, read the ones you pick, and compare them (LinkDigest API).

    python3 bilibili_search.py "露营装备推荐"                       # list the videos (1 credit when found)
    python3 bilibili_search.py "露营装备推荐" --read 2              # also read the first 2 (speech only by default)
    python3 bilibili_search.py "露营装备推荐" --read 3 --compare    # ...and one comparison page over them
    python3 bilibili_search.py "camping gear" --limit 8 --format json

Standard library only. Reads LINKDIGEST_API_KEY; talks only to linkdigest.dev.
Reads go through the bundled linkdigest.py (202 queue + polling handled); the
comparison goes through the bundled compare.py at the same depth, so the videos
just read come from cache and only the comparison is billed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare  # noqa: E402
import linkdigest as ld  # noqa: E402

SEARCH = "https://linkdigest.dev/api/v1/search"


def title(r: dict) -> str:
    """The result's title without the site suffix search engines keep on B站 pages."""
    t = (r.get("title") or "").strip()
    for tail in ("_哔哩哔哩_bilibili", "_哔哩哔哩 (゜-゜)つロ 干杯~-bilibili"):
        if t.endswith(tail):
            t = t[: -len(tail)].strip()
    return t


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="B站按话题搜视频，再读成逐字稿、出一页对比 / Search Bilibili, read the videos, compare them")
    p.add_argument("query", help="话题，中文或英文，如 露营装备推荐、AI 编程、camping gear")
    p.add_argument("--limit", type=int, default=5, help="最多返回几条（1–10，默认 5）")
    p.add_argument("--read", type=int, default=0, help="接着读前 N 条（按条计费）")
    p.add_argument("--depth", choices=["script", "transcript", "full"], default="script",
                   help="script（默认）= 只读口播，每 2 分钟 1 积分；transcript = 全程逐字稿 + 少量截帧，1 积分 + 每 2 分钟 1 积分；full = 再加画面上的字，1 积分 + 每分钟 1 积分")
    p.add_argument("--compare", action="store_true", help="读完后把读到的几条写成一页对比（每 10 条 1 积分；刚读过的走缓存）")
    p.add_argument("--max-credits", type=int, help="每条最多花多少积分，超过的不读、不扣费")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = p.parse_args(argv)

    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    if not key:
        ld.log(f"搜索需要 LINKDIGEST_API_KEY：在 {ld.KEYS_URL} 创建（注册送 5 积分，不用卡），然后 export LINKDIGEST_API_KEY=ld_live_...")
        return ld.EXIT_USAGE
    if not 1 <= args.limit <= 10 or args.read < 0:
        ld.log("--limit 是 1 到 10；--read 不能是负数")
        return ld.EXIT_USAGE
    if args.compare and args.read < 2:
        ld.log("--compare 要和 --read 2 或更多一起用：至少读到 2 条才能对比。")
        return ld.EXIT_USAGE

    try:
        status, headers, payload = ld.call(
            "POST", SEARCH, key, {"query": args.query, "platform": "bilibili", "limit": args.limit}, timeout=120
        )
    except (urllib.error.URLError, OSError) as err:
        ld.log(f"连不上 linkdigest.dev: {err}{ld.net_hint(err)}")
        return ld.EXIT_ERROR
    if status == 401:
        ld.log(f"Key 无效（401）。在 {ld.KEYS_URL} 重新创建。")
        return ld.EXIT_AUTH
    if status == 402:
        ld.log(f"积分不够这次搜索（402，未扣费）：{ld.field(payload, 'error', '')} 付款链接：{ld.field(payload, 'starter_url', '') or ld.field(payload, 'buy_url', '')}")
        return ld.EXIT_PAYMENT
    if status == 429:
        ld.log(f"搜索太频繁或今天的免费搜索额度用完了（429）：{ld.field(payload, 'error', '')}")
        return ld.EXIT_RATE_LIMITED
    if status != 200:
        ld.log(f"搜索失败（HTTP {status}）：{ld.field(payload, 'error', payload)}")
        return ld.EXIT_ERROR

    results = ld.field(payload, "results", []) or []
    if args.format == "json" and not args.read:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"## B站搜索：{args.query}（{len(results)} 条，搜索 {ld.field(payload, 'credits', 0)} 积分）\n")
        for i, r in enumerate(results, 1):
            print(f"{i}. {title(r) or '(无标题)'}\n   {r.get('url')}")
    if not results:
        reason = ld.field(payload, "empty_reason", "")
        ld.log(f"没有找到网页已收录的 B站视频（未扣费）{('：' + str(reason)) if reason else ''}。换一个更具体的中文说法试试。")
        return ld.EXIT_OK

    code = ld.EXIT_OK
    read_ok: list[str] = []
    for i, r in enumerate(results[: args.read], 1):
        print(f"\n---\n\n# {i}. {title(r) or r.get('url')}\n", flush=True)
        extra = ["--format", args.format, "--depth", args.depth] + (["--max-credits", str(args.max_credits)] if args.max_credits else [])
        code = ld.main([r["url"], *extra])
        if code == ld.EXIT_OK:
            read_ok.append(r["url"])
        if code == ld.EXIT_PAYMENT and args.max_credits:
            # 402 is also the answer for a video over --max-credits (limited_by max_credits): skip it, read the next.
            ld.log(f"这条没读（402，未扣费）：超出 --max-credits {args.max_credits}，或积分不够。接着读下一条。")
            continue
        if code == ld.EXIT_PAYMENT:
            ld.log("积分不够，后面的不读了。付款链接在上面；买完重跑同一条命令，读过的走缓存不再扣费。")
            return code
    if args.compare:
        if len(read_ok) < 2:
            ld.log(f"只读到 {len(read_ok)} 条，不够 2 条，没有做对比。")
            return code
        print("\n---\n", flush=True)
        code = compare.main([*read_ok, "--depth", args.depth, "--label", f"B站 {args.query}"[:80], "--format", args.format])
    return code


if __name__ == "__main__":
    sys.exit(main())
