# -*- coding: utf-8 -*-
"""goldset_check — 行为回归基准（v5.37.0）：随包语料 × 快照逐字段对账。

定位（如实声明）：这是**行为回归基准**——固定的输入文本 + 每版应产生的
确定输出快照，用于捕获「无意识的行为漂移」（改词表/调阈值/重构时意外
改变了既有行为）。它**不是检测力基准**：语料为自写合成文本（非真实稿件、
非任何外部语料），不构成检测能力声明。

用法：
  python scripts/goldset_check.py            # 对账（电池内置；漂移=exit 1 逐项指认）
  python scripts/goldset_check.py --update   # 快照更新（故意的行为变更后：
                                             # 重新生成 → git diff 审阅 → 提交）

快照字段：score / level / lang / critical_hit / top3 类别（id+count）。
更新流程 = 负责任的行为变更：diff 审阅确认「该变的」才提交。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import hxt_core

GDIR = os.path.join(ROOT, "references", "goldset")
MANIFEST = os.path.join(GDIR, "manifest.json")


def _snapshot(text):
    r = hxt_core.scan(text, source_ext=".txt")
    cats = sorted(r.get("categories", {}).items(),
                  key=lambda kv: -(kv[1]["weight"] * kv[1]["count"]))[:3]
    return {
        "score": r["score"],
        "level": r["level"],
        "lang": r["lang"],
        "critical_hit": r.get("critical_hit", False),
        "top_categories": [{"id": k, "count": v["count"]} for k, v in cats],
    }


def main():
    update = "--update" in sys.argv[1:]
    if not os.path.isdir(GDIR):
        print("错误: 基准目录缺失（%s）" % GDIR, file=sys.stderr)
        sys.exit(2)
    cases = sorted(f for f in os.listdir(GDIR) if f.endswith(".txt"))
    if not cases:
        print("错误: 基准目录无 .txt 语料", file=sys.stderr)
        sys.exit(2)
    manifest = {}
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
    fails = []
    now = {}
    for fn in cases:
        with open(os.path.join(GDIR, fn), encoding="utf-8") as f:
            text = f.read()
        snap = _snapshot(text)
        now[fn] = snap
        want = manifest.get(fn, {}).get("snapshot")
        if want is None:
            fails.append("%s 缺快照（新语料？跑 --update 登记）" % fn)
            continue
        for k in ("score", "level", "lang", "critical_hit"):
            if snap[k] != want.get(k):
                fails.append("%s.%s: 现值 %r ≠ 快照 %r" % (fn, k, snap[k], want.get(k)))
        got_ids = [(x["id"], x["count"]) for x in snap["top_categories"]]
        want_ids = [(x["id"], x["count"]) for x in (want.get("top_categories") or [])]
        if got_ids != want_ids:
            fails.append("%s.top_categories: 现值 %s ≠ 快照 %s" % (fn, got_ids, want_ids))
    if update:
        out = {"_meta": {
            "note": "行为回归基准快照（非检测力证据）；语料=自写合成文本",
            "engine_version": hxt_core.__version__,
        }}
        for fn in cases:
            out[fn] = {"snapshot": now[fn]}
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("GOLDSET_UPDATED（%d 篇快照已写——请 git diff 审阅后提交）" % len(cases))
        return
    if "--json" in sys.argv[1:]:
        print(json.dumps({"ok": not fails, "n_cases": len(cases),
                          "violations": fails, "snapshots": now},
                         ensure_ascii=False, indent=1))
        sys.exit(1 if fails else 0)
    if fails:
        print("GOLDSET_FAIL（%d 项行为漂移）:" % len(fails))
        for x in fails:
            print("  -", x)
        print("若为故意的行为变更：python scripts/goldset_check.py --update "
              "→ git diff manifest.json 审阅 → 提交。")
        sys.exit(1)
    print("GOLDSET_OK（%d 篇行为快照逐字段一致——回归基准成立）" % len(cases))


if __name__ == "__main__":
    main()
