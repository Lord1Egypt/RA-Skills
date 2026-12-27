#!/usr/bin/env python3
"""对标账号分析：一个抖音 / 小红书博主的链接 → 读他的多条视频 → 一份对标报告（LinkDigest API）。

    python3 study.py <博主主页、他的一条视频/笔记链接，或抖音博主的名字>   # 只看计划和要花多少积分（不开始）
    python3 study.py <链接> --yes                                  # 确认后开始，读完打印报告
    python3 study.py <链接> --videos 15 --urls-file links.txt --yes # 指定条数，补上你手里的视频链接

抖音（链接或名字）: ONE call, POST /api/v1/benchmark (dry_run first), polled at GET /api/v1/benchmark/{id}: the videos
read in full, openings with a link to the second, the 16 opening formats, cadence, the report and 3 next-video ideas with
shot-by-shot scripts (since 1.1.0). 小红书: POST /api/v1/creator-study, polled at GET /api/v1/creator-study/{id}.
Standard library only. Reads LINKDIGEST_API_KEY; talks only to linkdigest.dev.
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

STUDY = "https://linkdigest.dev/api/v1/creator-study"
BENCHMARK = "https://linkdigest.dev/api/v1/benchmark"
SIGNUP = "https://linkdigest.dev/signin?ref=skill-duibiao-zhanghao-fenxi&next=/app/keys"


def is_xiaohongshu(text: str) -> bool:
    return any(h in text for h in ("xiaohongshu.com", "xhslink.com", "rednote.com"))


def post(key: str, body: dict, deadline: float, url: str = STUDY):
    """POST, waiting out the first read of a new link and the list of the creator's posts (202 pending: the same POST
    joins it; the read is billed once, the list is free)."""
    while True:
        status, headers, payload = ld.call("POST", url, key, body, timeout=120)
        if status == 202 and ld.field(payload, "pending"):
            if time.time() > deadline:
                return status, headers, payload
            listing = ld.field(payload, "step") == "listing_posts"
            ld.log("正在列出 TA 的作品（免费，抖音几秒，小红书最长一分钟）…" if listing else "先读这个链接确认是哪个博主（新视频 30–90 秒）…")
            time.sleep(10 if listing else 15)
            continue
        return status, headers, payload


def explain(status: int, payload, headers) -> int:
    """A refusal, with the API's own next step; never a guess."""
    code = ld.field(payload, "error_code", "")
    if status == 401:
        ld.log(f"需要 API Key（401 {code}）。请用户打开 {ld.field(payload, 'signup_url', SIGNUP)} 登录并生成 Key（注册送免费积分，不用绑卡），再 export LINKDIGEST_API_KEY=ld_live_...")
        return ld.EXIT_AUTH
    if status == 422 and code == "not_enough_videos":
        ld.log(f"找到的视频不够（{ld.field(payload, 'found', 0)} 条，至少 {ld.field(payload, 'needed', 3)} 条），没有开始，也没有扣报告的费。")
        ld.log(ld.field(payload, "next_zh", "") or ld.field(payload, "error", ""))
        return ld.EXIT_UNREADABLE
    if status == 422 and code == "not_a_creator_link":
        ld.log(f"这不是抖音 / 小红书博主的链接（422）：{ld.field(payload, 'error', '')}")
        return ld.EXIT_USAGE
    if status == 422 and code == "creator_not_found":
        ld.log(ld.field(payload, "next_zh", "") or ld.field(payload, "error", ""))
        ld.log("请用户把这个博主的主页链接或他的一条视频链接（分享 → 复制链接）发来，再运行一次。不要自己编链接。")
        return ld.EXIT_USAGE
    if status == 429:
        ld.log(f"太频繁或积分被别的调用占着（429 {code}），没有扣费：{ld.field(payload, 'error', '')}")
        return ld.EXIT_RATE_LIMITED
    if status == 402:
        ld.log(f"积分不够（402 {code}），没有扣费：{ld.field(payload, 'error', '')}")
        for name in ("starter_url", "buy_url", "subscribe_url"):
            if ld.field(payload, name):
                ld.log(f"{name}: {ld.field(payload, name)}")
        return ld.EXIT_PAYMENT
    return ld.fail(status, payload, headers)


def plan_lines(p: dict) -> list[str]:
    c = ld.field(p, "creator", {}) or {}
    est = ld.field(p, "estimate", {}) or {}
    src = ld.field(p, "sources", {}) or {}
    card = (ld.field(p, "link_read", {}) or {}).get("card")
    lines = [f"博主：{c.get('author', '')}（{c.get('platform', '')}）" + ("，链接是主页" if c.get("profile_link") else "")]
    if card and card.get("text"):
        lines.append("主页：" + " / ".join(card["text"].splitlines()[:2]))
    lines.append(
        f"凑到 {est.get('videos', 0)} 条（你给的 {src.get('given', 0)}，链接本身 {src.get('link', 0)}，你读过的 {src.get('own_reads', 0)}，公开内容库 {src.get('library', 0)}，TA 的作品列表 {src.get('list', 0)}；最多 {ld.field(p, 'videos_max', '')} 条）"
    )
    lines.append("估价：" + str(est.get("note_zh") or est.get("note") or ""))
    return lines


