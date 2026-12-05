#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""编制深度探针（intake）——开工前先定"编到什么程度"，再谈怎么编。

问题背景：
    过去无论用户要什么，都默认走"全量"：要量、要人、要资源曲线，缺量就报一堆"待补"。
    但很多需求只是"给我一套日期计划报上去"，这时候谈工程量是跑题，
    报一堆"缺量"反而让用户以为计划不能用。

两条路径（不得混着走）：
    dates      只编排日期与逻辑：里程碑、总/年/月/周/日计划、横道图、网络图。
               不要求工程量，不装识图技能，不出劳动力校核结论。
    quantity   含量编制：需要配人、报量、资源曲线、产值 → 必须有工程量。
               量的来源只有两条：① 用户给图纸，走 cad-file-reader 识图 → 契约 → quantities；
               ② 用户给商务清单/已有台账。**两条都没有就停下来问，不编数。**

用法：
    python3 intake.py --need dates
    python3 intake.py --need quantity --drawings /path/to/图纸
    python3 intake.py --ask "排个总进度计划，只要日期"          # 按需求原话判
    python3 intake.py --need quantity --install                 # 缺识图技能时自动装

输出：一段结论 + 若给了 --out 则写 intake.json 供后续脚本读。
退出码 0 = 可以开工；2 = 路径已定但缺前置（图纸/技能/清单），需用户补。
"""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

SKILLS = os.path.expanduser("~/.workbuddy/skills")

# 识图底座：cad-file-reader 负责识图，lis-skill-bus 负责把契约接给算量/计划
READER_CANDIDATES = [
    os.path.join(SKILLS, "@user_43faedd6", "cad-file-reader"),
    os.path.join(SKILLS, "cad-file-reader"),
]
BUS_CANDIDATES = [
    os.path.join(SKILLS, "@user_43faedd6", "lis-skill-bus"),
    os.path.join(SKILLS, "lis-skill-bus"),
]

KW_QTY = ("工程量", "算量", "配人", "劳动力", "资源", "报量", "结算", "产值",
          "曲线", "人材机", "成本", "资金")
KW_DATE = ("只要", "只编日期", "不含量", "不要量", "先排日期", "里程碑", "报上去", "报建设单位")


def find(paths):
    for p in paths:
        if os.path.isdir(p):
            ver = ""
            sm = os.path.join(p, "SKILL.md")
            if os.path.exists(sm):
                for line in open(sm, encoding="utf-8", errors="ignore"):
                    if line.startswith("version:"):
                        ver = line.split(":", 1)[1].strip()
                        break
            return p, ver
    return None, ""


def judge(ask):
    """从需求原话判路径。先看"明确的只要"，再看"要不要量"。"""
    s = ask or ""
    if any(k in s for k in KW_DATE):
        return "dates", f'需求里出现"只要/不含量/报上去"一类表述'
    if any(k in s for k in KW_QTY):
        return "quantity", f'需求里出现"量/人/资源/产值"一类表述'
    return None, "需求没写明要不要含量"


def scan_drawings(d):
    if not d or not os.path.isdir(d):
        return []
    out = []
    for ext in ("*.dwg", "*.DWG", "*.dxf", "*.DXF", "*.pdf", "*.PDF"):
        out.extend(glob.glob(os.path.join(d, "**", ext), recursive=True))
    return out


def main():
    ap = argparse.ArgumentParser(description="编制深度探针")
    ap.add_argument("--need", choices=["dates", "quantity"], help="显式指定编制深度")
    ap.add_argument("--ask", help="用户需求原话，用于自动判定")
    ap.add_argument("--config", help="项目配置.json（读 quantities 判断量是否齐）")
    ap.add_argument("--drawings", help="图纸目录")
    ap.add_argument("--install", action="store_true", help="缺识图技能时自动安装")
    ap.add_argument("--out", help="写 intake.json")
    args = ap.parse_args()

    mode, why = args.need, "由 --need 指定"
    if not mode:
        mode, why = judge(args.ask)
    unsure = mode is None
    if unsure:
        mode = "dates"      # 拿不准时按最轻的走，并在结论里写明"按仅日期处理，需量请说明"
        why = "需求未写明，按仅日期处理（要量请明确说）"

    res = {"mode": mode, "why": why, "unsure": unsure, "checks": [], "next": []}
    ok = True

    # 1) 配置里的量
    nq = 0
    if args.config and os.path.exists(args.config):
        cfg = json.load(open(args.config, encoding="utf-8"))
        q = cfg.get("quantities") or {}
        nq = len([k for k, v in q.items() if isinstance(v, (int, float)) and v])
        res["config"] = args.config
        res["quantities_keys"] = nq

    # 2) 图纸
    dwg = scan_drawings(args.drawings)
    res["drawings"] = {"dir": args.drawings, "count": len(dwg),
                       "sample": [os.path.basename(x) for x in dwg[:3]]}

    # 3) 识图底座
    reader, rver = find(READER_CANDIDATES)
    bus, bver = find(BUS_CANDIDATES)
    res["reader"] = {"path": reader, "version": rver}
    res["bus"] = {"path": bus, "version": bver}

    if mode == "dates":
        res["checks"].append(("编制深度", "只需日期与逻辑，不要求工程量"))
        if nq:
            res["checks"].append(("工程量", f"配置里已有 {nq} 项量，可顺带出劳动力校核（可选）"))
        res["next"] = [
            "python3 scripts/ledger.py 项目配置.json -o 任务台账 --asof <基准日>",
            "python3 scripts/export_formats.py 项目配置.json --level master -o 交付目录",
        ]
    else:
        has_q, has_d = nq >= 6, bool(dwg)
        if has_q:
            res["checks"].append(("工程量", f"配置已有 {nq} 项量"))
        if has_d:
            res["checks"].append(("图纸", f"{args.drawings} 下识别到 {len(dwg)} 个 DWG/DXF/PDF"))
        if not has_q and not has_d:
            ok = False
            res["checks"].append(("工程量", "✗ 既无量也无图纸 —— 含量编制无法开始"))
            if not reader:
                res["next"].append("先装识图技能：skillhub install cad-file-reader "
                                   "--namespace <namespace> --dir ~/.workbuddy/skills")
            res["next"].append("请提供图纸目录（DWG/DXF/PDF）或商务工程量清单，二者其一")
        elif has_d and not reader:
            ok = False
            res["checks"].append(("识图底座", "✗ 未找到 cad-file-reader"))
            res["next"].append("skillhub install cad-file-reader "
                               "--namespace <namespace> --dir ~/.workbuddy/skills")
        else:
            res["checks"].append(("识图底座", f"cad-file-reader {rver or '已装'}｜"
                                              f"lis-skill-bus {bver or '未装'}"))
            if has_d:
                res["next"] += [
                    f'bash "{reader}/scripts/cad_scan.sh" 图纸.dwg --detail-json 结构详情.json',
                    "python3 scripts/cad_qto_bridge.py 结构详情.json -o quantities.json",
                    "把 quantities 合并进 项目配置.json 后，再跑 ledger.py",
                ]
            res["next"] += ["未核定的量一律标【待补】，不得直接用于报量或结算"]

        # 自动安装
        if args.install and not reader:
            cmd = ["skillhub", "install", "cad-file-reader",
                   "--namespace", "user_43faedd6", "--dir", SKILLS]
            print("执行：" + " ".join(cmd))
            r = subprocess.run(cmd, capture_output=True, text=True)
            print((r.stdout or "") + (r.stderr or ""))
            reader, rver = find(READER_CANDIDATES)
            res["reader"] = {"path": reader, "version": rver}
            if reader:
                ok = True
                res["checks"].append(("识图底座", f"已自动安装 {rver}"))

    # 输出
    print(f"编制深度：{'仅日期（dates）' if mode == 'dates' else '含量（quantity）'}")
    print(f"判定依据：{why}")
    for k, v in res["checks"]:
        print(f"  · {k}：{v}")
    if res["next"]:
        print("下一步：")
        for i, c in enumerate(res["next"], 1):
            print(f"  {i}. {c}")
    print("结论：" + ("可以开工" if ok else "缺前置，需用户补齐后再开工"))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print(f"→ {args.out}")
    return 0 if ok else 2


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
