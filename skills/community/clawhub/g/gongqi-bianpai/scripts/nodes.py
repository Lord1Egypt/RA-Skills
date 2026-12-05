#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""三级节点清单：把"节点"从工作里抽出来，单独成台账。

为什么要单独一层：
  施工管理手册 2024 版《施工管理手册》3.4.3.1 要求总/年/月计划都要"体现一、二、三级
  节点"，3.4.3.2 又给了分级标准并明确要建"三级节点预警台账"。节点是一件事完成的
  那个时点（封顶、验收、移交），跟"某层砌体干了 6 天"不是一回事。若把节点混在
  工作里靠人工挑，级别和时间必然各表一套。

本模块的三条硬规矩：
  1. 节点日期只能由锚定工作的 CPM 结果取（at=start 取 ES，at=finish 取 EF），
     不另行加减天数——否则台账与计划必然对不上；
  2. 级别只来自本清单，不再由 WBS 层级或人工猜；
  3. 锚不上的节点必须报错，不许静默跳过。

用法：
  python3 nodes.py 项目配置.json -o 节点台账 --asof 2027-12-01
  python3 nodes.py 项目配置.json --check          # 只做覆盖性自检
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "assets", "nodes-residential.json")

TBD = "【待补充】"
LEVEL_TXT = {0: "", 1: "一级", 2: "二级", 3: "三级"}


# ---------------------------------------------------------------- 读取
def load(path=None):
    """读节点清单。两种写法都收：{"nodes":[…] } 或直接 […]。

    用户手写的清单常常就是一个数组，没有外层包装——不该因为这个报
    "list indices must be integers"。
    """
    with open(path or DEFAULT, encoding="utf-8") as f:
        doc = json.load(f)
    nodes = doc.get("nodes") if isinstance(doc, dict) else doc
    if not isinstance(nodes, list):
        raise ValueError("节点清单应为数组，或 {\"nodes\": [...]}。"
                         "每个节点至少要有 nid / name / task")
    for i, n in enumerate(nodes, 1):
        if not isinstance(n, dict) or not n.get("task"):
            raise ValueError(f"节点清单第 {i} 项缺 task（锚定哪条工作），"
                             f"如 {{\"nid\":\"N1-01\",\"name\":\"主体封顶\",\"task\":\"E04\"}}")
        n.setdefault("nid", f"N{i}")
        n.setdefault("level", 1)
        n.setdefault("at", "finish")
        # 手写清单一般不会填"计划分类"这类台账列，给个可读的默认值，
        # 不让 KeyError 顶到用户面前（cli 会把它翻成"配置里缺少必填项：cat"）
        n.setdefault("cat", "工程")
    return nodes


# ---------------------------------------------------------------- 展开
def _d(v):
    if v is None:
        return None
    if isinstance(v, str):
        return datetime.strptime(v[:10], "%Y-%m-%d").date()
    if isinstance(v, datetime):
        return v.date()
    return v


def _out_date(tasks, cal):
    """施工图设计完成日——任何"提前"类节点都不可能早于这一天。"""
    ds = [t for t in tasks if t.get("tpl_id") == "D01"]
    if not ds:
        return None
    return cal.date(max(t["ef"] - 1e-9 for t in ds))


