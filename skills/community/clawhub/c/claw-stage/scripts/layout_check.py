#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排版几何校验：从 OOXML 直接算"打得出来吗"，不靠 HTML 近似。

为什么不用 HTML 预览代替：
  HTML 预览只证明"数据在、样式像"，不证明"A3 横向一页装不装得下"。
  上一版就吃过这个亏——专项计划的表格列宽只占半页，预览看不出问题，
  真按 A3 打出来左边窄窄一条。现在改为直接读文件里的几何量：

  docx：pgSz/pgMar（纸张与页边距）→ 可用宽高；tblGrid（每列宽，twips）；
        trHeight（行高与规则 exact/atLeast）；w:sz（字号，半磅）；
        按「中文 1 字宽 = 字号、西文 0.5 字宽」估每格文字占宽，
        算换行数 → 需要的行高 → 与设定行高比较 → 超了就是切字；
        再把所有行高累加，除以每页可用高 → 预测页数与分页位置。

  xlsx：pageSetup（纸张、方向、fitToWidth/Height）、pageMargins、
        print_title_rows（跨页表头）、列宽合计。
        fitToPage 时反算缩放比 = 可用宽 × 页数 / 总宽，低于 0.45 判「打印必糊」。

用法：
  python3 layout_check.py 目录或文件...            # 逐个体检
  python3 layout_check.py 目录 -o 体检报告.xlsx
退出码 0 = 全部通过，1 = 有 FAIL。
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TWIP_PER_CM = 567.0
TWIP_PER_PT = 20.0
CJK = lambda ch: ord(ch) > 0x2E7F or ch in "（）【】《》，。、；：“”‘’！？—…"


