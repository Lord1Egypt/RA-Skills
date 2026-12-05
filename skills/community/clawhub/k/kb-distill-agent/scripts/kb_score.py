#!/usr/bin/env python3
"""kb_score —— 检索结果复合打分与引用判定（零依赖）

复合分 = 40×语义相关 + 25×证据权重 + 20×时效权重 + 15×反馈权重
判定: ≥70 充分（直接引用）/ 40–69 保留（引用须带保留意见）/ <40 不足（不得引用）

输入: JSON 数组，每项字段:
  id            条目标识
  semantic      语义相关 0–1（RRF 融合后归一）
  evidence      strong | mid | pending
  timeliness    valid | superseded | expired
  adopted       采纳次数（int，可选，默认 0）
  rejected      驳回次数（int，可选，默认 0）

用法:
  python3 kb_score.py --hits hits.json
  echo '[{"id":"D-001","semantic":0.9,"evidence":"strong","timeliness":"valid"}]' | python3 kb_score.py --stdin
  python3 kb_score.py --selftest
"""
import argparse
import json
import sys

W = {"semantic": 40, "evidence": 25, "timeliness": 20, "feedback": 15}
EV = {"strong": 1.0, "mid": 0.6, "pending": 0.3}
TI = {"valid": 1.0, "superseded": 0.4, "expired": 0.2}
VERDICTS = [(70, "充分", "直接引用，标注卡片编号与时效"),
            (40, "保留", "引用须带保留意见，并建议写回补证"),
            (0, "不足", "不得引用；按未收录/待补证表述")]


def feedback_w(adopted, rejected):
    total = adopted + rejected
    return 0.5 if total == 0 else adopted / total


def score_hit(h):
    sem = min(1.0, max(0.0, float(h.get("semantic", 0))))
    ev = EV.get(h.get("evidence", "mid"), 0.6)
    ti = TI.get(h.get("timeliness", "valid"), 1.0)
    fw = feedback_w(int(h.get("adopted", 0)), int(h.get("rejected", 0)))
    total = W["semantic"] * sem + W["evidence"] * ev + W["timeliness"] * ti + W["feedback"] * fw
    verdict, action = "不足", VERDICTS[2][2]
    for floor, v, a in VERDICTS:
        if total >= floor:
            verdict, action = v, a
            break
    return {
        "id": h.get("id", "?"),
        "score": round(total, 1),
        "verdict": verdict,
        "action": action,
        "parts": {"semantic": round(sem, 2), "evidence": ev, "timeliness": ti, "feedback": round(fw, 2)},
    }


def run(hits):
    out = sorted((score_hit(h) for h in hits), key=lambda x: -x["score"])
    top = out[0] if out else None
    print(json.dumps({"results": out, "top": top}, ensure_ascii=False, indent=2))


def selftest():
    ok = True

    def check(h, want_score, want_verdict):
        nonlocal ok
        r = score_hit(h)
        good = abs(r["score"] - want_score) < 0.05 and r["verdict"] == want_verdict
        ok = ok and good
        print(f"  [{'OK' if good else 'FAIL'}] {h['id']} score={r['score']}({want_score}) verdict={r['verdict']}({want_verdict})")

    check({"id": "完美", "semantic": 1.0, "evidence": "strong", "timeliness": "valid", "adopted": 5, "rejected": 0}, 100.0, "充分")
    check({"id": "中庸", "semantic": 0.5, "evidence": "mid", "timeliness": "valid", "adopted": 0, "rejected": 0}, 42.5, "保留")
    check({"id": "差", "semantic": 0.2, "evidence": "pending", "timeliness": "expired", "adopted": 0, "rejected": 3}, 18.3, "不足")
    check({"id": "边界70", "semantic": 0.85, "evidence": "strong", "timeliness": "valid", "adopted": 1, "rejected": 1}, 74.5, "充分")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="检索结果复合打分与引用判定")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--hits", help="JSON 文件路径（数组）")
    g.add_argument("--stdin", action="store_true", help="从标准输入读 JSON 数组")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    try:
        if args.hits:
            with open(args.hits, encoding="utf-8") as fh:
                hits = json.load(fh)
        else:
            hits = json.load(sys.stdin)
    except (OSError, ValueError) as exc:
        print(f"KB-S101 输入 JSON 无效：{type(exc).__name__}", file=sys.stderr)
        return 1

    if not isinstance(hits, list) or not hits:
        print("KB-S102 需要非空 JSON 数组", file=sys.stderr)
        return 1
    run(hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