def expand(nodes, tasks, cal):
    """把节点清单落到具体工作实例上。

    返回 (rows, issues)：
      rows   —— 每个节点一行，tid 精确到楼层实例（如 E04_1@F26）；
      issues —— 锚不上、或锚上了但没日期的节点，逐条报出。

    at 的四种取值（date 的来历必须说清，否则台账与计划会各算一套）：
      start  锚定工作最早开始日（ES）
      finish 锚定工作最晚完成日（EF）
      before 锚定工作最早开始日 − offset 日历天（采购、深化、分户验收这类"提前量"）
      after  锚定工作最晚完成日 + offset 日历天（拆除、清理这类"收尾量"）
    提前期一律按日历天算，不用工作日：供应商排产不看工地歇不歇工。
    """
    rows, issues = [], []
    by_tpl = {}
    for t in tasks:
        by_tpl.setdefault(t.get("tpl_id") or t["id"].split("@F")[0], []).append(t)
    out_day = _out_date(tasks, cal)

    for n in nodes:
        cand = by_tpl.get(n["task"], [])
        if not cand:
            issues.append(f"{n['nid']} {n['name']}：模板里没有工作 {n['task']}")
            continue
        per = n.get("per", "project")
        groups = {}
        if per == "building":
            for t in cand:
                if t.get("building"):
                    groups.setdefault(t["building"], []).append(t)
            if not groups:                      # 单栋项目没有 building 名，退回项目级
                groups[""] = cand
        else:
            groups[""] = cand

        for bname, items in groups.items():
            at = n.get("at", "finish")
            off = int(n.get("offset") or 0)
            need = int(n.get("min_lead") or 0)
            clamped = False
            if at in ("start", "before"):
                hit = min(items, key=lambda x: (x["es"], x["id"]))
                day = cal.date(hit["es"])
            else:
                hit = max(items, key=lambda x: (x["ef"], x["id"]))
                day = cal.date(max(hit["ef"] - 1e-9, hit["es"]))

            lead_actual = None
            if at in ("before", "after"):
                assert off != 0, f"{n['nid']}：at={at} 必须给 offset"
                base = day
                day = base + timedelta(days=off)
                # 提前类节点不得早于施工图出图：图纸没出来，深化与订货无从谈起
                if at == "before" and out_day and day < out_day:
                    day = out_day
                    clamped = True
                lead_actual = (base - day).days if at == "before" else (day - base).days
                if need and lead_actual < need:
                    issues.append(
                        f"{n['nid']} {n['name']}：实际提前期 {lead_actual} 天，"
                        f"短于所需 {need} 天"
                        + ("（受施工图出图日约束）" if clamped else "（锚定工作已排定，须前移该工作）"))
            rows.append({
                "nid": n["nid"],
                "level": int(n["level"]),
                "cat": n["cat"],
                "name": n["name"].replace("{b}", (bname + " ") if bname else ""),
                "building": bname,
                "tid": hit["id"],
                "date": day.isoformat() if day else None,
                "at": {"start": "开始", "finish": "完成",
                       "before": "提前量", "after": "收尾量"}[at],
                "offset": off,
                "lead_actual": lead_actual,
                "lead_need": need or None,
                "lead_basis": n.get("lead_basis", ""),
                "clamped": clamped,
                "resp": n.get("resp", ""),
                "basis": n.get("basis", ""),
                "critical": bool(hit.get("critical")),
                "tf": hit.get("tf"),
                "anchor_s": cal.date(hit["es"]).isoformat(),
                "anchor_e": cal.date(max(hit["ef"] - 1e-9, hit["es"])).isoformat(),
            })
    rows.sort(key=lambda r: (r["level"], r["date"] or "9999", r["nid"]))
    return rows, issues


# ---------------------------------------------------------------- 级别回写
def apply_levels(tasks, rows):
    """把节点级别回写到承载它的那一条工作上（只回写到锚定的实例）。

    普通分项、非节点工作 level 置 0（表里留空）——手册的"节点"是事件，
    不是每道工序都能叫节点，全都标级别等于没分级。
    """
    for t in tasks:
        t["level"] = 0
        t["nodes"] = []
    by = {r["tid"]: r for r in rows}
    for t in tasks:
        r = by.get(t["id"])
        if r:
            t["level"] = r["level"]
            t["nodes"] = [r["nid"]]
    # 同一工作挂了多个节点（如电梯完成既是实体节点又是移交节点），取最高级别
    for r in rows:
        for t in tasks:
            if t["id"] == r["tid"] and r["level"] < (t["level"] or 99):
                t["level"] = r["level"]
    return tasks


# ---------------------------------------------------------------- 自检
CORE_L1 = {
    "设计": 1, "招采": 1, "实体": 5, "验收": 3, "移交": 1,
}


