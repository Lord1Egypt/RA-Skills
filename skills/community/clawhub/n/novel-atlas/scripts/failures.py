#!/usr/bin/env python3
"""failures.py — 消费 lint_batch 写下的失败台账，回答「错在哪、要不要改规则」。

用法：
    python scripts/failures.py --book output/某书 stats
    python scripts/failures.py --book output/某书 list --code evidence_coord_format
    python scripts/failures.py --book output/某书 export --out output/某书/out/failures.md

`out/failures.jsonl` 由 `lint_batch.py` 在失败时追加，一次失败一行。这里只读不写
（除 `export` 的目标文件），也不参与任何门禁。

为什么单独成一个脚本：失败样本的价值是**可统计**——哪个错误码最常犯、
同一份内容被拒了几次（改了没改）、哪些批次反复不过。这些数字决定下一步该加
哪条规则、prompt 该补哪句，而不是靠回忆。人工复核的低置信断言也在这里列出，
和机器拒绝的样本一起构成审核队列。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, add_json, book_of, emit_json  # noqa: E402

LOG_NAME = "failures.jsonl"


def load_entries(book: Path):
    path = book / "out" / LOG_NAME
    if not path.exists():
        return [], path
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries, path


def _error_rows(entries):
    """把「一次运行一行」摊平成「一条错误一行」，便于按码统计。"""
    rows = []
    for e in entries:
        for item in e.get("errors") or []:
            rows.append({
                "ts": e.get("ts"),
                "batch": e.get("batch"),
                "sha": e.get("sha"),
                "attempt": e.get("attempt"),
                "code": item.get("code") or "unknown",
                "chapter": item.get("chapter"),
                "message": item.get("message") or "",
            })
    return rows


def _low_confidence(book: Path):
    """从 data.json 找低置信与未标注的断言（只统计，不改数据）。"""
    p = book / "data.json"
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    out = {"relations": {"low": [], "unmarked": 0},
           "foreshadows": {"low": [], "unmarked": 0}}
    for r in data.get("relations") or []:
        conf = r.get("confidence")
        label = f"{r.get('s')}→{r.get('t')}"
        if conf == "low":
            out["relations"]["low"].append(label)
        elif conf is None:
            out["relations"]["unmarked"] += 1
    for f in data.get("foreshadows") or []:
        conf = f.get("confidence")
        label = f"{f.get('id')}：{(f.get('content') or '')[:24]}"
        if conf == "low":
            out["foreshadows"]["low"].append(label)
        elif conf is None:
            out["foreshadows"]["unmarked"] += 1
    return out


def stats(book: Path, args):
    entries, path = load_entries(book)
    rows = _error_rows(entries)
    if not entries:
        payload = {"ok": True, "status": "ok", "command": "failures stats",
                  "book": str(book), "runs": 0, "errors": 0,
                  "note": "还没有失败记录：lint_batch 失败时会自动记入 out/failures.jsonl"}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print("还没有失败记录。lint_batch 校验失败时会自动记入 "
                  f"out/{LOG_NAME}；这里统计的是历史失败分布。")
        return 0

    by_code = Counter(r["code"] for r in rows)
    # 同一条错误会被重复记（内容没改就重跑），「问题数」按 (批次, 文案) 去重，
    # 比记录数更能说明「到底有几个坑要补」。
    distinct = {(r["batch"], r["code"], r["message"]) for r in rows}
    distinct_by_code = Counter(c for _, c, _ in distinct)
    batches_by_code = defaultdict(set)
    for r in rows:
        batches_by_code[r["code"]].add(r["batch"])
    repeated = [e for e in entries if (e.get("attempt") or 1) > 1]
    worst_batch = Counter(e.get("batch") for e in entries).most_common(5)
    low = _low_confidence(book)

    code = 0
    if args.json:
        emit_json("failures stats", book, code,
                  runs=len(entries), errors=len(rows), distinct_errors=len(distinct),
                  batches=sorted({e.get("batch") for e in entries}),
                  by_code=[{"code": c, "count": n, "distinct": distinct_by_code[c],
                            "batches": len(batches_by_code[c])}
                           for c, n in by_code.most_common()],
                  repeated_same_content=len(repeated),
                  busiest_batches=[{"batch": b, "runs": n} for b, n in worst_batch],
                  low_confidence=low)
        return code

    print(f"失败台账 out/{LOG_NAME}")
    print(f"  失败运行 {len(entries)} 次 · 错误记录 {len(rows)} 条 · "
          f"不同问题 {len(distinct)} 个 · 涉及批次 {len({e.get('batch') for e in entries})} 个")
    if rows:
        print(f"  时间范围 {min(r['ts'] for r in rows if r['ts'])} → "
              f"{max(r['ts'] for r in rows if r['ts'])}")
    print("按错误码（记录 / 不同问题）：")
    for c, n in by_code.most_common():
        print(f"  {n:4d} 次 / {distinct_by_code[c]:3d} 个  {c:32s} "
              f"{len(batches_by_code[c])} 个批次")
    if repeated:
        names = "、".join(sorted({e.get("batch") for e in repeated}))
        print(f"同一份内容被重复拒绝 {len(repeated)} 次（{names}）："
              "内容没改就重跑，改 prompt 比改 JSON 更有效")
    print("最常失败的批次：")
    for b, n in worst_batch:
        print(f"  {b}: {n} 次")
    if low is None:
        print("低置信断言：还没有 data.json，跳过")
        return code
    rel_low, fs_low = low["relations"]["low"], low["foreshadows"]["low"]
    print("低置信断言（建议人工复核）：")
    print(f"  关系 low {len(rel_low)} 条 · 未标注 {low['relations']['unmarked']} 条")
    for label in rel_low[:5]:
        print(f"    - {label}")
    print(f"  伏笔 low {len(fs_low)} 条 · 未标注 {low['foreshadows']['unmarked']} 条")
    for label in fs_low[:5]:
        print(f"    - {label}")
    if not rel_low and not fs_low:
        print("  （没有 low；未标注按 medium 处理，不算错）")
    return code


def list_rows(book: Path, args):
    entries, _ = load_entries(book)
    rows = _error_rows(entries)
    if args.code:
        rows = [r for r in rows if r["code"] == args.code]
    if args.batch:
        rows = [r for r in rows if r["batch"] == args.batch]
    rows = rows[-args.limit:] if args.limit else rows
    if args.json:
        emit_json("failures list", book, 0, count=len(rows), items=rows)
        return 0
    if not rows:
        print("没有匹配的失败记录。")
        return 0
    for r in rows:
        ch = f"·ch{r['chapter']}" if r["chapter"] else ""
        print(f"[{r['ts']}] {r['batch']}{ch} #{r['attempt']} {r['code']}")
        print(f"    {r['message']}")
    return 0


def export(book: Path, args):
    entries, _ = load_entries(book)
    rows = _error_rows(entries)
    out = Path(args.out) if args.out else book / "out" / "failures.md"
    if not rows:
        print("没有失败记录可导出。")
        return 0
    by_code = defaultdict(list)
    for r in rows:
        by_code[r["code"]].append(r)
    lines = ["# 失败样本清单", "",
             f"来源：`out/{LOG_NAME}`（{len(entries)} 次失败运行，{len(rows)} 条错误记录，"
             f"去重后 {len({(i['batch'], i['message']) for i in rows})} 个不同问题）", "",
             "用途：按错误码逐条回看原文，决定是补 prompt、补规则，还是把样本"
             "升级成测试用例。列出的都是**机器拒绝过**的样本，不是推测。", ""]
    for code_name, items in sorted(by_code.items(), key=lambda kv: -len(kv[1])):
        batches = sorted({i["batch"] for i in items})
        lines += [f"## `{code_name}`（{len(items)} 条 · {len(batches)} 个批次）", ""]
        seen = set()
        for i in items:
            key = (i["batch"], i["message"])
            if key in seen:
                continue
            seen.add(key)
            ch = f" 第 {i['chapter']} 章" if i["chapter"] else ""
            lines.append(f"- `{i['batch']}`{ch}（第 {i['attempt']} 次拒绝）：{i['message']}")
        lines.append("")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"已导出 {len(rows)} 条错误（去重后 {len({(i['batch'], i['message']) for i in rows})} 条）"
          f" → {out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(description="失败样本台账（lint 拒绝过什么、错在哪）")
    add_book(ap)
    sub = ap.add_subparsers(dest="command", metavar="{stats,list,export}")
    p_stats = sub.add_parser("stats", help="按错误码/批次汇总失败分布")
    add_json(p_stats, hidden=True)
    p_list = sub.add_parser("list", help="逐条列出失败记录")
    p_list.add_argument("--code", default="", help="只看某个错误码")
    p_list.add_argument("--batch", default="", help="只看某个批次")
    p_list.add_argument("--limit", type=int, default=20, help="最多显示多少条（默认 20，0 = 全部）")
    add_json(p_list, hidden=True)
    p_exp = sub.add_parser("export", help="导出按错误码分组的 markdown 清单")
    p_exp.add_argument("--out", default="", help="输出路径（默认 <书>/out/failures.md）")
    add_json(ap)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    if not getattr(args, "command", ""):
        ap.error("要指定子命令：stats / list / export")
    book = book_of(args.book)
    return {"stats": stats, "list": list_rows, "export": export}[args.command](book, args)


if __name__ == "__main__":
    raise SystemExit(main())
