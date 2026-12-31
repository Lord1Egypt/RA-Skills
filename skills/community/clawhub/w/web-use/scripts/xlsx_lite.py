#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xlsx_lite — 纯标准库 xlsx 读写（不需要 openpyxl / pandas）。

导出工具常跑在没有 pip 权限的内网机器上，用标准库 `zipfile` + `xml` 直接拼/解 xlsx
是最稳的选择。本模块提供三个入口：

    read_xlsx(path_or_bytes)          -> (headers, rows)      读（仅第一个 sheet）
    write_xlsx(path, headers, rows)   -> path                 写（单 sheet）
    write_xlsx_sheets(path, sheets)   -> path                 写（多 sheet）

设计要点：
- 写入用 **inlineStr**（字符串直接内联），不依赖 sharedStrings，结构最简单。
- sheet XML 先流式写入临时文件再打包进 zip，10 万行也不会把内存撑爆。
- 读取兼容 sharedStrings / inlineStr / 数字 / 空单元格。
- 所有单元格统一按字符串处理（导出场景够用，且避免日期/科学计数法被二次解释）。

自测：python3 xlsx_lite.py --selftest
"""
import os
import re
import shutil
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_PKG_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_MAX_SHEET_NAME = 31  # Excel 限制：sheet 名最长 31 字符


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------
def xml_escape(s):
    """XML 转义（含引号，属性值与文本节点均安全）。"""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def col_letter(n):
    """1-based 列号 -> Excel 列字母：1=A，27=AA。"""
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def col_index(col):
    """Excel 列字母 -> 0-based 下标：A=0，AA=26。"""
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def safe_sheet_name(name, index=1, used=None):
    """裁剪 sheet 名到 Excel 允许的范围，去掉非法字符并保证唯一。

    Excel 限制：长度 <= 31，且不含 : \\ / ? * [ ]
    """
    used = used if used is not None else set()
    base = re.sub(r"[:\\/?*\[\]]", "_", str(name or "").strip()) or "Sheet%d" % index
    base = base[:_MAX_SHEET_NAME]
    cand, i = base, 1
    while cand in used:
        suffix = "_%d" % i
        cand = base[:_MAX_SHEET_NAME - len(suffix)] + suffix
        i += 1
    used.add(cand)
    return cand


def _cell_xml(col, rownum, text):
    """内联字符串单元格（去掉首尾空白，保留中间空白）。"""
    text = str(text if text is not None else "").strip()
    return ('<c r="%s%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (col_letter(col), rownum, xml_escape(text)))


def _sheet_xml(headers, rows):
    """生成 worksheet XML 字符串（表头 + 数据行）。"""
    ncol = max(len(headers), 1)
    last_row = len(rows) + 1
    dimension = "A1:%s%d" % (col_letter(ncol), last_row) if last_row >= 1 else "A1"
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
           '<dimension ref="%s"/>' % dimension,
           '<sheetData>', '<row r="1">']
    for c in range(ncol):
        out.append(_cell_xml(c + 1, 1, headers[c] if c < len(headers) else ""))
    out.append('</row>')
    for i, row in enumerate(rows, start=2):
        out.append('<row r="%d">' % i)
        for c in range(ncol):
            out.append(_cell_xml(c + 1, i, row[c] if c < len(row) else ""))
        out.append('</row>')
    out.append('</sheetData></worksheet>')
    return "".join(out)


# ---------------------------------------------------------------------------
# 写
# ---------------------------------------------------------------------------
def write_xlsx(path, headers, rows, sheet_name="Sheet1"):
    """写出单 sheet xlsx。headers: [str]；rows: [[str]]。返回 path。

    大表格场景：先流式写 sheet XML 到临时文件，再读进 zip，避免内存里堆巨型字符串。
    """
    return write_xlsx_sheets(path, [(sheet_name, headers, rows)])


def write_xlsx_sheets(path, sheets, stream_threshold=20000):
    """写出多 sheet xlsx。sheets: [(sheet_name, headers, rows), ...]。返回 path。

    行数超过 stream_threshold 的 sheet 走临时文件流式写入，其余直接在内存拼 XML。
    """
    tmp_paths = []
    try:
        parts = []  # [(sheet_name, sheet_id, xml_bytes)]
        used_names = set()
        for idx, (name, headers, rows) in enumerate(sheets, start=1):
            safe = safe_sheet_name(name, idx, used_names)
            xml = _sheet_xml(headers, rows)
            if len(rows) > stream_threshold:
                fd, tmp = tempfile.mkstemp(suffix=".sheet.xml")
                tmp_paths.append(tmp)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(xml)
                with open(tmp, "rb") as f:
                    xml_bytes = f.read()
            else:
                xml_bytes = xml.encode("utf-8")
            parts.append((safe, idx, xml_bytes))

        sheets_xml = "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (n, i, i)
                             for n, i, _ in parts)
        rels_xml = "".join(
            '<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, _PKG_REL, i)
            for _, i, _ in parts)
        overrides = "".join(
            '<Override PartName="/xl/worksheets/sheet%d.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i
            for _, i, _ in parts)

        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            + overrides + '</Types>')
        rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/>' % _PKG_REL
            + '</Relationships>')
        workbook = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets>%s</sheets></workbook>' % sheets_xml)
        workbook_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + rels_xml + '</Relationships>')

        _ensure_parent(path)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", content_types)
            z.writestr("_rels/.rels", rels)
            z.writestr("xl/workbook.xml", workbook)
            z.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
            for _, i, xml_bytes in parts:
                z.writestr("xl/worksheets/sheet%d.xml" % i, xml_bytes)
    finally:
        for p in tmp_paths:
            try:
                os.remove(p)
            except OSError:
                pass
    return path


def _ensure_parent(path):
    d = os.path.dirname(os.path.abspath(path))
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------------------
# 读
# ---------------------------------------------------------------------------
def _cell_value(c, shared):
    t = c.get("t")
    if t == "inlineStr":
        return "".join(x.text or "" for x in c.iter(_NS + "t"))
    el = c.find(_NS + "v")
    if el is None or el.text is None:
        return ""
    if t == "s":
        try:
            return shared[int(el.text)]
        except (ValueError, IndexError):
            return el.text
    return el.text


def _sheet_names_in_zf(zf):
    """从 workbook.xml 读工作表名字列表（顺序即 Excel 显示顺序）。"""
    try:
        root = ET.fromstring(zf.read("xl/workbook.xml"))
    except (KeyError, ET.ParseError):
        return []
    return [s.get("name", "") for s in root.iter(_NS + "sheet")]


def _target_by_name(zf, name):
    """工作表名字 -> worksheet 部件路径：workbook.xml(name->rId) + .rels(rId->Target)。"""
    try:
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
    except (KeyError, ET.ParseError):
        return None
    rid = None
    for s in wb.iter(_NS + "sheet"):
        if s.get("name") == name:
            rid = s.get("{%s}id" % _PKG_REL) or s.get("id")
            break
    if not rid:
        return None
    try:
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    except (KeyError, ET.ParseError):
        return None
    for rel in rels:
        if rel.get("Id") == rid:
            tgt = (rel.get("Target") or "").lstrip("/")
            return tgt if tgt.startswith("xl/") else "xl/" + tgt.lstrip("./")
    return None


def _pick_sheet(zf, names, cand, sheet):
    """sheet 参数支持 int 下标与 str 表名；名字匹配失败回退第一个表，不抛异常。"""
    if isinstance(sheet, int):
        return cand[sheet] if 0 <= sheet < len(cand) else cand[0]
    target = _target_by_name(zf, sheet)
    if target and target in names:
        return target
    try:
        idx = _sheet_names_in_zf(zf).index(sheet)
    except ValueError:
        idx = -1
    return cand[idx] if 0 <= idx < len(cand) else cand[0]


def read_xlsx(path_or_bytes, sheet=0):
    """读取 xlsx，返回 (headers, rows)。支持文件路径或 bytes。

    sheet: 工作表**下标**（默认第一个；目录顺序按 namelist 排序，通常即 Excel 显示顺序），
           也可以直接给**工作表名字**（str，2026-09-29 修复；此前传名字会 TypeError）。
    第一行视为表头；缺失单元格补空串；列顺序按列字母排序（A, B, ... AA）。
    传名字找不到时回退到第一个 sheet（不抛异常，便于下游兜底）。
    """
    if isinstance(path_or_bytes, (bytes, bytearray)):
        import io
        zf = zipfile.ZipFile(io.BytesIO(bytes(path_or_bytes)))
    else:
        zf = zipfile.ZipFile(path_or_bytes)
    try:
        names = zf.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.iter(_NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(_NS + "t")))
        cand = sorted(n for n in names if n.startswith("xl/worksheets/sheet"))
        if not cand:
            raise ValueError("xlsx 中未找到 worksheet: %s" % names)
        sheet_name = _pick_sheet(zf, names, cand, sheet)
        root = ET.fromstring(zf.read(sheet_name))
        rows_out = []
        for row in root.iter(_NS + "row"):
            cells = {}
            for c in row.findall(_NS + "c"):
                ref = c.get("r", "")
                col = "".join(ch for ch in ref if ch.isalpha())
                if col:
                    cells[col] = _cell_value(c, shared)
            rows_out.append(cells)
    finally:
        zf.close()
    if not rows_out:
        return [], []
    col_order = []
    for cells in rows_out:
        for col in cells:
            if col not in col_order:
                col_order.append(col)
    col_order.sort(key=col_index)
    headers = [rows_out[0].get(c, "") for c in col_order]
    data = [[cells.get(c, "") for c in col_order] for cells in rows_out[1:]]
    return headers, data


def read_sheet_names(path_or_bytes):
    """返回工作表名列表（按 sheetId 顺序）。"""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        import io
        zf = zipfile.ZipFile(io.BytesIO(bytes(path_or_bytes)))
    else:
        zf = zipfile.ZipFile(path_or_bytes)
    try:
        root = ET.fromstring(zf.read("xl/workbook.xml"))
        return [s.get("name", "") for s in root.iter(_NS + "sheet")]
    finally:
        zf.close()


def column_values(headers, rows, name, fuzzy=False):
    """按表头名取一列的值（用于从导出结果里回读唯一标识做校验）。

    name: 精确列名；fuzzy=True 时退化为子串匹配。
    """
    idx = None
    for i, h in enumerate(headers):
        if str(h).strip() == name:
            idx = i
            break
    if idx is None and fuzzy:
        for i, h in enumerate(headers):
            if name in str(h):
                idx = i
                break
    if idx is None:
        return []
    return [str(r[idx]).strip() if idx < len(r) else "" for r in rows]


# ---------------------------------------------------------------------------
# 自测
# ---------------------------------------------------------------------------
def _selftest():
    tmpdir = tempfile.mkdtemp(prefix="xlsx_lite_")
    try:
        p = os.path.join(tmpdir, "t.xlsx")
        headers = ["编号", "标题", "状态", "备注"]
        rows = [["1", "含 <标签> & 符号", "待回应", "a b"],
                ["2", "第二行", "已关闭", ""]]
        write_xlsx(p, headers, rows, sheet_name="Sheet1")
        h2, r2 = read_xlsx(p)
        assert h2 == headers, h2
        assert r2 == rows, r2

        p2 = os.path.join(tmpdir, "m.xlsx")
        write_xlsx_sheets(p2, [("视图A", headers, rows), ("非法/名:称*", headers, rows[:1])])
        assert read_sheet_names(p2) == ["视图A", "非法_名_称_"], read_sheet_names(p2)
        h3, r3 = read_xlsx(open(p2, "rb").read())
        assert h3 == headers and len(r3) == 2

        assert column_values(headers, rows, "编号") == ["1", "2"]
        assert col_letter(1) == "A" and col_letter(27) == "AA" and col_index("AA") == 26
        print("xlsx_lite selftest OK ->", p)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