def check(rows, issues, tasks):
    """按手册 3.4.3.2 核对节点清单是否"齐全、分级正确、时间同源"。"""
    out = list(issues)

    # 1) 五类 + 移交 全覆盖
    cats = {}
    for r in rows:
        cats.setdefault(r["cat"], set()).add(r["level"])
    for c in ("设计", "招采", "施工准备", "实体", "验收", "移交"):
        if c not in cats:
            out.append(f"缺类：{c} 类节点一个都没有（总计划不合格）")

    # 2) 一级节点覆盖面：设计/招采/实体/验收/移交 各有若干
    for c, need in CORE_L1.items():
        n1 = sum(1 for r in rows if r["cat"] == c and r["level"] == 1)
        if n1 < need:
            out.append(f"一级{c}类节点 {n1} 个，少于应有的 {need} 个")

    # 3) 三级节点至少覆盖"关键工序/深化设计/移交"三类
    n3 = {r["name"] for r in rows if r["level"] == 3}
    if len(n3) < 12:
        out.append(f"三级节点仅 {len(n3)} 个，手册要求覆盖关键工序控制点、深化设计、机房移交、"
                   f"机械安拆、分户验收等，少于 12 个视为覆盖不全")
    for kw, tip in (("深化", "深化设计"), ("移交", "机房/结构移交"), ("拆除", "机械安拆")):
        if not any(kw in x for x in n3):
            out.append(f"三级节点缺「{tip}」类（应含“{kw}”字样节点）")

    # 4) 时间同源：节点日期必须与锚定工作对得上
    #    start/finish 型必须落在工作区间内；before 型必须早于开工日；
    #    after 型必须晚于完成日。偏移量由 offset 决定，逐条核，不允许"差不多"。
    by_id = {t["id"]: t for t in tasks}
    for r in rows:
        t = by_id.get(r["tid"])
        if not t:
            out.append(f"{r['nid']} 锚定的工作 {r['tid']} 不在任务表里")
            continue
        if r["date"] is None:
            out.append(f"{r['nid']} {r['name']}：锚定工作无日期")
            continue
        lo, hi = _d(t.get("s")), _d(t.get("e"))
        if r["at"] in ("开始", "完成") and lo and hi:
            if not (lo.isoformat() <= r["date"] <= hi.isoformat()):
                out.append(f"{r['nid']} {r['name']}：节点日 {r['date']} 不在工作区间 {lo}~{hi}")
        elif r["at"] == "提前量":
            want = (_d(r["anchor_s"]) + timedelta(days=r["offset"])).isoformat()
            if r["date"] != want and not r["clamped"]:
                out.append(f"{r['nid']} {r['name']}：提前量应为 {want}，实为 {r['date']}")
            if r["date"] > r["anchor_s"]:
                out.append(f"{r['nid']} {r['name']}：提前类节点 {r['date']} 晚于锚定工作开始 {r['anchor_s']}")
        elif r["at"] == "收尾量":
            want = (_d(r["anchor_e"]) + timedelta(days=r["offset"])).isoformat()
            if r["date"] != want:
                out.append(f"{r['nid']} {r['name']}：收尾量应为 {want}，实为 {r['date']}")

    # 5) 级别唯一性：同名节点不得同时出现在两个级别
    seen = {}
    for r in rows:
        key = r["name"].replace(r["building"] + " ", "") if r["building"] else r["name"]
        if key in seen and seen[key] != r["level"]:
            out.append(f"节点「{key}」同时被定为 {LEVEL_TXT[seen[key]]} 和 {LEVEL_TXT[r['level']]} 级")
        seen[key] = r["level"]
    return out


# ---------------------------------------------------------------- 预警
BLUE, YELLOW, RED = 10, 29, 30          # 国内项目：≤10 蓝、11~29 黄、≥30 红


def warn_of(row, asof, actual=None):
    """按局《项目计划工作指引（试行）》5.2 给预警：≤10 天蓝、11~29 黄、≥30 红。

    actual = (实际开始日, 实际完成日)，来自任务台账的 as_/ae（由 rolling.py --fill
    回填）。没有实际值就只给"待核实"——预警必须建立在真实填报上，
    拿计划日期倒推一个红黄蓝出来，等于伪造进度。

    返回 (状态, 预警, 逾期天数)。
    """
    if not asof or not row.get("date"):
        return "", "", None
    a_s, a_e = (actual or (None, None))
    real = a_e if row["at"] != "开始" else a_s
    # 提前量/收尾量这类节点，用同一条工作的实际值判断先后
    plan = _d(row["date"])
    dd = (_d(asof) - plan).days

    if real:
        late = (_d(real) - plan).days
        if late <= 0:
            return ("按期完成" if row["at"] != "开始" else "按期开工"), "", 0
        return ("逾期", "蓝色" if late <= BLUE else ("黄色" if late <= YELLOW else "红色"), late)
    if dd <= 0:
        return "未到期", "", None
    return "待核实", "待定", dd


