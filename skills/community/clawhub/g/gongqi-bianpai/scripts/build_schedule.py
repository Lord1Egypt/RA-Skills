#!/usr/bin/env python3
"""按倒排逻辑生成"楼层 x 工序"柱状图（xlsx）。

用法：
    python3 build_schedule.py config.json -o 柱状图.xlsx

config.json 结构见 assets/schedule-config-template.json。
每个单元格只写"计划开始日期"，行尾附计划/实际对比列，表底附验收节点行。
"""

import argparse
import json
import sys
from datetime import date, timedelta

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")


def parse_date(s):
    y, m, d = (int(x) for x in str(s).replace("/", "-").replace(".", "-").split("-"))
    return date(y, m, d)


def build_floors(cfg):
    """返回自顶向下的楼层标签列表。"""
    if "floors" in cfg:
        return list(cfg["floors"])
    top = int(cfg["top_floor"])
    bottom = int(cfg.get("bottom_floor", 1))
    return [f"{n}F" for n in range(top, bottom - 1, -1)]


def schedule(cfg, auto_fit=True):
    """按倒排法计算每层每工序的开始/结束日期，返回 (矩阵, 问题清单, 调整说明)。"""
    finish = parse_date(cfg["finish_date"])
    floors = build_floors(cfg)
    procs = cfg["processes"]
    matrix, issues, notes = [], [], []
    n = len(floors)

    # 先算每道工序的顶层起止；auto_fit 时按窗口压缩流水步距
    span = {}
    for p in procs:
        dur = int(p["duration"])
        off = int(p.get("offset", 0))
        step = float(p.get("step", 1))
        end_top = finish - timedelta(days=off)
        start_top = end_top - timedelta(days=dur - 1)
        if auto_fit and n > 1 and step > 0:
            step_max = off / (n - 1)
            if step > step_max:
                notes.append(
                    f"「{p['name']}」流水步距由 {step:g} 压缩至 {step_max:.2f} 天/层"
                    f"（顶层距交工日 {off} 天，共 {n} 层，否则底层越期）"
                )
                step = max(step_max, 0)
        span[p["name"]] = (start_top, end_top, step, dur)

    for p in procs:
        start_top, end_top, step, dur = span[p["name"]]
        for i, fl in enumerate(floors):
            st = start_top + timedelta(days=step * i)
            en = st + timedelta(days=dur - 1)
            matrix.append(
                {"floor": fl, "process": p["name"], "start": st, "end": en, "idx": i}
            )
            if en > finish:
                issues.append(f"{fl} {p['name']}：结束 {en} 晚于交工日 {finish}")

    # 逐层校核：同一层内，本工序开始必须晚于紧前工序结束
    idx = {(m["floor"], m["process"]): m for m in matrix}
    for p in procs:
        pred = p.get("predecessor")
        if not pred or pred not in span:
            continue
        for fl in floors:
            cur, pre = idx[(fl, p["name"])], idx[(fl, pred)]
            if cur["start"] <= pre["end"]:
                issues.append(
                    f"{fl} {p['name']}：开始 {cur['start']} 未晚于紧前工序"
                    f"「{pred}」完成 {pre['end']}，同层逻辑断裂"
                )

    # 流水校核：同一工序，下层开始日不得早于上层
    for p in procs:
        seq = [idx[(fl, p["name"])]["start"] for fl in floors]
        for a, b in zip(seq, seq[1:]):
            if b < a:
                issues.append(f"工序「{p['name']}」流水方向反转（{a} → {b}）")
                break

    return floors, procs, matrix, issues, notes