def bench_plan_lines(p: dict) -> list[str]:
    c = ld.field(p, "creator") or {}
    est = ld.field(p, "estimate", {}) or {}
    src = ld.field(p, "sources", {}) or {}
    lines = [f"博主：{c.get('author', '')}（抖音）" + ("，链接是主页" if c.get("profile_link") else "") if c else "博主：这个链接还没读过，开始后先读它确认是哪个博主"]
    lines.append(
        f"找到 {ld.field(p, 'candidates', 0)} 条候选（你给的 {src.get('given', 0)}，链接本身 {src.get('link', 0)}，你读过的 {src.get('own_reads', 0)}，公开内容库 {src.get('library', 0)}，TA 的作品列表 {src.get('list', 0)}），深读 {est.get('videos', 0)} 条"
        + ("；候选多于要读的条数，先用决策模型看一遍，深读留给开头最强、不是广告的" if est.get("will_screen") else "")
    )
    lines.append("估价：" + str(est.get("note_zh") or est.get("note") or ""))
    if ld.field(p, "note_zh"):
        lines.append(str(ld.field(p, "note_zh")))
    return lines


def benchmark(key: str, args, urls: list[str], deadline: float) -> int:
    """抖音: the whole 对标 job in one call (POST /api/v1/benchmark), then the answer as Markdown or JSON."""
    body = {"creator": args.url, **({"videos": args.videos} if args.videos else {}), **({"urls": urls} if urls else {}),
            **({"depth": args.depth} if args.depth else {}), "lang": args.lang}
    if not args.yes:
        status, headers, plan = post(key, {**body, "dry_run": True}, deadline, BENCHMARK)
        if status != 200:
            return explain(status, plan, headers)
        if args.format == "json":
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        else:
            print("\n".join(bench_plan_lines(plan)))
        est = ld.field(plan, "estimate", {}) or {}
        ld.log(
            f"只看了计划，没有开始。{'约' if est.get('exact') or est.get('credits_total') == est.get('credits_total_min') else '最多'} {est.get('credits_total')} 积分，账户剩 {est.get('credits_left')}。"
            + ("超过余额：先问用户要不要充值或少读几条（--videos）。" if est.get("over_balance") else "")
            + " 用户同意后加 --yes 再运行。"
        )
        return ld.EXIT_OK

    status, headers, run = post(key, {**body, "wait": True}, deadline, BENCHMARK)
    if status not in (200, 202) or not ld.field(run, "benchmark_id"):
        return explain(status, run, headers)
    bid = run["benchmark_id"]
    ld.log("\n".join(bench_plan_lines(run)))
    ld.log(f"已开始，benchmark_id {bid}。")
    poll = f"{BENCHMARK}/{bid}"
    while ld.field(run, "status") not in ("done", "failed"):
        if time.time() > deadline:
            ld.log(f"还没写完。稍后用同一个 Key GET {poll} 接着取。")
            return ld.EXIT_TIMEOUT
        pr = ld.field(run, "progress", {}) or {}
        ld.log(f"{ld.field(run, 'status')}：读了 {pr.get('read', 0)}/{pr.get('picked', 0) or pr.get('candidates', 0)} 条…")
        time.sleep(15)
        status, headers, run = ld.call("GET", poll, key, None, timeout=60)
        if status not in (200, 202):
            return explain(status, run, headers)
    credits = (ld.field(run, "credits", {}) or {}).get("total", 0)
    if ld.field(run, "status") == "failed":
        ld.log(f"没写成：{ld.field(run, 'error', '')}（没写成的报告不扣费；已读的视频按各自的价，共 {credits} 积分）")
        return ld.EXIT_ERROR
    if args.format == "json":
        print(json.dumps(run, ensure_ascii=False, indent=2))
    else:
        print(ld.field(run, "markdown", ""))
        print("\n### 读到的视频（编号就是报告里的 #N）\n")
        for v in ld.field(run, "videos", []) or []:
            print(f"{v.get('n')}. {v.get('url')}")
    q = ld.field(run, "quotes", {}) or {}
    ld.log(f"完成：{len(ld.field(run, 'videos', []) or [])} 条读到；原话核对 {q.get('verified', 0)}/{q.get('total', 0)}，带时间点 {q.get('timed', 0)}；共 {credits} 积分，用时 {ld.field(run, 'elapsed_seconds', 0)} 秒。")
    return ld.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="对标账号分析 / Creator study")
    ap.add_argument("url", help="博主主页链接、他的一条视频 / 笔记链接（整段分享文案也行），或抖音博主的名字")
    ap.add_argument("--videos", type=int, default=None, help="读多少条：抖音默认 10（3–30），小红书默认 20（受套餐一批条数限制）")
    ap.add_argument("--depth", choices=["full", "script"], default=None, help="抖音：full（默认，口播 + 画面字 + 关键帧）或 script（只读口播，便宜一半）")
    ap.add_argument("--lang", choices=["zh", "en"], default="zh", help="抖音报告的语言（默认中文）")
    ap.add_argument("--urls-file", help="你手里他的视频链接，每行一条")
    ap.add_argument("--yes", action="store_true", help="确认开始（不加只看计划和估价，0 积分）")
    ap.add_argument("--premium", action="store_true", help="小红书：账户里已买的深度报告用在这份上（不会自动购买）")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--timeout", type=int, default=1800, help="最多等多少秒（默认 1800）")
    args = ap.parse_args(argv)

    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    if not key:
        ld.log(f"需要 LINKDIGEST_API_KEY：请用户打开 {SIGNUP} 登录生成（注册送免费积分，不用绑卡），然后 export LINKDIGEST_API_KEY=ld_live_...")
        return ld.EXIT_USAGE
    urls: list[str] = []
    if args.urls_file:
        with open(args.urls_file, encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip()]
    deadline = time.time() + args.timeout
    if not is_xiaohongshu(args.url):
        try:
            return benchmark(key, args, urls, deadline)
        except (urllib.error.URLError, OSError) as err:
            ld.log(f"连不上 linkdigest.dev: {err}{ld.net_hint(err)}")
            return ld.EXIT_ERROR
    body = {"url": args.url, "videos": args.videos or 20, **({"urls": urls} if urls else {}), **({"premium": True} if args.premium else {})}

    try:
        if not args.yes:
            status, headers, plan = post(key, {**body, "dry_run": True}, deadline)
            if status != 200:
                return explain(status, plan, headers)
            if args.format == "json":
                print(json.dumps(plan, ensure_ascii=False, indent=2))
            else:
                print("\n".join(plan_lines(plan)))
            est = ld.field(plan, "estimate", {}) or {}
            ld.log(
                f"只看了计划，没有开始。约 {est.get('credits_estimate')} 积分，账户剩 {est.get('credits_left')}。"
                + ("超过余额：先问用户要不要充值或少读几条（--videos）。" if est.get("over_balance") else "")
                + " 用户同意后加 --yes 再运行。"
            )
            return ld.EXIT_OK

        status, headers, study = post(key, body, deadline)
        if status not in (200, 202) or not ld.field(study, "study_id"):
            return explain(status, study, headers)
        sid = study["study_id"]
        ld.log("\n".join(plan_lines(study)))
        ld.log(f"已开始，study_id {sid}。")
        poll = f"{STUDY}/{sid}"
        while ld.field(study, "status") == "running":
            if time.time() > deadline:
                ld.log(f"还没写完。稍后用同一个 Key GET {poll} 接着取。")
                return ld.EXIT_TIMEOUT
            v = ld.field(study, "videos", {}) or {}
            ld.log(f"读了 {v.get('read', 0)}/{v.get('total', 0)} 条…")
            time.sleep(12)
            status, headers, study = ld.call("GET", poll, key, None, timeout=60)
            if status not in (200, 202):
                return explain(status, study, headers)
    except (urllib.error.URLError, OSError) as err:
        ld.log(f"连不上 linkdigest.dev: {err}{ld.net_hint(err)}")
        return ld.EXIT_ERROR

    if args.format == "json":
        print(json.dumps(study, ensure_ascii=False, indent=2))
    else:
        report = ld.field(study, "report") or {}
        print(report.get("markdown") or f"（报告没写成：{ld.field(study, 'report_error', '')}。没有扣报告的费。）")
        if ld.field(study, "note"):
            print(f"\n> {study['note']}")
        prem = ld.field(study, "premium", {}) or {}
        if prem.get("markdown"):
            print("\n" + prem["markdown"])
        # The report's "#N" counts only the videos that were read, in order; one not read has no number.
        print("\n### 读到的视频（编号就是报告里的 #N）\n")
        n = 0
        for item in ld.field(study, "items", []) or []:
            if item.get("status") in ("done", "cached"):
                n += 1
                print(f"{n}. {item.get('url')}")
            else:
                print(f"- {item.get('url')}（没读到：{item.get('error_code') or item.get('status')}，不扣费）")
        if prem.get("state") == "offer" and prem.get("upgrade_url"):
            print(f"\n深度报告（¥{prem.get('price_cny')}，支付宝）：多 3 条「下一条可以拍什么」，带拍摄脚本。用户登录后打开 {prem['upgrade_url']} 购买。")
        print(f"\n控制台：{ld.field(study, 'page_url', '')}")
    q = ((ld.field(study, "report") or {}).get("quotes") or {})
    ld.log(f"完成：{(ld.field(study, 'videos', {}) or {}).get('read', 0)} 条读到；原话核对 {q.get('verified', 0)}/{q.get('total', 0)}；共 {ld.field(study, 'credits_total', 0)} 积分。")
    return ld.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