def load_actual(path):
    """从任务台账 json 读实际值：{任务编号: (实际开始, 实际完成)}。"""
    if not path:
        return {}, ""
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    out = {}
    for r in rows:
        tid = r.get("tid") or r.get("id")
        if tid:
            out[tid] = (r.get("as_") or r.get("as") or None,
                        r.get("ae") or r.get("ae_") or None)
    filled = sum(1 for v in out.values() if any(v))
    return out, f"{os.path.basename(path)}（{len(out)} 条任务，其中 {filled} 条有实际填报）"


# ---------------------------------------------------------------- 写表
def write_sheet(wb, cfg, rows, asof, title="三级节点预警台账", actual=None, ledger_note=""):
    import plan_engine as pe                      # 延迟导入：本模块被 plan_engine 反向引用
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="B4B4B4")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    head = ["序号", "节点编号", "节点级别", "计划分类", "节点名称", "所属楼栋",
            "对应任务编号", "节点日期", "性质", "提前期(实际/所需)", "基准日",
            "状态", "预警", "责任岗位", "关键线路", "总时差", "分级依据（手册条款）",
            "提前期依据", "销项"]
    width = [5, 10, 8, 9, 40, 10, 15, 11, 9, 13, 11, 10, 8, 11, 8, 7, 40, 34, 8]

    ws = wb.create_sheet(title)
    for i, (h, w) in enumerate(zip(head, width), 1):
        c = ws.cell(3, i, h)
        c.font = Font(bold=True, size=9)
        c.fill = PatternFill("solid", fgColor="D9E2F3")
        c.border = bd
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.cell(1, 1, f"{cfg.get('project', '')} {title}（施工管理手册 2024 版 手册 3.4.3.2）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    asof_txt = asof.strftime("%Y-%m-%d") if hasattr(asof, "strftime") else (asof or TBD)
    sub = (f"基准日 {asof_txt}｜节点共 {len(rows)} 个：一级 "
           f"{sum(1 for r in rows if r['level'] == 1)}、二级 {sum(1 for r in rows if r['level'] == 2)}、"
           f"三级 {sum(1 for r in rows if r['level'] == 3)}｜"
           f"节点日期取自计划工作；采购与深化类按提前期前推（日历天）")
    ws.cell(2, 1, sub).font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(head))

    actual = actual or {}
    stat, r_ = {}, 4
    for i, x in enumerate(rows, 1):
        st, wn, late = warn_of(x, asof, actual.get(x["tid"]))
        stat[st] = stat.get(st, 0) + 1
        lead = ""
        if x.get("lead_actual") is not None:
            sign = "+" if x["at"] == "收尾量" else "−"   # 负号是提前，加号是推后
            lead = f"{sign}{abs(x['lead_actual'])}/{x['lead_need'] or '-'}"
        vals = [i, x["nid"], LEVEL_TXT[x["level"]], x["cat"], x["name"], x["building"] or "全场",
                x["tid"], x["date"] or TBD, x["at"], lead, asof_txt, st, wn,
                x["resp"], "是" if x["critical"] else "", x["tf"], x["basis"],
                x.get("lead_basis", ""), ""]
        lvl = x["level"]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r_, c, v)
            cell.border = bd
            cell.alignment = Alignment(
                horizontal="center" if c in (1, 2, 3, 4, 6, 8, 9, 10, 11, 12, 13, 15, 16, 19) else "left",
                vertical="center", wrap_text=(c in (5, 17, 18)))
            if lvl == 1:
                cell.font = Font(size=9, bold=True, color="C00000")
                if c == 3:
                    cell.fill = PatternFill("solid", fgColor="FDE4E4")
            elif lvl == 2:
                cell.font = Font(size=9, bold=True, color="1F4E79")
            else:
                cell.font = Font(size=9, color="595959")
            if c == 13 and wn in ("蓝色", "黄色", "红色"):
                cell.fill = PatternFill("solid", fgColor={"蓝色": "DDEBF7", "黄色": "FFF2CC",
                                                         "红色": "FFC7CE"}[wn])
                cell.font = Font(size=9, bold=True,
                                 color={"蓝色": "1F4E79", "黄色": "BF8F00", "红色": "C00000"}[wn])
        r_ += 1

    r_ += 1
    ws.cell(r_, 1, "预警口径：国内项目节点滞后 ≤10 天蓝色、11~29 天黄色、≥30 天红色"
                   "（局《项目计划工作指引（试行）》5.2）。"
                   "「逾期天数」= 实际完成 − 计划节点日，未填报不推算。").font = Font(size=8, color="808080")
    ws.merge_cells(start_row=r_, start_column=1, end_row=r_, end_column=len(head))
    r_ += 1
    if ledger_note and any(v for v in actual.values()):
        tail = "；".join(f"{k} {v}" for k, v in sorted(stat.items()))
        txt = f"实际填报来源：{ledger_note}。状态分布：{tail}。"
        col = "808080"
    else:
        txt = ("实际填报来源：无（未接台账或台账无实际值）。本表只能给出「待核实」，"
               "不能出蓝黄红预警——请先用 rolling.py --fill 把日报/周报回填台账，"
               "再带 --ledger 重跑本台账。")
        col = "C00000"
    ws.cell(r_, 1, txt).font = Font(size=8, color=col)
    ws.merge_cells(start_row=r_, start_column=1, end_row=r_, end_column=len(head))
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    ws.freeze_panes = "F4"
    return ws


