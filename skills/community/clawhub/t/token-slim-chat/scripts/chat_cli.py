#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""省Token对话 · 产品命令行（四项可加能力：scan / preview / slim / handoff / snapshot）。

纪律：原件只读；四项能力各自独立，不改 slim_chat() 既有输出与唯一真值源。
用法：
  python3 chat_cli.py scan --file <原件> [--question ...]
  python3 chat_cli.py preview --file <原件> --question <问题> --keywords k1,k2
  python3 chat_cli.py slim --file <原件> --question <问题> --keywords k1,k2 [--out <瘦身件.md>] [--card] [--snapshot-dir <目录>]
  python3 chat_cli.py handoff --file <原件> --question <问题> --keywords k1,k2
  python3 chat_cli.py snapshot --file <原件> --question <问题> --keywords k1,k2 --out-dir <目录>
  python3 chat_cli.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

from slim_chat_core import (
    CREDENTIAL,
    dry_run_preview,
    extract_whitelist,
    make_handoff_card,
    md5_of,
    parse_blocks,
    scan_chat,
    slim_chat,
    snapshot_manifest,
)

ROOT = pathlib.Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
REAL_SAMPLE = WORKSPACE / ".workbuddy/memory/GEO业务_商机讨论记录_20261221.md"
METRICS = ROOT / "results/matrix_metrics.json"


def _kws(s: str) -> list[str]:
    return [k.strip() for k in s.split(",") if k.strip()]


def _prep(text: str, keywords: list[str]):
    """与 matrix_verify.run_case 同源准备：先滤真在场关键词，再显式抽白名单，保证与真值源逐字一致。"""
    live = [k for k in keywords if k.lower() in text.lower()]
    wl = extract_whitelist(parse_blocks(text.splitlines()), live, max_items=24)
    return live, wl


def _load(args) -> str:
    p = pathlib.Path(args.file)
    assert p.is_file(), "原件不存在：%s" % p
    return p.read_text(encoding="utf-8")


