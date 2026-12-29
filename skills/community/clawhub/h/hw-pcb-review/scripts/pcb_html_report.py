#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCB 自查清单离线 HTML 证据报告生成器（借鉴「规则编号 + 证据定位 + HTML 报告」形态，纯标准库自实现，零外部代码）。

数据来自 pcb_check.py 的清单条目与存档状态（--store 指定存档目录，--board 指定板名，遵守 A6 显式目标）。
可选 --evidence JSON 为每条规则补充 evidence 位置/实测值/资料出处；未提供的字段如实显示「待补充证据定位/待补实测值」，绝不编造。
不带 --out 时只输出 JSON 摘要（风险标签 Read-Only / Headless，不建任何目录）；带 --out 时写 HTML 并 A1 回读校验。
"""
from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcb_check as PC  # noqa: E402

RESULT_LABELS = {
    "pass": "已核符合（自勾）",
    "fail": "疑似不符/未通过",
    "na": "不适用（板型裁剪）",
    "": "未核查",
}

LIMITS = [
    "本报告把规则编号、核查勾选状态与证据定位逐行列出，不给出「整板通过/可以投产」的笼统结论；pass 只是自查勾选结果，不等于 DRC 或实验室测量认证。",
    "证据位置与实测数值来自调用方提供的 --evidence 或勾选备注；未提供的项明确标『待补充证据定位/待补实测值』，本工具不编造位置与测量值。",
    "HTML 全部经 html.escape 转义生成静态文件，无外部脚本/字体/CDN 依赖，可离线打开与归档。",
]


def _safe_board_name(board: str) -> str:
    b = str(board or "").strip()
    if not b or b in (".", "..") or re.search(r'[\\/:*?"<>|]', b):
        raise ValueError("board 名称非法（不能为空、含路径分隔符或特殊字符，防路径穿越）")
    return b


def build_rows(board: str, store: str | None = None, evidence: dict | None = None) -> dict:
    b = _safe_board_name(board)
    items = PC.load_items()
    state_file = None
    state = {}
    if store:
        state_file = os.path.join(os.path.abspath(store), b + ".json")
        if os.path.isfile(state_file):
            state = json.load(io.open(state_file, encoding="utf-8"))
    evidence = evidence or {}
    rows = []
    counts = {"total": len(items), "pass": 0, "fail": 0, "na": 0, "unchecked": 0}
    for it in items:
        rec = state.get(it["id"], {}) if isinstance(state.get(it["id"]), dict) else {}
        res = rec.get("result", "")
        counts[res if res in ("pass", "fail", "na") else "unchecked"] += 1
        ev = evidence.get(it["id"]) if isinstance(evidence.get(it["id"]), dict) else {}
        loc = str(ev.get("location") or rec.get("location") or "").strip()
        meas = str(ev.get("measured") or "").strip()
        note = str(ev.get("note") or rec.get("note") or "").strip()
        missing = []
        if not loc and res in ("fail", "pass"):
            loc_disp = "待补充证据定位（未给坐标/层/网络位置）"
            missing.append("证据定位")
        elif loc:
            loc_disp = loc
        else:
            loc_disp = "待补充证据定位"
        if res == "fail" and not meas:
            missing.append("实测/比对数值")
        basis = it.get("story") or it.get("content")
        rows.append({
            "ruleId": it["id"],
            "category": it.get("cat", ""),
            "severity": it.get("sev", ""),
            "content": it.get("content", ""),
            "resultCode": res or "unchecked",
            "resultLabel": RESULT_LABELS.get(res, "未核查"),
            "evidenceLocation": loc_disp,
            "measured": meas or ("待补实测/比对数值" if res == "fail" else "—"),
            "note": note or "—",
            "basis": basis,
            "evidenceMissing": missing,
        })
    return {
        "board": b, "counts": counts, "rows": rows,
        "conclusionDiscipline": "本报告只列规则编号、证据位置、核查勾选状态与依据，不给出整板通过/投产签核结论。",
        "riskLabel": "Read-Only / Headless",
        "limitations": list(LIMITS),
    }


def render_html(data: dict, only_issues: bool = False) -> str:
    c = data["counts"]
    esc = html.escape
    rows_html = []
    shown = 0
    for r in data["rows"]:
        if only_issues and r["resultCode"] not in ("fail", "unchecked"):
            continue
        shown += 1
        sev_cls = "fail" if r["resultCode"] == "fail" else ("warn" if r["resultCode"] == "unchecked" else "ok")
        miss_txt = ("、".join(r["evidenceMissing"])) if r["evidenceMissing"] else "无"
        rows_html.append(
            "<tr class='%s'><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td>"
            "<td><span class='badge %s'>%s</span></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                sev_cls, esc(r["ruleId"]), esc(r["category"]), esc(r["severity"]), esc(r["content"]),
                sev_cls, esc(r["resultLabel"]), esc(r["evidenceLocation"]), esc(r["measured"]), esc(r["note"]),
                esc(r["basis"] + ("｜待补：" + miss_txt if r["evidenceMissing"] else "")),
            )
        )
    html_doc = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<title>PCB 自查证据报告 - __BOARD__</title>
<style>
body{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:20px;color:#111;line-height:1.5}
h1{font-size:20px;margin-bottom:8px}.summary{background:#f5f7fa;border:1px solid #d0d7de;padding:12px;border-radius:6px;margin-bottom:12px}
.discipline{color:#8a1c1c;font-weight:600;margin-top:6px}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #d0d7de;padding:6px 8px;vertical-align:top;text-align:left}
th{background:#eef2f6}tr.fail td{background:#fff5f5}tr.warn td{background:#fffdf0}
.badge{padding:2px 6px;border-radius:4px;font-size:12px}.badge.fail{background:#ffe3e3;color:#9c1c1c}.badge.warn{background:#fff3cd;color:#7a5200}.badge.ok{background:#e6f4ea;color:#17603a}
</style>
</head>
<body>
<h1>PCB 自查证据报告（板名：__BOARD__）</h1>
<div class="summary">
总项 __TOTAL__ ｜ 已核符合 __PASS__ ｜ 疑似不符 __FAIL__ ｜ 未核查 __UNCHECKED__ ｜ 不适用 __NA__<br/>
当前视图显示 __SHOWN__ 行（only_issues=__ONLY__）。
<div class="discipline">__DISCIPLINE__</div>
</div>
<table>
<thead><tr><th>规则编号</th><th>类别</th><th>级别</th><th>检查内容</th><th>核查状态</th><th>证据定位</th><th>实测/比对值</th><th>备注</th><th>依据与待补项</th></tr></thead>
<tbody>
__ROWS__
</tbody>
</table>
</body>
</html>
"""
    return (html_doc.replace("__BOARD__", esc(data["board"])).replace("__TOTAL__", str(c["total"]))
            .replace("__PASS__", str(c["pass"])).replace("__FAIL__", str(c["fail"]))
            .replace("__UNCHECKED__", str(c["unchecked"])).replace("__NA__", str(c["na"]))
            .replace("__SHOWN__", str(shown)).replace("__ONLY__", "true" if only_issues else "false")
            .replace("__DISCIPLINE__", esc(data["conclusionDiscipline"])).replace("__ROWS__", "\n".join(rows_html)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="PCB 自查离线 HTML 证据报告生成（规则编号+证据定位+依据）")
    ap.add_argument("--board", default=None, help="板名（与 pcb_check.py --board 一致；A6 显式目标必填）")
    ap.add_argument("--store", default=None, help="pcb_check 存档目录（默认环境变量 PCB_CHECK_STORE 或只按空进度处理，不自动建目录）")
    ap.add_argument("--evidence", default=None, help="可选证据 JSON：{\"K1\": {\"location\": \"U1旁 L3 层\", \"measured\": \"...\", \"note\": \"...\"}}")
    ap.add_argument("--out", default=None, help="输出 HTML 路径；不给则只输出 JSON 摘要（纯只读）")
    ap.add_argument("--only-issues", action="store_true", help="HTML 只显示疑似不符与未核查行（顶部计数仍显示全量未覆盖数）")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        import tempfile
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None) as td:
            d = build_rows("selftest板", store=td, evidence={"K1": {"location": "R12旁", "measured": "0.8mm"}})
            assert d["counts"]["total"] >= 80 and d["counts"]["unchecked"] == d["counts"]["total"]
            h = render_html(d)
            assert "K1" in h and "不给出整板通过" in h and "待补充证据定位" in h
        print("selftest OK (pcb_html_report)")
        return 0
    if not args.board:
        ap.print_help()
        return 2
    try:
        store = args.store or os.environ.get("PCB_CHECK_STORE") or None
        ev = json.load(io.open(args.evidence, encoding="utf-8-sig")) if args.evidence else None
        data = build_rows(args.board, store=store, evidence=ev)
        out_p = args.out
        if out_p:
            html_txt = render_html(data, only_issues=args.only_issues)
            io.open(out_p, "w", encoding="utf-8", newline="\n").write(html_txt)
            rb = io.open(out_p, encoding="utf-8").read()
            assert "规则编号" in rb and data["board"] in rb, "A1 回读 HTML 关键内容缺失"
            data["writtenFile"] = out_p
            data["htmlBytes"] = len(html_txt.encode("utf-8"))
            data["readBackVerified"] = True
            data["riskLabel"] = "Local-File-Write"
        print(json.dumps({k: data[k] for k in ("board", "counts", "conclusionDiscipline", "riskLabel", "limitations") if k in data} | ({"writtenFile": data["writtenFile"], "readBackVerified": True} if "writtenFile" in data else {}),
                         ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