def summary(rows):
    n1 = sum(1 for r in rows if r["level"] == 1)
    n2 = sum(1 for r in rows if r["level"] == 2)
    n3 = sum(1 for r in rows if r["level"] == 3)
    return f"节点 {len(rows)} 个（一级 {n1}／二级 {n2}／三级 {n3}）"


def main():
    ap = argparse.ArgumentParser(description="三级节点台账")
    ap.add_argument("config")
    ap.add_argument("-o", "--output", "--out", dest="out", default=None, help="输出 xlsx（不填只打印）")
    ap.add_argument("-d", "--dir", default=".")
    ap.add_argument("--asof", default=None, help="基准日 YYYY-MM-DD")
    ap.add_argument("--nodes", default=None, help="节点清单 json")
    ap.add_argument("--ledger", default=None, help="任务台账 json，用于取实际完成值出预警")
    ap.add_argument("--check", action="store_true", help="只做覆盖性自检")
    a = ap.parse_args()

    import plan_engine as pe

    cfg = json.load(open(a.config, encoding="utf-8"))
    tasks, cal, _, _, issues, rows = pe.prepare(cfg, node_path=a.nodes)
    bad = check(rows, issues, tasks)
    print(summary(rows))
    for x in bad:
        print("  ✗ " + x)
    if not bad:
        print("  ✓ 覆盖性、分级唯一性、时间同源、提前期 全部通过")

    actual, note = load_actual(a.ledger)
    if rows and a.asof:
        st = {}
        for x in rows:
            k = warn_of(x, a.asof, actual.get(x["tid"]))[0]
            st[k] = st.get(k, 0) + 1
        print("预警：" + "、".join(f"{k} {v}" for k, v in sorted(st.items())))
        if not any(v for v in actual.values()):
            print("  · 台账无实际填报，只能标「待核实」；回填后再跑才有蓝黄红")
    if a.check:
        return 1 if bad else 0

    if a.out:
        from openpyxl import Workbook
        wb = Workbook()
        wb.remove(wb.active)
        write_sheet(wb, cfg, rows, a.asof, actual=actual, ledger_note=note)
        p = a.out if a.out.endswith(".xlsx") else a.out + ".xlsx"
        if not os.path.isabs(p):
            p = os.path.join(a.dir, p)
        wb.save(p)
        print("→", p)
    return 1 if bad else 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
