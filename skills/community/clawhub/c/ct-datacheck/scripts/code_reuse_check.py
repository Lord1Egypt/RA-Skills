#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-datacheck · code_reuse_check.py
IMP-1209-03 · 已验证公共程序优先复用检查（重复造轮子检测）

规则：
1. 同一函数名在多个文件中重复实现 → 判为重复实现；
2. 函数体与「已验证公共模块」中的同名函数高度相似但未 import 该模块 → 判为未复用重写；
3. 输出 reuse_rate（复用率）与待合并清单，供人工决策。
纯标准库、零联网。
"""
import argparse
import json
import re
import sys

VERIFIED_HINTS = ("ct_base.scripts", "ct_base_scripts", "ct-base/scripts")
SIM_THRESHOLD = 0.8


def _norm(body):
    return re.sub(r"\s+", "", (body or "").lower())


def _grams(s, n=3):
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))} or {s}


def _similar(a, b):
    ga, gb = _grams(_norm(a)), _grams(_norm(b))
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / len(ga | gb)


def check(payload):
    issues = []
    files = payload.get("files") or []
    verified = payload.get("verified") or {}  # {fn_name: body}

    # 1) 同名函数跨文件重复
    by_fn = {}
    for f in files:
        for fn in f.get("functions") or []:
            name = fn.get("name") if isinstance(fn, dict) else fn
            body = fn.get("body", "") if isinstance(fn, dict) else ""
            by_fn.setdefault(name, []).append((f.get("path", "?"), body))

    dup = []
    for name, impls in by_fn.items():
        paths = sorted({p for p, _ in impls})
        if len(paths) > 1:
            dup.append({"function": name, "paths": paths})
            issues.append("duplicate_implementation:%s:%s" % (name, ",".join(paths)))

    # 2) 与已验证公共模块相似但未引用
    not_reused = []
    for f in files:
        imports = " ".join(f.get("imports") or [])
        for fn in f.get("functions") or []:
            if not isinstance(fn, dict):
                continue
            name, body = fn.get("name"), fn.get("body", "")
            ref = verified.get(name)
            if ref and _similar(body, ref) >= SIM_THRESHOLD:
                if not any(h in imports for h in VERIFIED_HINTS):
                    not_reused.append({"path": f.get("path"), "function": name,
                                       "similarity": round(_similar(body, ref), 3)})
                    issues.append("reinvent_without_reuse:%s:%s" % (f.get("path"), name))

    total = sum(len(f.get("functions") or []) for f in files)
    reused = total - sum(len(x) for x in [not_reused]) if total else 0
    reuse_rate = round(reused / total, 4) if total else 0.0

    return {"ok": not issues, "duplicates": dup, "not_reused": not_reused,
            "reuse_rate": reuse_rate, "total_functions": total, "issues": issues}


SELFTEST = [
    ({"files": [{"path": "a.py", "functions": [{"name": "f", "body": "x = 1"}]},
                {"path": "b.py", "functions": [{"name": "f", "body": "x = 2"}]}]},
     lambda r: "duplicate_implementation:f:a.py,b.py" in r["issues"]),
    ({"verified": {"calc": "def calc(a,b): return a+b"},
      "files": [{"path": "c.py", "imports": ["os"],
                 "functions": [{"name": "calc", "body": "def calc(a, b): return a + b"}]}]},
     lambda r: any(x.startswith("reinvent_without_reuse:c.py:calc") for x in r["issues"])),
    ({"verified": {"calc": "def calc(a,b): return a+b"},
      "files": [{"path": "d.py", "imports": ["from ct_base.scripts.calc import calc"],
                 "functions": [{"name": "calc", "body": "def calc(a, b): return a + b"}]}]},
     lambda r: r["ok"]),
]


def _self_test():
    for i, (payload, fn) in enumerate(SELFTEST, 1):
        r = check(payload)
        if not fn(r):
            print("SELFTEST FAIL case %d: %s" % (i, json.dumps(r, ensure_ascii=False)[:220]))
            return 1
    print("SELFTEST OK")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if not a.input:
        ap.error("--input 必填（或 --self-test）")
    with open(a.input, encoding="utf-8") as f:
        payload = json.load(f)
    r = check(payload)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())