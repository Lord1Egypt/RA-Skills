#!/usr/bin/env python3
"""单代号逻辑 → 双代号（AOA）网络转换、虚工作生成与网络自检。

为什么要有这个模块
------------------
横道图只回答"什么时候干"，网络图必须回答"为什么这时候干"——即逻辑关系。
一张合格的施工网络计划图，必须满足：

  1. 只有一个起点节点、一个终点节点；
  2. 每项工作由一条箭线（i→j）表示，i<j；
  3. 同一对节点之间只能有一条箭线（多出来的必须用虚工作分开）；
  4. 虚工作只表达逻辑，不消耗时间；不得出现"无逻辑作用的虚工作"；
  5. 所有紧前关系在图上都有路径，不能有悬空工作；
  6. 无循环回路。

本模块把 plan_engine 的单代号任务表（含 FS/SS/FF/SF 时距）转成双代号结构，
自动决定哪里必须加虚工作、哪里能合并节点、哪些虚工作是冗余的。

节点时间取单代号 CPM 的结果：
    开始节点时间 = es，结束节点时间 = ef
因此所有箭线天然向右，时标图上不会出现倒流线。

用法：
    python3 aoa.py 项目配置.json --out 网络结构.json
    python3 aoa.py 项目配置.json --table 逻辑关系表.xlsx
"""

import argparse
import json
import sys

EPS = 1e-6


