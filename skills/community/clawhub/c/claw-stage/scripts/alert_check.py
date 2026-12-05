#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预警规则回归 + 演练（不碰项目真实台账）。

为什么单独做这个：
  v7 的节点台账里，"预警"一列全是「待核实」——因为项目还没有实际完成填报。
  这不算错，但等于预警功能从来没被验证过：阈值写错了、颜色配错了，看不出来。
  本脚本做两件事：

  1) 边界回归（默认就跑）：直接喂造出来的天数给 warn_of()，核对
     0/1/10/11/29/30/31 天分别落到「按期／蓝／蓝／黄／黄／红／红」。
     这是纯函数测试，不产生任何项目数据。
  2) 演练（给出 --ledger 才跑）：把台账复制到临时目录，按固定规则注入
     假的实际日期，跑出一份带蓝黄红的台账，证明整条链路（台账→节点→预警）
     真的能出颜色。输出文件名和表内脚注一律标「演练·非项目实际数据」，
     绝不写回原台账。

用法：
  python3 alert_check.py                                    # 只跑边界回归
  python3 alert_check.py --ledger 台账.json -d /tmp/演练     # 边界 + 演练出表
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import nodes as N          # noqa: E402
import plan_engine as pe   # noqa: E402


def _row(at="完成", day="2027-06-01"):
    return {"nid": "T-01", "level": 2, "cat": "实体", "name": "测试节点",
            "building": "", "tid": "T", "date": day, "at": at,
            "lead_actual": None, "lead_need": None, "lead_basis": "",
            "clamped": False, "resp": "", "basis": "", "critical": False, "tf": 0}


def boundary():
    """阈值回归：局《项目计划工作指引（试行）》5.2，≤10 蓝、11~29 黄、≥30 红。"""
    plan = "2027-06-01"
    asof = "2027-12-31"
    cases = [
        (-5, "按期完成", ""), (0, "按期完成", ""),
        (1, "逾期", "蓝色"), (10, "逾期", "蓝色"),
        (11, "逾期", "黄色"), (29, "逾期", "黄色"),
        (30, "逾期", "红色"), (31, "逾期", "红色"), (120, "逾期", "红色"),
    ]
    bad = []
    for late, want_st, want_wn in cases:
        actual = (datetime.strptime(plan, "%Y-%m-%d").date() + timedelta(days=late)).isoformat()
        st, wn, _ = N.warn_of(_row(), asof, (None, actual))
        if (st, wn) != (want_st, want_wn):
            bad.append(f"逾期 {late:>4} 天 → 期望 {want_st}/{want_wn or '—'}，实得 {st}/{wn or '—'}")
    # 未填报：已过期必须「待核实」，未到期必须「未到期」，都不能编预警
    st, wn, _ = N.warn_of(_row(), asof, None)
    if (st, wn) != ("待核实", "待定"):
        bad.append(f"未填报且已过期 → 期望 待核实/待定，实得 {st}/{wn}")
    st, wn, _ = N.warn_of(_row(day="2028-06-01"), "2027-12-31", None)
    if (st, wn) != ("未到期", ""):
        bad.append(f"未填报但未到期 → 期望 未到期/空，实得 {st}/{wn}")
    # 开始型节点用实际开始日判
    st, wn, _ = N.warn_of(_row(at="开始"), asof, ("2027-06-12", None))
    if (st, wn, _) != ("逾期", "黄色", 11):
        bad.append(f"开始型晚 11 天 → 期望 逾期/黄色/11，实得 {st}/{wn}/{_}")
    return bad


def demo(cfg, ledger, outdir, asof):
    """把台账复制到临时目录，注入演练用实际值，出一份带颜色的台账。

    注入规则（固定、可复现）：按台账行序，每 4 条一组轮流给
    完成日 = 计划完成 + [0, 6, 18, 35] 天 → 按期 / 蓝 / 黄 / 红各占一档。
    只改副本，原台账一个字节都不动。
    """
    rows = json.load(open(ledger, encoding="utf-8"))
    if not rows:
        return None, ["台账为空，无法演练"]
    lags = [0, 6, 18, 35]
    actual = {}
    for i, r in enumerate(rows):
        pe_ = r.get("pe") or r.get("ps")
        if not pe_:
            continue
        d = datetime.strptime(pe_[:10], "%Y-%m-%d").date() + timedelta(days=lags[i % 4])
        actual[r.get("tid") or r.get("id")] = (r.get("ps"), d.isoformat())

    tasks, cal, tc, tp, issues, nrows = pe.prepare(cfg)
    from openpyxl import Workbook, load_workbook
    wb = Workbook()
    wb.remove(wb.active)
    N.write_sheet(wb, cfg, nrows, asof,
                  title="三级节点预警台账（演练·非项目实际数据）",
                  actual=actual,
                  ledger_note=f"演练注入：{os.path.basename(ledger)} 副本，按 0/6/18/35 天四档轮流注入假实际值")
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, "三级节点台账-演练-非项目实际数据.xlsx")
    wb.save(p)

    # 回读核对：颜色真进到单元格里了吗
    bad = []
    wb2 = load_workbook(p)
    ws = wb2[wb2.sheetnames[0]]
    hdr = [ws.cell(3, c).value for c in range(1, 20)]
    if hdr[12] != "预警":
        bad.append(f"第 13 列不是「预警」，实为 {hdr[12]}")
    cnt = {}
    for r in range(4, ws.max_row + 1):
        v = ws.cell(r, 13).value
        if v in ("蓝色", "黄色", "红色"):
            cnt[v] = cnt.get(v, 0) + 1
            fill = ws.cell(r, 13).fill.start_color.rgb
            want = {"蓝色": "00DDEBF7", "黄色": "00FFF2CC", "红色": "00FFC7CE"}[v]
            if str(fill) not in (want, want[2:]):
                bad.append(f"第 {r} 行预警「{v}」底色 {fill}，应为 {want}")
    for k in ("蓝色", "黄色", "红色"):
        if not cnt.get(k):
            bad.append(f"演练后未出现「{k}」预警，阈值或注入有问题")
    return p, bad + [f"{k} {v} 条" for k, v in sorted(cnt.items())]


def main():
    ap = argparse.ArgumentParser(description="预警规则回归与演练")
    ap.add_argument("--config", default=os.path.join(HERE, "..", "assets", "project-config-template.json"))
    ap.add_argument("--ledger", default=None, help="任务台账 json（演练用，只读副本）")
    ap.add_argument("--asof", default="2027-12-01")
    ap.add_argument("-d", "--dir", default=tempfile.mkdtemp(prefix="alert_demo_"))
    a = ap.parse_args()

    bad = boundary()
    print(f"边界回归：{9 - len([b for b in bad if b.startswith('逾期')])}/9 "
          f"{'PASS' if not any(b.startswith('逾期') for b in bad) else 'FAIL'}")
    if bad:
        for x in bad:
            print("  ✗ " + x)
        print("边界回归未通过，先修规则再谈演练。")
        return 1

    if a.ledger:
        cfg = json.load(open(a.config, encoding="utf-8"))
        p, msgs = demo(cfg, a.ledger, a.dir, a.asof)
        if p is None:
            print("演练失败：" + "；".join(msgs))
            return 1
        hard = [m for m in msgs if m.startswith("第")]
        print("演练出表：" + p)
        print("  预警分布：" + "、".join(m for m in msgs if not m.startswith("第")))
        if hard:
            for x in hard:
                print("  ✗ " + x)
            return 1
        print("  ✓ 蓝黄红三档均能触发，底色写进单元格（回读核对）")
    print("全部通过")
    return 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
