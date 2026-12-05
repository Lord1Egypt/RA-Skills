# -*- coding: utf-8 -*-
"""跨格式一致性核对：确认 Excel / Word 横道图 / Word 数据表 / Project XML / CSV
对同一批任务给出的开工、完工日期完全一致。

用法：
    python3 verify_formats.py 交付目录
    python3 verify_formats.py --xlsx a.xlsx --docx b.docx --xml c.xml --csv d.csv

退出码 0 = 一致；1 = 存在不一致（明细打印在 stdout）。
"""
import argparse
import csv
import glob
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
P = "{http://schemas.microsoft.com/project}"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 横道图行首带 ▶◆◇ 之类的层级/关键标记，Project 里也可能带缩进；
# 不剥掉就永远对不上名，只剩极少数恰好同名的能比——等于只核了 1 项就宣布全对。
MARK = re.compile(r"^[\s◆◇◀▶●○■□▲△★☆▪▫·\-—_]+")


def norm(name):
    return MARK.sub("", (name or "")).strip()


def _cell_text(tc):
    return "".join(t.text or "" for t in tc.iter(W + "t")).strip()


def read_docx(path):
    """返回 {工作名称: (开始, 结束)}。

    先由表头定位"工作名称"所在列（横道图在第 2 列、数据表在第 3 列），
    再由日期单元格定位起止列，避免把"紧前工序"这种长文本误当名称。
    """
    doc = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    out = {}
    for tbl in doc.iter(W + "tbl"):
        rows = [[_cell_text(tc) for tc in tr.iter(W + "tc")] for tr in tbl.iter(W + "tr")]
        if not rows:
            continue
        # 表头可能不在第 1 行（手册表单首行是通栏的表名），逐行找"名称"列
        name_col = 1
        for cells in rows:
            hit = next((i for i, c in enumerate(cells)
                        if "名称" in c.replace("\n", "")
                        and "项目" not in c and "表格" not in c), None)
            if hit is not None:
                name_col = hit
                break
        for cells in rows:
            date_idx = [i for i, c in enumerate(cells) if DATE.match(c)]
            if len(date_idx) < 2 or name_col >= len(cells):
                continue
            name = cells[name_col]
            if name and not DATE.match(name) and "名称" not in name and "表格" not in name:
                out.setdefault(norm(name), (cells[date_idx[0]], cells[date_idx[1]]))
    return out


def read_xlsx(path):
    """返回 {工作名称: (开始, 结束)}。

    按表头定位列，不写死列号——总进度计划加了「任务编号」列之后，
    名称从第 2 列挪到第 3 列，写死索引会整表读空而静默判"0 项"。
    """
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb["总进度计划"] if "总进度计划" in wb.sheetnames else wb.worksheets[0]

    rows = list(ws.iter_rows(min_row=1, max_row=min(ws.max_row, 8), values_only=True))
    name_c = start_c = end_c = None
    for cells in rows:
        heads = [str(c).replace("\n", "") if c is not None else "" for c in cells]
        for i, h in enumerate(heads):
            if name_c is None and "名称" in h and "表格" not in h:
                name_c = i
            if start_c is None and h in ("开始", "计划开始", "计划开始日期"):
                start_c = i
            if end_c is None and h in ("结束", "计划完成", "计划结束", "完成"):
                end_c = i
        if None not in (name_c, start_c, end_c):
            break
    if None in (name_c, start_c, end_c):
        return {}

    out = {}
    for row in ws.iter_rows(min_row=1, values_only=True):
        if not row:
            continue
        need = max(name_c, start_c, end_c)
        if len(row) <= need:
            continue
        name, ds, de = row[name_c], row[start_c], row[end_c]
        if isinstance(name, str) and isinstance(ds, str) and isinstance(de, str) \
                and DATE.match(ds) and DATE.match(de):
            out[norm(name)] = (ds, de)
    return out


def read_xml(path):
    root = ET.parse(path).getroot()
    out = {}
    for t in root.findall(f".//{P}Task"):
        if t.findtext(f"{P}Summary") == "1":
            continue
        name = t.findtext(f"{P}Name")
        s, f = t.findtext(f"{P}Start"), t.findtext(f"{P}Finish")
        if name and s and f:
            out[norm(name)] = (s.split("T")[0], f.split("T")[0])
    return out