# ---------------------------------------------------------------- 转换
def build(tasks, tc=None):
    """单代号 → 双代号。

    返回 (nodes, arrows, info)：
      nodes  : {nid: {"t": 事件时间, "kind": "S/E/START/FINISH", "task": 任务id|None}}
      arrows : [{"i":nid, "j":nid, "task": id|None, "dur": float,
                 "dummy": bool, "rel": "FS/SS/FF/SF/START/FINISH", "lag": float}]
    """
    by = {t["id"]: t for t in tasks}
    if tc is None:
        tc = max((t["ef"] for t in tasks), default=0.0)
    t0 = min((t["es"] for t in tasks), default=0.0)

    nodes, arrows = {}, []
    nid = [0]

    def new_node(t, kind, task=None):
        nid[0] += 1
        k = f"N{nid[0]}"
        nodes[k] = {"t": float(t), "kind": kind, "task": task, "in": [], "out": []}
        return k

    START = new_node(t0, "START")
    FINISH = new_node(tc, "FINISH")

    # 后继索引（判断是否终点工作）
    succ = {t["id"]: [] for t in tasks}
    for t in tasks:
        for pid, typ, lag in t["preds"]:
            if pid in succ:
                succ[pid].append((t["id"], typ, lag))

    # 1) 为每项工作定 起点节点 S / 终点节点 E
    S, E = {}, {}
    for t in tasks:
        E[t["id"]] = new_node(t["ef"], "E", t["id"])

    for t in tasks:
        tid = t["id"]
        preds = [p for p in t["preds"] if p[0] in by]
        if not preds:
            S[tid] = START
            continue
        # 能否把起点直接合并到某个紧前工作的结束节点：
        # 条件＝FS、无时距、且该紧前工作的完成时间正好等于本工作开始时间
        merge = None
        for pid, typ, lag in preds:
            if typ == "FS" and abs(lag) < EPS and abs(by[pid]["ef"] - t["es"]) < EPS:
                merge = E[pid]
                break
        S[tid] = merge if merge else new_node(t["es"], "S", tid)

    # 2) 实工作箭线
    for t in tasks:
        arrows.append(
            {
                "i": S[t["id"]],
                "j": E[t["id"]],
                "task": t["id"],
                "name": t.get("name", ""),
                "dur": float(t["dur"]),
                "dummy": False,
                "rel": "WORK",
                "lag": 0.0,
            }
        )

    # 3) 紧前关系 → 虚工作（已有直接衔接的不再画）
    for t in tasks:
        tid = t["id"]
        for pid, typ, lag in t["preds"]:
            if pid not in by:
                continue
            # 关系出口：FS/FF 从前驱"完成"引出，SS/SF 从前驱"开始"引出
            src = E[pid] if typ in ("FS", "FF") else S[pid]
            # 关系入口：FS/SS 约束本工作"开始"，FF/SF 约束本工作"完成"
            dst = S[tid] if typ in ("FS", "SS") else E[tid]
            if src == dst:
                continue                       # 已经直接相接，无需虚工作
            arrows.append(
                {
                    "i": src,
                    "j": dst,
                    "task": None,
                    "name": "",
                    "dur": 0.0,
                    "dummy": True,
                    "rel": typ,
                    "lag": float(lag),
                    "from": pid,
                    "to": tid,
                }
            )

    # 4) 收尾：凡是没有引出箭线的节点，都用虚工作汇到唯一终点。
    # 注意判据是"图上有没有出边"，不是"业务上有没有后继"——
    # 被 SS 关系引用的工作，其完成节点常无出边（后继是从它的开始点引出的），
    # 不汇到终点就会留下悬空节点、终点不唯一。
    has_out = {a["i"] for a in arrows}
    for t in tasks:
        e = E[t["id"]]
        if e not in has_out and e != FINISH:
            arrows.append(
                {
                    "i": e,
                    "j": FINISH,
                    "task": None,
                    "name": "",
                    "dur": 0.0,
                    "dummy": True,
                    "rel": "FINISH",
                    "lag": 0.0,
                    "from": t["id"],
                }
            )

    # 5) 同一对节点间只允许一条箭线
    seen, uniq = {}, []
    for a in arrows:
        k = (a["i"], a["j"])
        if k in seen:
            # 实工作优先保留；两条虚工作合并为一条
            kept = seen[k]
            if a["dummy"] and kept["dummy"]:
                kept["rel"] = kept["rel"] if kept["rel"] == a["rel"] else "FS"
                kept.setdefault("merged", []).append(a.get("from"))
                continue
            if not a["dummy"]:
                uniq[uniq.index(kept)] = a
                seen[k] = a
            continue
        seen[k] = a
        uniq.append(a)
    arrows = uniq

    # 6) 消除冗余虚工作：若 u→v 之外还存在 u 到 v 的通路，则这条虚工作是多余的
    arrows = _prune_redundant(nodes, arrows)

    # 7) 节点编号：按事件时间升序，保证 i<j
    order = sorted(nodes, key=lambda k: (round(nodes[k]["t"], 6),
                                         {"START": 0, "E": 1, "S": 2, "FINISH": 3}[nodes[k]["kind"]]))
    rename = {old: f"{i + 1}" for i, old in enumerate(order)}
    new_nodes = {}
    for old, k in zip(order, rename.values()):
        info = nodes[old]
        new_nodes[k] = {
            "t": info["t"],
            "kind": info["kind"],
            "task": info["task"],
            "in": [rename[x["i"]] for x in arrows if x["j"] == old],
            "out": [rename[x["j"]] for x in arrows if x["i"] == old],
        }
    for a in arrows:
        a["i"], a["j"] = rename[a["i"]], rename[a["j"]]

    info = {
        "tc": tc,
        "n_node": len(new_nodes),
        "n_work": sum(1 for a in arrows if not a["dummy"]),
        "n_dummy": sum(1 for a in arrows if a["dummy"]),
        "start": rename[START],
        "finish": rename[FINISH],
    }
    return new_nodes, arrows, info


def _prune_redundant(nodes, arrows):
    """删除冗余虚工作（不改变任何工作的最早开始/完成时间）。

    判据：u→v 是虚工作，且去掉它之后 u 仍能到达 v，则该虚工作对逻辑无贡献。
    """
    dummies = [a for a in arrows if a["dummy"]]
    if not dummies:
        return arrows

    def reachable(edges, src, dst, skip):
        adj = {}
        for a in edges:
            if a is skip:
                continue
            adj.setdefault(a["i"], []).append(a["j"])
        stack, seen = [src], {src}
        while stack:
            u = stack.pop()
            for v in adj.get(u, []):
                if v == dst:
                    return True
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return False

    kept = list(arrows)
    changed = True
    while changed:
        changed = False
        for a in [x for x in kept if x["dummy"]]:
            if reachable(kept, a["i"], a["j"], a):
                kept.remove(a)
                changed = True
                break
    return kept