def write_xlsx(cfg, floors, procs, matrix, issues, out, notes=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "柱状图"

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="D9E2F3")
    warn_fill = PatternFill("solid", fgColor="FFC7CE")

    ws["A1"] = cfg.get("title") or f"{cfg.get('project', '')} 装饰装修工程房间内工序柱状图"
    ws["A1"].font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(procs) + 3)
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.cell(2, 1, "楼层").font = Font(bold=True)
    ws.cell(2, 1).fill = head_fill
    ws.cell(2, 1).border = bd
    for j, p in enumerate(procs, start=2):
        c = ws.cell(2, j, p["name"])
        c.font = Font(bold=True)
        c.fill = head_fill
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        c.border = bd
    tail = len(procs) + 2
    for k, h in enumerate(["计划完工", "实际完工", "偏差(天)"], start=tail):
        c = ws.cell(2, k, h)
        c.font = Font(bold=True)
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        c.border = bd

    idx = {(m["floor"], m["process"]): m for m in matrix}
    for i, fl in enumerate(floors, start=3):
        ws.cell(i, 1, fl).border = bd
        ws.cell(i, 1).font = Font(bold=True)
        for j, p in enumerate(procs, start=2):
            m = idx[(fl, p["name"])]
            c = ws.cell(i, j, m["start"].strftime("%m-%d"))
            c.alignment = Alignment(horizontal="center")
            c.border = bd
            if m["end"] > parse_date(cfg["finish_date"]):
                c.fill = warn_fill
        last = max(idx[(fl, p["name"])]["end"] for p in procs)
        ws.cell(i, tail, last.strftime("%Y-%m-%d")).border = bd
        ws.cell(i, tail + 1, "").border = bd
        ws.cell(i, tail + 2, "").border = bd

    row = len(floors) + 3
    ws.cell(row, 1, "分段验收").font = Font(bold=True)
    ws.cell(row, 1).fill = head_fill
    for k, node in enumerate(cfg.get("acceptance", []), start=2):
        c = ws.cell(row, k, f"{node['name']}\n{node['date']}")
        c.alignment = Alignment(wrap_text=True, horizontal="center")
        c.border = bd
    for j in range(2, len(procs) + 2):
        ws.cell(row, j).border = bd

    ws.column_dimensions["A"].width = 9
    for j in range(2, len(procs) + 2):
        ws.column_dimensions[get_column_letter(j)].width = 11
    ws.freeze_panes = "B3"

    ws2 = wb.create_sheet("校核")
    ws2["A1"] = "校核结果"
    ws2["A1"].font = Font(bold=True, size=12)
    ws2["A2"] = f"交工日：{cfg['finish_date']}　工序数：{len(procs)}　楼层数：{len(floors)}"
    if issues:
        ws2["A4"] = f"发现 {len(issues)} 处问题："
        ws2["A4"].font = Font(bold=True, color="C00000")
        for i, msg in enumerate(issues, start=5):
            ws2.cell(i, 1, msg)
    else:
        ws2["A4"] = "无越期、无逻辑断裂，可直接使用。"
        ws2["A4"].font = Font(bold=True, color="006100")
    if notes:
        r = ws2.max_row + 2
        ws2.cell(r, 1, "流水步距自动压缩记录：").font = Font(bold=True)
        for i, msg in enumerate(notes, start=r + 1):
            ws2.cell(i, 1, msg)
    ws2.column_dimensions["A"].width = 90

    try:
        import plan_engine as pe
        pe.print_setup(ws, title_row=1, paper="A3", orient="landscape", margin=0.5)
        if res:
            pe.print_setup(ws3, title_row=1, paper="A4", orient="portrait", margin=0.5)
        pe.print_setup(ws2, title_row=1, paper="A4", orient="portrait", margin=0.5)
    except Exception:
        pass
    wb.save(out)
    return len(issues)