def selftest() -> int:
    """四项能力正反例自测 + 真值源不变核对。"""
    fails = []
    text = REAL_SAMPLE.read_text(encoding="utf-8")
    before = hashlib.md5(text.encode("utf-8")).hexdigest()
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))
    case = next(c for c in metrics["cases"] if c["id"] == "A1_rep")
    q = case["question"]
    live, wl = _prep(text, case["keywords_used"])

    # 1. scan 正例：真分词与建议在位、只读
    sc = scan_chat(text, q)
    if not (sc["readonly"] and sc["input_tokens"] > 0):
        fails.append("scan 基本字段异常")
    if sc["input_tokens"] != case["full_tokens"] or sc["recommendation"] not in ("建议压缩", "暂不压缩", "禁用直通"):
        fails.append("scan 真分词/建议不符：%s / %s" % (sc["input_tokens"], sc["recommendation"]))
    # 1b. scan 反例：含真凭据字面值必须判「禁用直通」
    assert CREDENTIAL.search("api_key = 'sk-" + "A" * 24 + "'")
    cred = "用户：请把 api_key = 'sk-" + "A" * 24 + "' 带上\n" + text
    sc_cred = scan_chat(cred, q)
    if sc_cred["recommendation"] != "禁用直通":
        fails.append("scan 凭据反例未拦")

    # 2. preview 正例：两段只读、确认块齐、原件 MD5 不变
    pv = dry_run_preview(text, q, live, doc_label=REAL_SAMPLE.name, whitelist=wl)
    if not pv["source_unchanged"] or pv["source_md5"] != before or pv["after_md5"] != before:
        fails.append("preview 原件 MD5 变动")
    if abs(pv["estimated_saving_pct"] - case["saving_pct"]) > 0.02:
        fails.append("preview 估算省幅与真值源不符：%.2f vs %.2f" % (pv["estimated_saving_pct"], case["saving_pct"]))
    for k in ("原件 MD5", "预计省幅", "三栏锚点零丢", "确认后方可执行"):
        if k not in pv["confirm_block"]:
            fails.append("preview 确认块缺：" + k)

    # 3. handoff 正例：三字段齐、不覆写历史事实；反例：删三字段应可核出
    res = slim_chat(text, q, live, doc_label=REAL_SAMPLE.name, whitelist=wl)
    card = make_handoff_card(res)
    for k in ("停在哪", "下一步读哪个行号", "未覆盖依赖", "不覆写历史事实"):
        if k not in card:
            fails.append("handoff 缺：" + k)
    if "[L" not in card:
        fails.append("handoff 缺原件行号指针")

    # 4. snapshot 正例：清单 MD5 与原件一致、行号映射齐、原件只读
    tmp = ROOT / "results/_selftest_snapshot"
    mf = snapshot_manifest(REAL_SAMPLE, res, tmp)
    if mf["source_md5"] != before or not mf["line_map"]["kept_lines"] or not mf["slim_md5"]:
        fails.append("snapshot 清单字段不符")
    if md5_of(REAL_SAMPLE) != before:
        fails.append("四项能力运行后原件被改动")

    # 5. 真值源不变
    if (metrics["avg_saving_pct"], metrics["avg_retention_pct"], metrics["total_struct_errors"]) != (40.47, 100.0, 0):
        fails.append("真值源被改动")

    if fails:
        print("四项能力自测 FAIL：")
        for f in fails:
            print("  -", f)
        return 2
    print("四项能力自测 PASS：scan 正例 1/1＋凭据反例 1/1；preview 只读＋确认块；"
          "handoff 三字段＋行号指针；snapshot MD5＋行号映射；真值源 40.47% / 100.0% / 0 不变。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="省Token对话 · 四项可加能力命令行")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    def add_common(p, need_q=False):
        p.add_argument("--file", required=True)
        if need_q:
            p.add_argument("--question", required=True)
            p.add_argument("--keywords", default="")
        p.add_argument("--json", action="store_true")

    add_common(sub.add_parser("scan"))
    add_common(sub.add_parser("preview"), True)
    p_slim = sub.add_parser("slim"); add_common(p_slim, True)
    p_slim.add_argument("--out")
    p_slim.add_argument("--card", action="store_true", help="随件附续接卡三字段")
    p_slim.add_argument("--snapshot-dir", help="同出压缩前存档快照清单")
    add_common(sub.add_parser("handoff"), True)
    p_snap = sub.add_parser("snapshot"); add_common(p_snap, True)
    p_snap.add_argument("--out-dir", required=True)

    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.cmd:
        ap.print_help()
        return 2

    src = pathlib.Path(args.file)
    text = _load(args)
    q = getattr(args, "question", "")
    kws = _kws(getattr(args, "keywords", ""))
    live, wl = _prep(text, kws)
    doc_label = src.name

    if args.cmd == "scan":
        out = scan_chat(text, q, doc_label)
    elif args.cmd == "preview":
        out = dry_run_preview(text, q, live, doc_label=doc_label, whitelist=wl)
    elif args.cmd == "slim":
        res = slim_chat(text, q, live, doc_label=doc_label, whitelist=wl)
        piece = res["slim_text"] + ("\n" + make_handoff_card(res) if args.card else "")
        if args.out:
            dest = pathlib.Path(args.out)
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(piece, encoding="utf-8")
        if args.snapshot_dir:
            snapshot_manifest(src, res, pathlib.Path(args.snapshot_dir),
                              pathlib.Path(args.out) if args.out else None)
        out = res if args.json else {
            "full_tokens": res["full_tokens"], "slim_tokens": res["slim_tokens"],
            "saving_pct": round(res["saving_pct"], 2), "retention_pct": res["retention_pct"],
            "struct_errors": res["struct_errors"], "bypass": res["bypass"],
            "out": args.out or "(未写文件，仅标准输出见 --json)",
        }
    elif args.cmd == "handoff":
        out = make_handoff_card(slim_chat(text, q, live, doc_label=doc_label, whitelist=wl))
    elif args.cmd == "snapshot":
        out = snapshot_manifest(src, slim_chat(text, q, live, doc_label=doc_label, whitelist=wl), pathlib.Path(args.out_dir))
    else:
        return 2

    if isinstance(out, str):
        print(out)
    elif args.json or args.cmd in ("scan", "preview", "snapshot"):
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