# ---------------------------------------------------------------- 自检
def check(tasks, nodes, arrows, info=None):
    """网络逻辑自检。返回 (问题清单, 统计)。问题为空才算合格。"""
    issues = []
    by = {t["id"]: t for t in tasks}
    works = [a for a in arrows if not a["dummy"]]

    # 唯一始点、终点
    starts = [k for k, v in nodes.items() if not v["in"]]
    ends = [k for k, v in nodes.items() if not v["out"]]
    if len(starts) != 1:
        issues.append(f"起点节点不唯一：{starts}")
    if len(ends) != 1:
        issues.append(f"终点节点不唯一：{ends}")

    # i<j、同向重复
    pair = {}
    for a in arrows:
        if int(a["i"]) >= int(a["j"]):
            issues.append(f"箭线方向错误 {a['i']}→{a['j']}（{a.get('task') or a['rel']}）")
        k = (a["i"], a["j"])
        if k in pair:
            issues.append(f"同一对节点有两条箭线 {k}")
        pair[k] = a

    # 悬空节点（除首末外必须有进有出）
    for k, v in nodes.items():
        if k in (starts[0] if starts else None, ends[0] if ends else None):
            continue
        if not v["in"] or not v["out"]:
            issues.append(f"节点 {k} 悬空（进 {len(v['in'])} 出 {len(v['out'])}）")

    # 无环
    adj = {}
    for a in arrows:
        adj.setdefault(a["i"], []).append(a["j"])
    color = {}

    def dfs(u):
        color[u] = 1
        for v in adj.get(u, []):
            if color.get(v) == 1:
                return True
            if color.get(v, 0) == 0 and dfs(v):
                return True
        color[u] = 2
        return False

    for k in nodes:
        if color.get(k, 0) == 0 and dfs(k):
            issues.append("网络中存在循环回路")
            break

    # 每项工作的节点时间是否等于 CPM 结果
    for a in works:
        t = by.get(a["task"])
        if not t:
            continue
        si, ei = nodes[a["i"]], nodes[a["j"]]
        if abs(si["t"] - t["es"]) > 1e-3:
            issues.append(f"{t['id']} 起点时刻 {si['t']:.2f} ≠ ES {t['es']:.2f}")
        if abs(ei["t"] - t["ef"]) > 1e-3:
            issues.append(f"{t['id']} 终点时刻 {ei['t']:.2f} ≠ EF {t['ef']:.2f}")

    # 每条紧前关系在图上是否可达（逻辑不丢）
    def reach(src, dst):
        if src == dst:
            return True          # 直接相接（共用节点）也算逻辑成立
        stack, seen = [src], {src}
        while stack:
            u = stack.pop()
            for v in adj.get(u, []):
                if v == dst:
                    return True
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return False

    for t in tasks:
        for pid, typ, lag in t["preds"]:
            if pid not in by:
                continue
            src = next((a["i"] for a in works if a["task"] == pid), None)
            if src is None:
                continue
            # 出口节点：FS/FF 为前驱终点，SS/SF 为前驱起点
            pnode = src if typ in ("SS", "SF") else next(
                a["j"] for a in works if a["task"] == pid)
            dnode = next((a["i"] for a in works if a["task"] == t["id"]), None)
            if typ in ("FF", "SF"):
                dnode = next(a["j"] for a in works if a["task"] == t["id"])
            if pnode and dnode and not reach(pnode, dnode):
                issues.append(f"逻辑缺失：{pid} → {t['id']}（{typ}）在图上不可达")

    stat = {
        "节点": len(nodes),
        "实工作": len(works),
        "虚工作": len(arrows) - len(works),
        "逻辑关系": sum(len(t["preds"]) for t in tasks),
        "关键工作": sum(1 for t in tasks if t.get("critical")),
    }
    return issues, stat


# ---------------------------------------------------------------- 逻辑关系表
def rel_rows(tasks):
    """抽出"紧前—紧后—类型—时距"关系表，供报审时附在网络图后。"""
    by = {t["id"]: t for t in tasks}
    rows = []
    for t in tasks:
        if not t["preds"]:
            rows.append([t["id"], t.get("wbs", ""), t.get("name", ""), "—", "起点工作", "", ""])
            continue
        for pid, typ, lag in t["preds"]:
            p = by.get(pid)
            if not p:
                continue
            label = {"FS": "完成—开始", "SS": "开始—开始",
                     "FF": "完成—完成", "SF": "开始—完成"}.get(typ, typ)
            rows.append([
                t["id"], t.get("wbs", ""), t.get("name", ""),
                f"{pid} {p.get('name', '')}",
                label,
                (f"{lag:g} 天" if abs(lag) > 1e-9 else "0"),
                t.get("resp", ""),
            ])
    return rows