def write_xlsx_jsl(cfg, floors, procs, matrix, issues, out, notes=None):
    """双列式：每道工序两列（计划完成／实际完成），行是楼层自上而下递减。

    与标准式的差别（样本：房间内工序柱状图，某栋楼，26 层 × 11 道工序）：
      - 单元格写的是**完成日期**，不是开始日期；工期靠相邻工序的日期差看
      - 每工序占两列，左计划右实际，表头只在左列合并写工序名（样张没有"计划/实际"副表头）
      - 楼层 26F 在最上、1F 在最下，与现场"从上往下交房"的看表习惯一致
      - 行尾不加计划/实际/偏差三列，偏差靠两列日期差现算
    这套表式的价值是**填一次实际就出偏差**，不用另开一张对比表。
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "柱状图"

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="D9E2F3")
    warn_fill = PatternFill("solid", fgColor="FFC7CE")

    ncol = 1 + 2 * len(procs)
    ws["A1"] = cfg.get("title") or f"{cfg.get('project', '')} 装饰装修工程房间内工序柱状图"
    ws["A1"].font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws["A1"].alignment = Alignment(horizontal="center")

    c = ws.cell(2, 1, "楼层")
    c.font = Font(bold=True)
    c.fill = head_fill
    c.border = bd
    c.alignment = Alignment(horizontal="center", vertical="center")
    col = 2
    for p in procs:
        ws.merge_cells(start_row=2, start_column=col, end_row=2, end_column=col + 1)
        cc = ws.cell(2, col, p["name"])
        cc.font = Font(bold=True)
        cc.fill = head_fill
        cc.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        for k in (col, col + 1):
            ws.cell(2, k).border = bd
            ws.cell(2, k).fill = head_fill
        col += 2

    idx = {(m["floor"], m["process"]): m for m in matrix}
    finish = parse_date(cfg["finish_date"])
    for i, fl in enumerate(floors, start=3):
        cell = ws.cell(i, 1, fl)
        cell.font = Font(bold=True)
        cell.border = bd
        cell.alignment = Alignment(horizontal="center")
        col = 2
        for p in procs:
            m = idx[(fl, p["name"])]
            c1 = ws.cell(i, col, m["end"].strftime("%Y-%m-%d"))
            c1.alignment = Alignment(horizontal="center")
            c1.border = bd
            if m["end"] > finish:
                c1.fill = warn_fill
            c2 = ws.cell(i, col + 1, "")
            c2.alignment = Alignment(horizontal="center")
            c2.border = bd
            col += 2

    row = len(floors) + 3
    c = ws.cell(row, 1, "分段验收")
    c.font = Font(bold=True)
    c.fill = head_fill
    c.border = bd
    for k in range(2, ncol + 1):
        ws.cell(row, k).border = bd
    k = 2
    for node in cfg.get("acceptance", []):
        if k > ncol:
            break
        ws.merge_cells(start_row=row, start_column=k, end_row=row, end_column=min(k + 1, ncol))
        c = ws.cell(row, k, f"{node['name']} {node['date']}")
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        c.font = Font(size=9)
        k += 2

    ws.column_dimensions["A"].width = 9
    for j in range(2, ncol + 1):
        ws.column_dimensions[get_column_letter(j)].width = 12.5
    ws.freeze_panes = "B3"

    # 资源计划页：层段 × 工种 × 人数（样张第二张表就是这个）
    res = cfg.get("resource_plan") or []
    if res:
        ws3 = wb.create_sheet("资源计划")
        head = ["层段", "工种", "人数", "材料", "机械"]
        ws3.append(head)
        for c0 in ws3[1]:
            c0.font = Font(bold=True)
            c0.fill = head_fill
        last_band = ""
        for it in res:
            band = it.get("band") or last_band
            last_band = band
            ws3.append([band, it.get("trade", ""), it.get("people", ""),
                        it.get("material", ""), it.get("machine", "")])
        for col_letter, w in zip("ABCDE", (12, 14, 8, 34, 14)):
            ws3.column_dimensions[col_letter].width = w

    ws2 = wb.create_sheet("校核")
    ws2["A1"] = "校核结果"
    ws2["A1"].font = Font(bold=True, size=12)
    ws2["A2"] = (f"交工日：{cfg['finish_date']}　工序数：{len(procs)}　楼层数：{len(floors)}"
                 f"　表式：双列式（左列计划完成、右列实际完成）")
    if issues:
        ws2["A4"] = f"发现 {len(issues)} 处问题："
        ws2["A4"].font = Font(bold=True, color="C00000")
        for i, msg in enumerate(issues, start=5):
            ws2.cell(i, 1, msg)
    else:
        ws2["A4"] = "无越期、无逻辑断裂，可直接使用。"
        ws2["A4"].font = Font(bold=True, color="006100")
    if notes:
        r = ws2.max_row + 2
        ws2.cell(r, 1, "流水步距自动压缩记录：").font = Font(bold=True)
        for i, msg in enumerate(notes, start=r + 1):
            ws2.cell(i, 1, msg)
    ws2.column_dimensions["A"].width = 90

    try:
        import plan_engine as pe
        pe.print_setup(ws, title_row=1, paper="A3", orient="landscape", margin=0.5)
        if res:
            pe.print_setup(ws3, title_row=1, paper="A4", orient="portrait", margin=0.5)
        pe.print_setup(ws2, title_row=1, paper="A4", orient="portrait", margin=0.5)
    except Exception:
        pass
    wb.save(out)
    return len(issues)


def main():
    ap = argparse.ArgumentParser(description="生成楼层x工序柱状图")
    ap.add_argument("config", help="JSON 配置路径")
    ap.add_argument("-o", "--output", default="柱状图.xlsx")
    ap.add_argument("--no-fit", action="store_true", help="不自动压缩流水步距，保留原 step")
    ap.add_argument("--style", choices=["std", "jsl"], default="std",
                    help="std=标准式（每工序一列开始日期+行尾偏差列）；jsl=双列式（每工序两列完成日期）")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    floors, procs, matrix, issues, notes = schedule(cfg, auto_fit=not args.no_fit)
    writer = write_xlsx_jsl if args.style == "jsl" else write_xlsx
    n = writer(cfg, floors, procs, matrix, issues, args.output, notes)
    print(f"已生成 {args.output}：{len(floors)} 层 × {len(procs)} 工序"
          f"（{'双列式' if args.style == 'jsl' else '标准式'}）")
    if n:
        print(f"⚠ 校核发现 {n} 处问题，详见「校核」页")
        for msg in issues[:10]:
            print("  -", msg)
    else:
        print("✓ 校核通过")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
