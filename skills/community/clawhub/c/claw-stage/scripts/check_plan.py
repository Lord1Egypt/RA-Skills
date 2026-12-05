#!/usr/bin/env python3
"""计划表体检：空缺字段、误填进度、超交工日、无效日期、预警分级。

用法：
    python3 check_plan.py 计划表.xlsx --finish-date 2026-12-15
    python3 check_plan.py 计划表.xlsx --finish-date 2026-12-15 -o 体检报告.xlsx

表头自动识别，也可用 --sheet 指定工作表。缺项按工序逐条列出，可直接交接填。
"""

import argparse
import re
import sys
from datetime import date, datetime, timedelta

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")

HEAD_KEYS = {
    "item": ["施工内容", "工序", "内容"],
    "qty": ["工程量", "剩余工程量", "数量"],
    "labor": ["劳动力", "人数"],
    "start": ["开始时间", "开始日期", "开始"],
    "end": ["结束时间", "完成时间", "结束", "完成日期"],
    "cons": ["制约因素", "制约", "卡点"],
    "status": ["完成情况", "进展", "状态"],
}
PROGRESS_WORDS = ["正在施工", "已完成", "施工中", "明天", "下周", "进场", "做样板", "已完工"]


def norm(v):
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return str(v).strip()


def find_header(ws):
    """按关键字命中数择优取表头行，避免标题行含“工序”被误判。"""
    best, best_score = None, 0
    for r in range(1, min(ws.max_row, 12) + 1):
        row = [norm(ws.cell(r, c).value) for c in range(1, ws.max_column + 1)]
        score = 0
        for keys in HEAD_KEYS.values():
            if any(k in cell for cell in row for k in keys):
                score += 1
        if score > best_score:
            best, best_score = (r, row), score
    return best if best_score >= 2 else (None, None)


def map_cols(header):
    cols = {}
    for key, keys in HEAD_KEYS.items():
        for i, h in enumerate(header):
            if any(k in h for k in keys):
                cols[key] = i + 1
                break
    return cols


def parse_date(v, year):
    s = norm(v)
    if not s:
        return None, "空"
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        try:
            d = datetime.strptime(s, "%Y-%m-%d").date()
        except ValueError:
            return None, "无效日期"
        if d.year < 2000:
            return None, "无效日期"
        return d, ""
    m = re.match(r"^(\d{4})[./-](\d{1,2})[./-](\d{1,2})", s)
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return (None, "无效日期") if d.year < 2000 else (d, "")
    m = re.match(r"^(\d{1,2})[月./-](\d{1,2})[日号]?", s)
    if m:
        return date(year, int(m.group(1)), int(m.group(2))), ""
    if s in ("#VALUE!", "/", "-", "—"):
        return None, "无效日期"
    return None, "无法识别"


def grade(days):
    if days <= 3:
        return "1级 正常延误"
    if days <= 6:
        return "2级 一般延误"
    return "3级 严重延误"