def main():
    ap = argparse.ArgumentParser(description="单代号转双代号 + 网络逻辑自检")
    ap.add_argument("config")
    ap.add_argument("--template", default=None)
    ap.add_argument("--out", default=None, help="输出网络结构 JSON")
    ap.add_argument("--table", default=None, help="输出逻辑关系表 xlsx")
    ap.add_argument("--detail", action="store_true", help="不折叠楼层")
    args = ap.parse_args()

    import os
    import plan_engine as pe

    cfg = json.load(open(args.config, encoding="utf-8"))
    tpl_path = args.template or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "assets", "wbs-template-residential.json")
    tasks, _, tc, _, _, _ = pe.prepare(cfg, tpl_path)
    if not args.detail:
        # 折叠后的分部跨度＝子任务包的起止区间，不能再拿它当工期重算 CPM，
        # 否则跨度会被当成连续作业时长，工期越算越长。
        tasks = pe.fold_tasks(tasks)

    nodes, arrows, info = build(tasks, tc)
    issues, stat = check(tasks, nodes, arrows, info)

    print(f"计算工期 {tc:.1f} 天　" + "　".join(f"{k} {v}" for k, v in stat.items()))
    if issues:
        print(f"\n✗ 网络逻辑自检发现 {len(issues)} 个问题：")
        for x in issues[:30]:
            print("  -", x)
    else:
        print("✓ 网络逻辑自检通过：唯一始点/终点、无环、无悬空、无同向重复、紧前关系全部可达")

    if args.out:
        json.dump({"info": info, "nodes": nodes, "arrows": arrows},
                  open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("已写", args.out)

    if args.table:
        _write_table(args.table, tasks, arrows, nodes, cfg)
        print("已写", args.table)
    return 0 if not issues else 1


def _write_table(path, tasks, arrows, nodes, cfg):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = Workbook()
    ws = wb.active
    ws.title = "逻辑关系表"
    thin = Side(style="thin", color="999999")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="DDEBF7")

    ws.merge_cells("A1:G1")
    ws["A1"] = f"{cfg.get('project', '')}　双代号网络计划逻辑关系表"
    ws["A1"].font = Font(name="黑体", size=14, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    heads = ["工作代号", "WBS", "工作名称", "紧前工作", "逻辑类型", "时距", "责任人"]
    for c, h in enumerate(heads, 1):
        cell = ws.cell(2, c, h)
        cell.font = Font(name="黑体", size=10, bold=True)
        cell.fill = head_fill
        cell.border = bd
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 26

    rows = rel_rows(tasks)
    for r, row in enumerate(rows, 3):
        for c, v in enumerate(row, 1):
            cell = ws.cell(r, c, v)
            cell.font = Font(name="宋体", size=9)
            cell.border = bd
            cell.alignment = Alignment(
                horizontal="left" if c in (3, 4) else "center",
                vertical="center", wrap_text=(c in (3, 4)))

    for col, w in zip("ABCDEFG", [10, 8, 34, 34, 12, 8, 10]):
        ws.column_dimensions[col].width = w

    # 第二页：节点与虚工作
    ws2 = wb.create_sheet("节点与虚工作")
    ws2.append(["节点号", "事件时刻(相对开工日)", "类型", "关联工作", "进入箭线", "引出箭线"])
    for c in range(1, 7):
        cell = ws2.cell(1, c)
        cell.font = Font(name="黑体", size=10, bold=True)
        cell.fill = head_fill
        cell.border = bd
        cell.alignment = Alignment(horizontal="center")
    for k in sorted(nodes, key=lambda x: int(x)):
        v = nodes[k]
        ws2.append([k, round(v["t"], 1), v["kind"], v["task"] or "",
                    "、".join(v["in"]), "、".join(v["out"])])
    ws2.append([])
    ws2.append(["虚工作（仅表达逻辑，不占时间）"])
    ws2.append(["箭线", "逻辑类型", "对应关系", "说明"])
    for a in arrows:
        if a["dummy"]:
            ws2.append([f"{a['i']}→{a['j']}", a["rel"],
                        f"{a.get('from', '')} → {a.get('to', '')}".strip(" →"),
                        "终点汇合" if a["rel"] == "FINISH" else "逻辑传递"])
    for col, w in zip("ABCDEF", [10, 20, 12, 14, 20, 20]):
        ws2.column_dimensions[col].width = w
    wb.save(path)


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
