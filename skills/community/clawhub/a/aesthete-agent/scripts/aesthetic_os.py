#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""aesthetic_os.py — 0.50 一文裁决(Aesthetic OS)。

一条命令跑完整闸链(lint_page),把发现映射到 8 个维度,给出 0-100 分、
PASS/WARN/FAIL 裁决与可执行修复计划;`--json` 供 CI/MCP 消费。
维度权重:a11y 20 / color 20 / type 15 / layout 15 / motion 10 / perf 10 / platform 5 / i18n 5。
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, "lint_page.py")
WEIGHTS = {"a11y": 20, "color": 20, "type": 15, "layout": 15,
           "motion": 10, "perf": 10, "platform": 5, "i18n": 5}
# 顺序=先具体后泛化(平台消息里可能含 anchor/attr,不能落到 color)
DIM_MAP = [
    ("a11y", r"无障碍|a11y|alt|focus|autocomplete|onpaste|OTP|目标|scroll-padding"),
    ("motion", r"动效|reduced-motion|view-transition|starting-style|infinite"),
    ("platform", r"平台|anchor|attr\(|calc-size|masonry|base-select"),
    ("layout", r"布局|absolute|100vh|100vw|subgrid|栅格"),
    ("perf", r"性能|内联 CSS|规则数|字号档|font-display|@import|loading|contain-intrinsic"),
    ("i18n", r"i18n|标点|RTL|dir=rtl|lang"),
    ("type", r"排印|字号|CJK|字距|@font-face|metric override|break-all"),
    ("color", r"色板|渐变|黑名单|对比|剂量|私货|紫|色彩"),
]


def dim_of(msg):
    for d, pat in DIM_MAP:
        if re.search(pat, msg, re.I):
            return d
    return "other"


def parse_findings(out):
    findings = []
    for line in out.splitlines():
        m = re.match(r"\[(P[0-3])\]\s*(.+)", line)
        if m:
            findings.append({"sev": m.group(1), "dim": dim_of(m.group(2)),
                             "msg": m.group(2).strip()})
    return findings


def score(findings):
    dims = {}
    for d in WEIGHTS:
        sub = [f for f in findings if f["dim"] == d]
        p0 = sum(1 for f in sub if f["sev"] == "P0")
        p1 = sum(1 for f in sub if f["sev"] == "P1")
        p2 = sum(1 for f in sub if f["sev"] == "P2")
        dims[d] = {"score": max(0, 100 - 20 * p0 - 8 * p1 - 3 * p2),
                   "P0": p0, "P1": p1, "P2": p2}
    total = round(sum(WEIGHTS[d] * dims[d]["score"] for d in WEIGHTS) / sum(WEIGHTS.values()))
    return total, dims


def verdict_of(findings):
    if any(f["sev"] in ("P0", "P1") for f in findings):
        return "FAIL"
    if any(f["sev"] == "P2" for f in findings):
        return "WARN"
    return "PASS"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--palette", default=None, help="声明色板,逗号分隔 hex")
    ap.add_argument("--floor", type=float, default=12)
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args()
    if not os.path.exists(args.page):
        print("file not found: %s" % args.page, file=sys.stderr)
        sys.exit(2)
    cmd = [sys.executable, LINT, args.page, "--floor", str(args.floor)]
    if args.palette:
        cmd += ["--palette", args.palette]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
    findings = parse_findings(out)
    total, dims = score(findings)
    verdict = verdict_of(findings)
    sev = {s: sum(1 for f in findings if f["sev"] == s) for s in ("P0", "P1", "P2")}
    plan = sorted(findings, key=lambda f: {"P0": 0, "P1": 1, "P2": 2, "P3": 3}[f["sev"]])[:5]
    payload = {
        "schema": "aesthetic-os/1", "file": os.path.abspath(args.page),
        "verdict": verdict, "score": total, "severity": sev,
        "dimensions": dims, "findings": findings,
        "fix_plan": [{"sev": f["sev"], "dim": f["dim"], "fix": f["msg"]} for f in plan],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
    else:
        print(f"AESTHETIC OS {total}/100 {verdict} — P0={sev['P0']} P1={sev['P1']} P2={sev['P2']}")
        print("维度: " + " | ".join(f"{d} {dims[d]['score']}" for d in WEIGHTS))
        if plan:
            print("修复计划:")
            for i, f in enumerate(plan, 1):
                print(f"  {i}. [{f['sev']}][{f['dim']}] {f['msg']}")
        else:
            print("全部机械闸通过;视觉层(构图/密度/视线)仍按 showcase 标尺五镜自审。")
    sys.exit(1 if verdict == "FAIL" else 0)


if __name__ == "__main__":
    main()