def main():
    ap = argparse.ArgumentParser(description="计划表体检")
    ap.add_argument("file")
    ap.add_argument("--finish-date", required=True, help="交工日，如 2026-12-15")
    ap.add_argument("--sheet", default=None)
    ap.add_argument("-o", "--output", default=None, help="输出体检报告 xlsx")
    args = ap.parse_args()

    fy, fm, fd = (int(x) for x in args.finish_date.replace(".", "-").split("-"))
    finish = date(fy, fm, fd)

    wb = load_workbook(args.file, data_only=True)
    ws = wb[args.sheet] if args.sheet else wb.worksheets[0]
    hr, header = find_header(ws)
    if not hr:
        sys.exit("未找到表头（需含“施工内容/工序/内容”列）")
    cols = map_cols(header)
    for need in ("item", "qty", "labor", "end", "cons"):
        if need not in cols:
            print(f"⚠ 缺少列：{need}，该项跳过统计")

    rows = []
    for r in range(hr + 1, ws.max_row + 1):
        item = norm(ws.cell(r, cols["item"]).value)
        if not item:
            continue
        rec = {"row": r, "item": item}
        for key in ("qty", "labor", "cons", "status", "start", "end"):
            rec[key] = norm(ws.cell(r, cols[key]).value) if key in cols else ""
        rows.append(rec)

    out, over = [], []
    stat = {"total": len(rows), "qty": 0, "labor": 0, "cons": 0, "misuse": 0, "bad_date": 0, "over": 0}
    for rec in rows:
        miss = []
        if "qty" in cols and not rec["qty"]:
            miss.append("剩余工程量"); stat["qty"] += 1
        if "labor" in cols and not rec["labor"]:
            miss.append("劳动力"); stat["labor"] += 1
        if "cons" in cols:
            if not rec["cons"]:
                miss.append("制约因素"); stat["cons"] += 1
            elif any(w in rec["cons"] for w in PROGRESS_WORDS):
                miss.append("制约因素误填进度"); stat["misuse"] += 1
        d, err = parse_date(rec["end"], finish.year) if "end" in cols else (None, "空")
        if err == "无效日期":
            stat["bad_date"] += 1
        if d and d > finish:
            stat["over"] += 1
            over.append((rec["item"], d, (d - finish).days))
        if miss:
            out.append([ws.title, rec["row"], rec["item"], rec["qty"], rec["labor"],
                        rec["status"], rec["cons"], "、".join(miss), ""])

    print(f"工作表：{ws.title}　工序行：{stat['total']}")
    print(f"  剩余工程量空：{stat['qty']}　劳动力空：{stat['labor']}　制约因素空：{stat['cons']}")
    print(f"  制约因素误填进度：{stat['misuse']}　无效日期：{stat['bad_date']}")
    print(f"  晚于交工日 {finish}：{stat['over']} 项")
    for it, d, gap in sorted(over, key=lambda x: -x[2])[:8]:
        print(f"    - {it}：{d}（超 {gap} 天，{grade(gap)}）")
    print(f"待补条目合计：{len(out)}")

    if args.output:
        thin = Side(style="thin", color="BFBFBF")
        bd = Border(left=thin, right=thin, top=thin, bottom=thin)
        head = PatternFill("solid", fgColor="D9E2F3")
        b = Workbook(); s = b.active; s.title = "待补清单"
        hdr = ["来源表", "行号", "施工内容/工序", "工程量", "劳动力", "完成情况", "制约因素", "缺项", "最晚解决时间"]
        for c, h in enumerate(hdr, 1):
            cell = s.cell(1, c, h); cell.font = Font(bold=True); cell.fill = head
            cell.alignment = Alignment(horizontal="center", wrap_text=True); cell.border = bd
        for i, row in enumerate(out, 2):
            for c, v in enumerate(row, 1):
                cell = s.cell(i, c, v); cell.border = bd
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for i, w in enumerate([14, 8, 34, 12, 9, 20, 34, 20, 15], 1):
            s.column_dimensions[chr(64 + i)].width = w
        s.freeze_panes = "A2"

        s2 = b.create_sheet("超期与汇总")
        s2["A1"] = "体检汇总"; s2["A1"].font = Font(bold=True, size=12)
        for i, (k, v) in enumerate([
            ("交工日", str(finish)), ("工序行数", stat["total"]),
            ("剩余工程量空", stat["qty"]), ("劳动力空", stat["labor"]),
            ("制约因素空", stat["cons"]), ("制约因素误填进度", stat["misuse"]),
            ("无效日期", stat["bad_date"]), ("晚于交工日", stat["over"]),
        ], 3):
            s2.cell(i, 1, k); s2.cell(i, 2, v)
        s2.cell(12, 1, "超交工日清单").font = Font(bold=True)
        for i, h in enumerate(["工序", "结束日", "超期天数", "预警"], 13):
            s2.cell(i, 1, h).font = Font(bold=True)
        for j, (it, d, gap) in enumerate(over, 14):
            s2.cell(j, 1, it); s2.cell(j, 2, str(d)); s2.cell(j, 3, gap); s2.cell(j, 4, grade(gap))
        s2.column_dimensions["A"].width = 34
        for col in "BCD":
            s2.column_dimensions[col].width = 14
        b.save(args.output)
        print(f"报告已写入 {args.output}")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
