#!/usr/bin/env python3
"""AI 检测结果留痕：把任意 AI 文本检测器的结果按稿件记录下来，查看改前改后各轮变化。

本脚本完全本地运行：不读取任何 API key、不发起网络请求、不上传稿件。
核心改写流程不依赖检测器；这里只是可选的记录工具。

用法:
    # 1) 录入手工检测结果（任何检测器：网页版截图上的百分比抄进来即可）
    python3 ai_check.py 稿件.txt --record --ai 0.42 --suspect 0.10 [--source 某检测器] [--note "第3章改前"]

    # 2) 查看同一稿件各轮检测结果
    python3 ai_check.py 稿件.txt --compare

环境变量:
    NOVEL_HUMANIZE_LOG  选填，记录文件路径；默认 稿件同目录/检测结果.jsonl
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path


# ---------- 留痕 ----------
def default_log(path):
    return os.environ.get("NOVEL_HUMANIZE_LOG") or str(Path(path).resolve().parent / "检测结果.jsonl")


def load_records(log_path, title):
    p = Path(log_path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()
            and json.loads(l).get("title") == title]


def next_round(records):
    return (max((r.get("round", 0) for r in records), default=0) or 0) + 1


def append_record(log_path, title, source, ai, suspect, note, flagged=None):
    rec = {"time": dt.datetime.now().isoformat(timespec="seconds"), "title": title, "source": source,
           "round": None, "ai_ratio": ai, "suspect_ratio": suspect, "note": note or "", "flagged": flagged or []}
    rec["round"] = next_round(load_records(log_path, title))
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def print_compare(records):
    if not records:
        print("该稿件还没有检测记录。")
        return

    def cell(s, w):
        s = str(s)
        pad = w - sum(2 if ord(ch) > 0x2E7F else 1 for ch in s)
        return s + " " * max(0, pad)

    print("%s %s %s %s %s %s" % (cell("轮次", 6), cell("方式", 10), cell("AI占比", 9), cell("疑似AI", 9), cell("AI+疑似", 10), "备注"))
    for r in sorted(records, key=lambda x: x.get("round", 0)):
        ai, su = float(r["ai_ratio"]), float(r["suspect_ratio"])
        print("%s %s %s %s %s %s" % (
            cell(r.get("round"), 6), cell(r.get("source"), 10), cell("%.0f%%" % (ai * 100), 9),
            cell("%.0f%%" % (su * 100), 9), cell("%.0f%%" % ((ai + su) * 100), 10), r.get("note", "")))
    first, last = records[0], records[-1]
    print("\n首轮 AI+疑似 %.0f%% → 最近一轮 %.0f%%" % (
        (float(first["ai_ratio"]) + float(first["suspect_ratio"])) * 100,
        (float(last["ai_ratio"]) + float(last["suspect_ratio"])) * 100))


def _ratio(v):
    v = float(v)
    if not 0 <= v <= 1:
        raise argparse.ArgumentTypeError("比例需在 0–1 之间，如 0.42")
    return v


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI 检测结果留痕（纯本地，不需要任何 API key）")
    ap.add_argument("file", help="UTF-8 文本稿件（--record/--compare 时用作稿件标识）")
    ap.add_argument("--record", action="store_true", help="录入手工检测结果")
    ap.add_argument("--compare", action="store_true", help="打印该稿件各轮检测记录")
    ap.add_argument("--ai", type=_ratio, help="--record 时：AI 占比（0–1）")
    ap.add_argument("--suspect", type=_ratio, default=0.0, help="--record 时：疑似 AI 占比（0–1）")
    ap.add_argument("--source", default="手工录入", help="--record 时：检测器名称，如「朱雀」「GPTZero」")
    ap.add_argument("--note", default="", help="备注，如「第3章改前」")
    a = ap.parse_args(argv)

    title = Path(a.file).stem
    log_path = default_log(a.file)

    if a.compare:
        print_compare(load_records(log_path, title))
        return 0
    if a.record:
        if a.ai is None:
            ap.error("--record 需要 --ai")
        rec = append_record(log_path, title, a.source, a.ai, a.suspect, a.note)
        print("已记录：%s 第 %d 轮 ｜ AI %.0f%% ｜ 疑似 %.0f%% ｜ %s" % (
            title, rec["round"], a.ai * 100, a.suspect * 100, a.note))
        print_compare(load_records(log_path, title))
        return 0

    print("本版本不调用任何接口、不需要 API key，也不会上传稿件。", file=sys.stderr)
    print("请用 --record 录入任意检测器的结果，或用 --compare 查看历次记录：", file=sys.stderr)
    print("  python3 ai_check.py %s --record --ai 0.42 --suspect 0.10 --source 朱雀 --note 改前" % a.file, file=sys.stderr)
    print("  python3 ai_check.py %s --compare" % a.file, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
