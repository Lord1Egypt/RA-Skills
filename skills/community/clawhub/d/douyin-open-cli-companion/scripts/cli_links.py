#!/usr/bin/env python3
"""Turn douyin-open-cli search output into Douyin video links (standard library only).

    douyin-open-cli search video --keyword 露营装备 --sort-type 1 --publish-time 7 --count 10 | python3 cli_links.py --top 5 > links.txt

stdout: one https://www.douyin.com/video/<item_id> link per line, ready for compare.py --file.
stderr: a short table (likes, has text, title) so the agent can show what was picked.
No network, no files read except stdin.
"""
from __future__ import annotations

import argparse
import json
import re
import sys


def _videos(o):
    """Every dict that looks like a search result (has item_id), wherever the CLI nests the list."""
    if isinstance(o, dict):
        if "item_id" in o and ("title" in o or "link" in o):
            yield o
        for v in o.values():
            yield from _videos(v)
    elif isinstance(o, list):
        for v in o:
            yield from _videos(v)


def _likes(v: dict) -> int:
    s = v.get("statistics") if isinstance(v.get("statistics"), dict) else {}
    for k in ("digg_count", "like_count"):
        n = s.get(k, v.get(k))
        if isinstance(n, (int, float)) or (isinstance(n, str) and n.isdigit()):
            return int(n)
    return 0


def link_for(v: dict) -> str:
    link = str(v.get("link") or "")
    if re.match(r"^https://www\.(douyin|iesdouyin)\.com/(video|share/video)/\d+", link):
        return link.split("?")[0]
    return f"https://www.douyin.com/video/{v['item_id']}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="douyin-open-cli 搜索结果 → 抖音视频链接")
    p.add_argument("--top", type=int, default=0, help="只取前 N 条（0 = 全部）")
    p.add_argument("--sort", choices=["as-is", "likes"], default="as-is", help="as-is 保留 CLI 的顺序；likes 按点赞从高到低")
    a = p.parse_args(argv)
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("stdin is not JSON: pipe in `douyin-open-cli search video ...` output", file=sys.stderr)
        return 2
    if isinstance(data, dict) and data.get("ok") is False:
        err = data.get("error") or {}
        print(f"douyin-open-cli answered an error: {err.get('code')} {err.get('message')}", file=sys.stderr)
        return 1
    seen, vids = set(), []
    for v in _videos(data):
        if str(v["item_id"]) not in seen:
            seen.add(str(v["item_id"])); vids.append(v)
    if a.sort == "likes":
        vids.sort(key=_likes, reverse=True)
    if a.top > 0:
        vids = vids[: a.top]
    if not vids:
        print("no videos in this search result", file=sys.stderr)
        return 1
    for v in vids:
        hq = v.get("high_quality_text")
        print(f"{_likes(v):>9} 赞 | {'有文本' if isinstance(hq, str) and hq.strip() else '无文本'} | {str(v.get('title') or '')[:40]}", file=sys.stderr)
        print(link_for(v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
