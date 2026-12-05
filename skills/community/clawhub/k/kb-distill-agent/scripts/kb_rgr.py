#!/usr/bin/env python3
"""kb_rgr —— R-G-R 多轮产出裁决助手（零依赖）

读取多轮尝试记录，按棘轮规则给出裁决：
  严格更好（胜多于负且检查项无倒退）→ keep
  打平且新版更短                   → keep
  打平不变短                       → revert
  更差或检查项倒退                 → revert
  连续 2 轮 revert                → stop（停手，如实报状态）

输入 JSON:
{
  "attempts": [
    {"round": 1, "wins": 3, "losses": 1, "check_regressions": 0, "length": 1200},
    {"round": 2, "wins": 0, "losses": 0, "check_regressions": 0, "length": 900}
  ]
}

用法:
  python3 kb_rgr.py --attempts attempts.json
  echo '{"attempts":[...]}' | python3 kb_rgr.py --stdin
  python3 kb_rgr.py --selftest
"""
import argparse
import json
import sys


def judge(prev, cur):
    """比较 cur 相对 prev 的一轮裁决。"""
    wins, losses = cur.get("wins", 0), cur.get("losses", 0)
    regress = cur.get("check_regressions", 0)
    if regress > 0:
        return "revert", "检查项倒退"
    if losses > wins:
        return "revert", "更差（负多于胜）"
    if wins > losses:
        return "keep", "严格更好（胜多于负）"
    # 打平
    if prev is not None and cur.get("length", 0) < prev.get("length", 0):
        return "keep", "打平且更短"
    return "revert", "打平不变短（无证据不保留）"


def run(attempts):
    if not attempts:
        print("KB-R102 attempts 为空", file=sys.stderr)
        return 1
    attempts = sorted(attempts, key=lambda a: a.get("round", 0))
    verdicts, reverts = [], 0
    prev = None
    for cur in attempts:
        if prev is None:
            verdicts.append({"round": cur.get("round"), "verdict": "base", "reason": "基线轮，不裁决"})
        else:
            v, why = judge(prev, cur)
            reverts = reverts + 1 if v == "revert" else 0
            verdicts.append({"round": cur.get("round"), "verdict": v, "reason": why})
            if reverts >= 2:
                verdicts.append({"round": cur.get("round"), "verdict": "stop", "reason": "连续 2 轮回滚，停手进入验收"})
                break
        prev = cur
    final = verdicts[-1]["verdict"]
    print(json.dumps({"final": final, "verdicts": verdicts}, ensure_ascii=False, indent=2))
    return 0


def selftest():
    ok = True

    def check(attempts, want):
        nonlocal ok
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run(attempts)
        got = json.loads(buf.getvalue())["final"]
        good = got == want
        ok = ok and good
        print(f"  [{'OK' if good else 'FAIL'}] want={want} got={got} :: {attempts}")

    check([{"round": 1, "wins": 0, "losses": 0, "length": 100}], "base")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 3, "losses": 1, "length": 110}], "keep")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 0, "losses": 0, "length": 80}], "keep")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 0, "losses": 0, "length": 120}], "revert")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 1, "losses": 2, "length": 90}], "revert")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 1, "losses": 2, "length": 90},
           {"round": 3, "wins": 0, "losses": 0, "length": 120}], "stop")
    check([{"round": 1, "length": 100}, {"round": 2, "wins": 5, "losses": 0, "check_regressions": 1}], "revert")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="R-G-R 多轮产出裁决助手")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--attempts", help="JSON 文件路径")
    g.add_argument("--stdin", action="store_true", help="从标准输入读")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    try:
        if args.attempts:
            with open(args.attempts, encoding="utf-8") as fh:
                data = json.load(fh)
        else:
            data = json.load(sys.stdin)
    except (OSError, ValueError) as exc:
        print(f"KB-R101 输入 JSON 无效：{type(exc).__name__}", file=sys.stderr)
        return 1
    return run(data.get("attempts", []))


if __name__ == "__main__":
    sys.exit(main())