def _txt(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def _sz(el, default=21):
    """取单元格里最小的字号（半磅），找不到用默认。"""
    vals = [int(s.get(W + "val")) for s in el.iter(W + "sz") if s.get(W + "val")]
    return min(vals) if vals else default


def _text_w_pt(s, sz_half):
    """估算文字宽度（pt）：中文按 1 字宽，西文按 0.5 字宽，空白 0.25。"""
    pt = sz_half / 2.0
    w = 0.0
    for ch in s:
        if ch in " \t":
            w += pt * 0.25
        elif CJK(ch):
            w += pt
        else:
            w += pt * 0.5
    return w


def check_docx(path):
    """返回 (facts, rows, bad)。rows = 每张表的体检明细。"""
    bad, facts, out = [], {}, []
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml")
    root = ET.fromstring(xml)
    body = root.find(W + "body")
    sect = body.find(W + "sectPr")
    pgw = int(sect.find(W + "pgSz").get(W + "w"))
    pgh = int(sect.find(W + "pgSz").get(W + "h"))
    mar = sect.find(W + "pgMar")
    ml, mr = int(mar.get(W + "left")), int(mar.get(W + "right"))
    mt, mb = int(mar.get(W + "top")), int(mar.get(W + "bottom"))
    usable_w = pgw - ml - mr
    usable_h = pgh - mt - mb
    facts["页面"] = f"{pgw / TWIP_PER_CM:.1f}×{pgh / TWIP_PER_CM:.1f}cm"
    facts["可用"] = f"{usable_w / TWIP_PER_CM:.1f}×{usable_h / TWIP_PER_CM:.1f}cm"

    total_h = 0.0                 # 累计高度（twips），用于预测页数
    page_marks = []
    for ti, tbl in enumerate(body.iter(W + "tbl"), 1):
        grid = [int(g.get(W + "w")) for g in tbl.iter(W + "gridCol") if g.get(W + "w")]
        if not grid:              # 没有 tblGrid 时退回 tblW
            tw = tbl.find(W + "tblPr/" + W + "tblW")
            grid = [int(tw.get(W + "w"))] if tw is not None and tw.get(W + "w") else []
        tw_sum = sum(grid)
        pad = 108 * 2             # 单元格左右默认边距 0.19cm ≈ 108 twips ×2

        rows = tbl.findall(W + "tr")
        hdr = rows[0].find(W + "trPr/" + W + "tblHeader") if rows else None
        over_w, narrow, clip = 0, 0, []
        th = 0.0
        for ri, tr in enumerate(rows, 1):
            trh = tr.find(W + "trPr/" + W + "trHeight")
            rule = trh.get(W + "hRule") if trh is not None else "auto"
            hval = int(trh.get(W + "val")) if trh is not None and trh.get(W + "val") else 0
            need = 0.0
            ci = 0
            for tc in tr.findall(W + "tc"):
                if ci >= len(grid):
                    break
                gs = tc.find(W + "tcPr/" + W + "gridSpan")
                span = int(gs.get(W + "val")) if gs is not None and gs.get(W + "val") else 1
                s = _txt(tc).replace("\n", " ")
                sz = _sz(tc, 21)
                avail = max(sum(grid[ci:ci + span]) - pad, 40)
                lines = max(1, math.ceil(_text_w_pt(s, sz) * TWIP_PER_PT / avail))
                need = max(need, lines * sz / 2.0 * 1.32 * TWIP_PER_PT)
                ci += span
            use = hval if (rule == "exact" and hval) else max(hval, need)
            # atLeast 时 Word 会自动把行撑高，不会切字；只有 exact 才会截断
            if rule == "exact" and hval and need > hval * 1.06:
                clip.append(f"第{ri}行文字需 {need / TWIP_PER_PT:.0f}pt 高，设定 {hval / TWIP_PER_PT:.0f}pt")
            th += use
        if tw_sum > usable_w + 20:
            over_w = tw_sum - usable_w
            bad.append(f"表{ti} 超页宽 {over_w / TWIP_PER_CM:.1f}cm（表宽 {tw_sum / TWIP_PER_CM:.1f}cm > 可用 {usable_w / TWIP_PER_CM:.1f}cm）")
        if tw_sum < usable_w * 0.85 and len(rows) >= 4:
            narrow = 1
            bad.append(f"表{ti} 只占可用宽度的 {tw_sum / usable_w * 100:.0f}%，打印出来左边留白一条")
        if clip:
            bad.append(f"表{ti} 有 {len(clip)} 行行高不够：" + "；".join(clip[:3]))
        pages = th / usable_h
        if pages > 1.05 and hdr is None:
            bad.append(f"表{ti} 跨 {math.ceil(pages)} 页却未设重复表头（w:tblHeader），后几页没有标题行")
        total_h += th
        out.append({
            "表": ti, "行数": len(rows), "列数": len(grid),
            "表宽cm": round(tw_sum / TWIP_PER_CM, 1),
            "占可用宽%": round(tw_sum / usable_w * 100),
            "表高cm": round(th / TWIP_PER_CM, 1),
            "跨页": "是" if pages > 1.05 else "否",
            "重复表头": "是" if hdr is not None else "否",
        })
        page_marks.append(round(total_h / usable_h, 2))

    pages = max(1, math.ceil(total_h / usable_h)) if total_h else 1
    facts["预测页数"] = f"{pages} 页（表格累计高 {total_h / TWIP_PER_CM:.1f}cm ÷ 每页 {usable_h / TWIP_PER_CM:.1f}cm）"
    if not out:
        bad.append("文档里没有表格")
    return facts, out, bad


# 纵向基准：A3 29.7×42.0、A4 21.0×29.7、A2 42.0×59.4；横向前后交换
PAPER_CM = {8: (29.7, 42.0), 9: (21.0, 29.7), 66: (42.0, 59.4)}


def check_xlsx(path):
    from openpyxl import load_workbook

    bad, facts, out = [], {}, []
    wb = load_workbook(path)
    for ws in wb.worksheets:
        ps = ws.page_setup
        paper = int(ps.paperSize or 9)
        pw, ph = PAPER_CM.get(paper, PAPER_CM[9])
        land = (ps.orientation or "portrait") == "landscape"
        if land:
            pw, ph = ph, pw
        m = ws.page_margins
        ml = (m.left or 0.7) * 2.54
        mr = (m.right or 0.7) * 2.54
        mt = (m.top or 0.75) * 2.54
        mb = (m.bottom or 0.75) * 2.54
        usable_w = pw - ml - mr
        usable_h = ph - mt - mb

        total_cm = sum((d.width or 8.43) for d in ws.column_dimensions.values()) * 0.185
        fit_w = int(ps.fitToWidth or 0)
        fit_h = int(ps.fitToHeight or 0)
        fitpage = bool(ws.sheet_properties.pageSetUpPr and ws.sheet_properties.pageSetUpPr.fitToPage)
        title = ws.print_title_rows

        # 行数估算：按平均行高 15pt 折算（Excel 默认 15pt ≈ 0.53cm）
        avg = 0.53
        try:
            hs = [d.height for d in ws.row_dimensions.values() if d.height]
            if hs:
                avg = sum(hs) / len(hs) * 2.54 / 72
        except Exception:
            pass
        rows_total = ws.max_row
        rows_per_page = max(1, int(usable_h / max(avg, 0.3)))

        if not fitpage or (not fit_w and not fit_h):
            pages_w = math.ceil(total_cm / usable_w)
            if pages_w > 1:
                bad.append(f"[{ws.title}] 未设缩放，表宽 {total_cm:.0f}cm ÷ 可用 {usable_w:.0f}cm = 横向 {pages_w} 页，"
                           f"且未指定 fitToWidth，右侧列会被切到另一页")
            scale = 1.0
        else:
            pages_w = max(fit_w, 1)
            # Excel 只缩小不放大：算出 >100% 即视为 100%
            scale = min(1.0, usable_w * pages_w / max(total_cm, 0.1))
            if scale < 0.45:
                bad.append(f"[{ws.title}] 缩放到 {scale * 100:.0f}% 才装得下（表宽 {total_cm:.0f}cm / {pages_w} 页宽），"
                           f"9pt 字会打成 {9 * scale:.1f}pt，实际不可读")

        if rows_total > rows_per_page * 1.05 and not title:
            bad.append(f"[{ws.title}] 约 {math.ceil(rows_total / rows_per_page)} 页却未设重复表头（print_title_rows）")

        out.append({
            "表": ws.title, "纸张": f"{'A3' if paper == 8 else 'A4' if paper == 9 else 'A2'}"
                                     f"{'横' if land else '纵'}",
            "表宽cm": round(total_cm), "可用宽cm": round(usable_w, 1),
            "横向页数": pages_w, "缩放%": round(scale * 100),
            "行数": rows_total, "预计页数": math.ceil(rows_total / rows_per_page),
            "重复表头": title or "—",
        })
    facts["页签"] = "、".join(f"{d['表']}({d['纸张']})" for d in out)
    return facts, out, bad


def main():
    ap = argparse.ArgumentParser(description="docx/xlsx 排版几何校验")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("-o", "--output", "--out", dest="out", default=None, help="报告写 xlsx")
    a = ap.parse_args()

    files = []
    for p in a.paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "**", "*.docx"), recursive=True))
            files += sorted(glob.glob(os.path.join(p, "**", "*.xlsx"), recursive=True))
        else:
            files.append(p)
    files = [f for f in files if not os.path.basename(f).startswith("~$")]

    allrows, nfail = [], 0
    for f in files:
        name = os.path.basename(f)
        try:
            if f.endswith(".docx"):
                facts, rows, bad = check_docx(f)
            elif f.endswith(".xlsx"):
                facts, rows, bad = check_xlsx(f)
            else:
                continue
        except Exception as e:                      # 单个文件坏了不影响其余
            print(f"✗ {name}：解析失败 {e}")
            nfail += 1
            continue
        print(f"{'✓' if not bad else '✗'} {name}")
        for k, v in facts.items():
            print(f"    {k}：{v}")
        for r in rows:
            allrows.append({"文件": name, **r, "问题": ""})
            print("    · " + "  ".join(f"{k}={v}" for k, v in r.items() if k != "表"))
        for b in bad[:6]:
            print("    ✗ " + b)
            allrows.append({"文件": name, "问题": b})
        if bad:
            nfail += 1

    if a.out:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        wb = Workbook()
        ws = wb.active
        ws.title = "排版体检"
        # 固定列序，docx 与 xlsx 两套字段并成一列，不按出现顺序排（否则同一列东一块西一块）
        ORDER = ["文件", "表", "纸张", "行数", "列数", "表宽cm", "可用宽cm",
                 "占可用宽%", "横向页数", "缩放%", "表高cm", "预计页数",
                 "跨页", "重复表头", "问题"]
        cols = [k for k in ORDER if any(k in r for r in allrows)]
        cols += [k for r in allrows for k in r if k not in cols]
        ws.append(cols)
        for c in range(1, len(cols) + 1):
            cell = ws.cell(1, c)
            cell.font = Font(bold=True, size=9)
            cell.fill = PatternFill("solid", fgColor="D9E2F3")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            wmap = {"文件": 34, "问题": 56, "表": 18, "纸张": 10, "重复表头": 10}
            ws.column_dimensions[cell.column_letter].width = wmap.get(cols[c - 1], 11)
        for r in allrows:
            ws.append([r.get(k, "") for k in cols])
        try:                                  # 报告自己也按 A3 横向一页宽打
            import plan_engine as pe
            pe.print_setup(ws, title_row=1, paper="A3", orient="landscape", margin=0.6)
        except Exception:
            pass
        wb.save(a.out)
        print("→", a.out)

    print(f"\n共 {len(files)} 个文件，FAIL {nfail} 个")
    return 1 if nfail else 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