def read_csv(path):
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n = row.get("工作名称")
            s = row.get("计划开始")
            e = row.get("计划完成")
            if n and s and e:
                out[norm(n)] = (s, e)
    return out


def main():
    ap = argparse.ArgumentParser(description="跨格式日期一致性核对")
    ap.add_argument("dir", nargs="?", help="交付目录（自动识别各格式文件）")
    ap.add_argument("--xlsx")
    ap.add_argument("--docx", action="append", default=[])
    ap.add_argument("--xml")
    ap.add_argument("--csv")
    args = ap.parse_args()

    src = {}
    if args.dir:
        d = args.dir
        for f in glob.glob(os.path.join(d, "*.xlsx")):
            if "六参数" not in f and ("四级计划" in f or "五级计划" in f):
                src["Excel"] = read_xlsx(f)
        for f in glob.glob(os.path.join(d, "*.docx")):
            src[os.path.basename(f).split("-")[-1].replace(".docx", "")] = read_docx(f)
        for f in glob.glob(os.path.join(d, "*.xml")):
            src["Project"] = read_xml(f)
        for f in glob.glob(os.path.join(d, "*.csv")):
            src["CSV"] = read_csv(f)
    else:
        if args.xlsx:
            src["Excel"] = read_xlsx(args.xlsx)
        for f in args.docx:
            src[os.path.basename(f)] = read_docx(f)
        if args.xml:
            src["Project"] = read_xml(args.xml)
        if args.csv:
            src["CSV"] = read_csv(args.csv)

    if len(src) < 2:
        print("至少需要两种格式才能比对", file=sys.stderr)
        return 1

    # 交付格式粒度不同：总进度计划（Word/Excel）编到分部，CSV/Project 是明细。
    # 折叠行的名字（"1#楼 主体结构"）在明细里根本不存在（明细是"1#楼 主体结构 7层"），
    # 跨粒度比名只会得到"共有 1 项"或大面积覆盖不足。所以先按重合度分组，组内比。
    names = list(src)
    parent = {k: k for k in names}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def jac(a, b):
        sa, sb = set(src[a]), set(src[b])
        return len(sa & sb) / max(1, len(sa | sb))

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if jac(names[i], names[j]) > 0.5:
                parent[find(names[i])] = find(names[j])

    groups = {}
    for k in names:
        groups.setdefault(find(k), []).append(k)

    print("参与核对：" + "　".join(f"{k}={len(v)}项" for k, v in src.items()))
    print("按粒度分组：" + " ｜ ".join("{" + "、".join(g) + "}" for g in groups.values()))

    bad_total = 0
    for g in groups.values():
        if len(g) < 2:
            print(f"  · {g[0]} 单独成组（{len(src[g[0]])} 项），无可比对象——不判通过，"
                  f"请确认是否漏导其它格式")
            continue
        ref_name = "Excel" if "Excel" in g else max(g, key=lambda k: len(src[k]))
        ref = set(src[ref_name])
        keys = set.intersection(*[set(src[k]) for k in g])
        thin = [(k, len(set(src[k]) & ref) / max(len(ref), 1))
                for k in g if k != ref_name]
        thin = [(k, c) for k, c in thin if c < 0.95]
        print(f"  〔{'、'.join(g)}〕基准 {ref_name} {len(ref)} 项，共有 {len(keys)} 项")
        if thin:
            print("  ✗ 同源覆盖不足（未覆盖基准 " + ref_name + " 的 95%）："
                  + "　".join(f"{k} 仅 {c:.0%}" for k, c in thin))
            print("    这不是日期不一致，而是该格式名称/表头变了导致大部分行没读到。"
                  "没对上的行不能算通过。")
            return 1
        bad = 0
        for name in sorted(keys):
            vals = {k: src[k][name] for k in g}
            if len(set(vals.values())) > 1:
                bad += 1
                detail = "；".join(f"{k} {ss}~{ee}" for k, (ss, ee) in vals.items())
                print(f"  ✗ {name}：{detail}")
        if bad:
            print(f"  ✗ 本组不一致 {bad} 项")
            bad_total += bad
        else:
            print(f"  ✓ 本组 {len(keys)} 项日期一致")

    if bad_total:
        print(f"\n✗ 合计不一致 {bad_total} 项")
        return 1
    print("\n✓ 各格式日期完全一致（按同粒度分组比对）")
    return 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
