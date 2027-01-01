# -*- coding: utf-8 -*-
"""behavior_probe — 行为/心理测量信号分离证据探针（v7.3.0，诚实纪律）。

定位：不对任何信号「先设阈值再找证据」。本脚本对随包校准语料
（references/calib_corpus/ human_* vs ai_*）实测句长 burstiness 与
TTR 分布，给出可复核的分离判据与结论：
  - SEPARATED：两组区间无重叠且边际 ≥0.10、每组 ≥3 样本 → 可作为后续
    阈值设计的候选证据（仍需单独提案）。
  - NO_SEPARATION：重叠或样本不足 → 明确「不设判据」，仅信息层透出。

诚实口径：随包语料为自写合成演示文本，非检测力基准；本探针是
「拒绝虚构分离」的纪律闸，不是模型归属或 AI 检测能力声明。
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import hxt_core

GDIR = os.path.join(ROOT, "references", "calib_corpus")


def probe(corpus_dir=GDIR):
    rows = []
    for fn in sorted(os.listdir(corpus_dir)):
        if not fn.endswith(".txt"):
            continue
        text = open(os.path.join(corpus_dir, fn), encoding="utf-8").read()
        sents = [s for s in hxt_core.split_sentences(text) if len(s.strip()) >= 2]
        lens = [len(s) for s in sents]
        cv = None
        if len(lens) >= 5:
            mean = sum(lens) / len(lens)
            var = sum((x - mean) ** 2 for x in lens) / len(lens)
            cv = round((var ** 0.5) / mean, 3) if mean else None
        r = hxt_core.scan(text, source_ext=".txt")
        st = r.get("stats") or {}
        rows.append({"file": fn,
                     "group": "human" if fn.startswith("human") else "ai",
                     "n_sent": len(sents), "burstiness_cv": cv,
                     "band_conc": st.get("band_conc"),
                     "ttr_range": st.get("ttr_range")})
    return rows


def verdict(rows, key="burstiness_cv", margin=0.10):
    hu = [r[key] for r in rows if r["group"] == "human" and r.get(key) is not None]
    ai = [r[key] for r in rows if r["group"] == "ai" and r.get(key) is not None]
    if len(hu) < 3 or len(ai) < 3:
        return {"signal": key, "verdict": "NO_SEPARATION",
                "reason": "分组有效样本不足（human=%d / ai=%d，各需 ≥3）" % (len(hu), len(ai)),
                "human": hu, "ai": ai}
    lo_h, hi_h, lo_a, hi_a = min(hu), max(hu), min(ai), max(ai)
    sep = ((lo_a - hi_h) >= margin) or ((lo_h - hi_a) >= margin)
    return {"signal": key,
            "verdict": "SEPARATED" if sep else "NO_SEPARATION",
            "reason": ("区间无重叠且边际 ≥%.2f" % margin) if sep else "两组区间重叠或边际不足 %.2f" % margin,
            "human": hu, "ai": ai}


def main():
    rows = probe()
    out = {"corpus": "references/calib_corpus（自写合成演示文本，非检测力基准）",
           "signals": [verdict(rows, k) for k in ("burstiness_cv", "band_conc", "ttr_range")],
           "honest_note": "NO_SEPARATION=明确不设判据；SEPARATED 仅作阈值候选证据，仍需独立提案"}
    if "--json" in sys.argv[1:]:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("行为/心理测量信号分离证据探针（随包合成语料）")
        for s in out["signals"]:
            print("  %-16s %-14s human=%s ai=%s | %s"
                  % (s["signal"], s["verdict"], s["human"], s["ai"], s["reason"]))
        print("  " + out["honest_note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
