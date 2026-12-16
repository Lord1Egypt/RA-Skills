#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把采集结果 JSON 写成合规的 .xlsx 工作簿（零第三方依赖）。

只依赖 Python 标准库（zipfile + 手写 OOXML），不需要 openpyxl / xlsxwriter / pandas，
也不需要联网 pip install。任何装了 python3（3.6+）的环境都能直接跑。

用法：
    python3 scripts/build_xlsx.py records.json
    python3 scripts/build_xlsx.py records.json --out 海外社媒数据.xlsx --report report.json
    cat records.json | python3 scripts/build_xlsx.py - --out out.xlsx

输入 schema：
{
  "sheets": [
    {
      "name": "作品数据",
      "columns": [
        {"key": "platform", "header": "平台"},
        {"key": "title",    "header": "标题／正文"},
        {"key": "post_url", "header": "作品链接", "type": "link"},
        {"key": "post_id",  "header": "作品ID",   "type": "text"}
      ],
      "rows": [{"platform": "tiktok", "title": "...", "post_url": "https://..."}]
    }
  ]
}

type 可选值：
  link   —— 必须写成真正的超链接对象；非 http(s) 或为空则留空并计入缺失
  text   —— 强制文本格式（ID 类字段用它，避免变成科学计数法或数字）
  number —— 仅当接口返回真实数字时按数值写入
  缺省   —— 有值即按文本安全写入；真实数字按数值写入

硬规则（与 references/output-contract.md 对齐）：
  1. 缺失值留空，绝不填 0；接口返回的真实 0 保留为 0
  2. 所有文本以 inlineStr 写入，公式注入在文件结构上不可能发生
  3. 超链接只接受 http/https，且必须与该行记录对应；不猜 URL、不用媒体地址冒充作品页
  4. 保存后重新读取工作簿，抽查首条/中间/末条链接与行是否错位
"""

import argparse
import json
import os
import re
import sys
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

SHEET_NAME_MAX = 31
CELL_TEXT_MAX = 32767  # Excel 单元格文本硬上限
_INVALID_SHEET_CHARS = re.compile(r"[\[\]:*?/\\]")
_XML_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_ID_KEY_HINT = re.compile(r"(^|_)(id|ids|secuid|restid|channelid|code|postid|tweetid|videoid)$", re.I)

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_HYPERLINK = NS_REL + "/hyperlink"
REL_WORKSHEET = NS_REL + "/worksheet"
REL_STYLES = NS_REL + "/styles"
REL_OFFICE_DOC = NS_REL + "/officeDocument"
CT = "application/vnd.openxmlformats-officedocument.spreadsheetml"

# 样式索引，须与 styles_xml() 中 cellXfs 顺序一致
S_DEFAULT, S_HEADER, S_LINK, S_TEXT, S_TEXT_WRAP = 0, 1, 2, 3, 4


def die(msg: str) -> None:
    print("Error: " + msg, file=sys.stderr)
    raise SystemExit(1)


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def col_letter(idx: int) -> str:
    """1 -> A, 27 -> AA"""
    out = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        out = chr(65 + rem) + out
    return out


def clean(s: str) -> str:
    """去掉 XML 1.0 不允许出现的控制字符。"""
    return _XML_ILLEGAL.sub("", s)


def attr(s: Any) -> str:
    """XML 属性值转义（含双引号）。"""
    return xml_escape(clean(str(s)), {'"': "&quot;"})


def cell_text(val: Any) -> str:
    """任意值转成可写进 <t> 的文本。"""
    if val is None:
        return ""
    s = val if isinstance(val, str) else str(val)
    return xml_escape(clean(s[:CELL_TEXT_MAX]))


def is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def num_text(val: Any) -> str:
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return repr(val) if isinstance(val, float) else str(val)


def valid_link(val: Any) -> bool:
    if not isinstance(val, str):
        return False
    val = val.strip()
    if not val:
        return False
    try:
        p = urlparse(val)
    except ValueError:
        return False
    return p.scheme in ("http", "https") and bool(p.hostname) and p.username is None and p.password is None


def normalize_col(col: Dict[str, Any]) -> Dict[str, Any]:
    key = str(col.get("key") or "").strip()
    if not key:
        die("列定义缺少 key")
    ctype = str(col.get("type") or "").strip().lower()
    if not ctype:
        ctype = "text" if _ID_KEY_HINT.search(key) else "auto"
    if ctype not in ("link", "text", "number", "auto"):
        die("不支持的列 type: %s（可选 link/text/number/auto）" % ctype)
    return {"key": key, "header": str(col.get("header") or key), "type": ctype}


def sanitize_sheet_name(name: str, used: List[str]) -> str:
    base = _INVALID_SHEET_CHARS.sub("_", str(name or "Sheet")).strip() or "Sheet"
    base = base[:SHEET_NAME_MAX]
    candidate, i = base, 2
    while candidate in used:
        suffix = "_%d" % i
        candidate = base[: SHEET_NAME_MAX - len(suffix)] + suffix
        i += 1
    used.append(candidate)
    return candidate


# --------------------------------------------------------------------------- #
# OOXML 片段
# --------------------------------------------------------------------------- #
def styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="' + NS_MAIN + '">'
        '<fonts count="3">'
        '<font><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>'
        '<font><u/><sz val="11"/><color rgb="FF0563C1"/><name val="Calibri"/><family val="2"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid">'
        '<fgColor rgb="FF2F5597"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" '
        'applyFont="1" applyFill="1" applyAlignment="1">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" '
        'applyNumberFormat="1" applyAlignment="1">'
        '<alignment vertical="top" wrapText="1"/></xf>'
        '</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )


def sheet_xml(
    header_cells: List[str],
    body_rows: List[List[Tuple[str, Any, int]]],
    widths: List[int],
    ncols: int,
    hyperlinks: List[Tuple[str, str]],
    filter_ref: Optional[str],
) -> str:
    """body_rows 每行是 [(kind, value, style)]，kind 取 'str' | 'num' | 'blank'。"""
    total_rows = len(body_rows) + 1
    dim = "A1:%s%d" % (col_letter(max(ncols, 1)), max(total_rows, 1))

    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="%s" xmlns:r="%s">' % (NS_MAIN, NS_REL),
           '<dimension ref="%s"/>' % dim,
           '<sheetViews><sheetView workbookViewId="0">'
           '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
           '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>'
           '</sheetView></sheetViews>',
           '<sheetFormatPr defaultRowHeight="15"/>']

    if widths:
        out.append("<cols>")
        for i, w in enumerate(widths, start=1):
            out.append('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i, i, w))
        out.append("</cols>")

    out.append("<sheetData>")
    head = ['<row r="1" ht="24" customHeight="1">']
    for i, text in enumerate(header_cells, start=1):
        head.append('<c r="%s1" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                    % (col_letter(i), S_HEADER, cell_text(text)))
    head.append("</row>")
    out.append("".join(head))

    for r_idx, row in enumerate(body_rows, start=2):
        cells = ['<row r="%d">' % r_idx]
        for c_idx, (kind, val, style) in enumerate(row, start=1):
            if kind == "blank":
                continue  # 缺失留空：整格不写，不给默认值
            ref = "%s%d" % (col_letter(c_idx), r_idx)
            if kind == "num":
                cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, num_text(val)))
            else:
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (ref, style, cell_text(val)))
        cells.append("</row>")
        out.append("".join(cells))
    out.append("</sheetData>")

    if filter_ref:
        out.append('<autoFilter ref="%s"/>' % filter_ref)
    if hyperlinks:
        out.append("<hyperlinks>")
        for i, (ref, _target) in enumerate(hyperlinks, start=1):
            out.append('<hyperlink ref="%s" r:id="rId%d"/>' % (ref, i))
        out.append("</hyperlinks>")
    out.append('<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" '
               'header="0.3" footer="0.3"/>')
    out.append("</worksheet>")
    return "".join(out)


def sheet_rels_xml(hyperlinks: List[Tuple[str, str]]) -> str:
    rels = "".join(
        '<Relationship Id="rId%d" Type="%s" Target="%s" TargetMode="External"/>'
        % (i, REL_HYPERLINK, attr(target))
        for i, (_ref, target) in enumerate(hyperlinks, start=1)
    )
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="%s">%s</Relationships>' % (NS_PKG_REL, rels))


def content_types_xml(nsheets: int) -> str:
    parts = [
        '<Override PartName="/xl/workbook.xml" ContentType="%s.sheet.main+xml"/>' % CT,
        '<Override PartName="/xl/styles.xml" ContentType="%s.styles+xml"/>' % CT,
    ]
    for i in range(1, nsheets + 1):
        parts.append('<Override PartName="/xl/worksheets/sheet%d.xml" '
                     'ContentType="%s.worksheet+xml"/>' % (i, CT))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + "".join(parts) + "</Types>")


def root_rels_xml() -> str:
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="%s">'
            '<Relationship Id="rId1" Type="%s" Target="xl/workbook.xml"/>'
            '</Relationships>' % (NS_PKG_REL, REL_OFFICE_DOC))


def workbook_xml(names: List[str]) -> str:
    sheets = "".join(
        '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (attr(n), i, i)
        for i, n in enumerate(names, start=1)
    )
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="%s" xmlns:r="%s">'
            '<bookViews><workbookView activeTab="0"/></bookViews>'
            '<sheets>%s</sheets></workbook>' % (NS_MAIN, NS_REL, sheets))


def workbook_rels_xml(nsheets: int) -> str:
    rels = "".join(
        '<Relationship Id="rId%d" Type="%s" Target="worksheets/sheet%d.xml"/>'
        % (i, REL_WORKSHEET, i) for i in range(1, nsheets + 1)
    )
    rels += ('<Relationship Id="rId%d" Type="%s" Target="styles.xml"/>'
             % (nsheets + 1, REL_STYLES))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="%s">%s</Relationships>' % (NS_PKG_REL, rels))


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def cell_for(col: Dict[str, Any], val: Any) -> Tuple[str, Any, int]:
    """把单个值映射成 (kind, value, style)。"""
    ctype = col["type"]
    if ctype == "link":
        if val in (None, ""):
            return "blank", None, S_DEFAULT
        if valid_link(val):
            return "str", None, S_LINK  # 具体 label 由调用方补
        return "blank", None, S_DEFAULT

    if val in (None, ""):
        return "blank", None, S_DEFAULT  # 缺失留空，绝不填 0

    if ctype == "number":
        return ("num", val, S_DEFAULT) if is_number(val) else ("str", val, S_TEXT)

    if ctype == "text":
        return "str", val, S_TEXT

    # auto
    if is_number(val):
        return "num", val, S_DEFAULT
    if isinstance(val, bool):
        return "str", ("TRUE" if val else "FALSE"), S_TEXT
    long_text = isinstance(val, str) and len(val) > 40
    return "str", val, (S_TEXT_WRAP if long_text else S_TEXT)


def build(spec: Dict[str, Any], out_path: str) -> Dict[str, Any]:
    sheets = spec.get("sheets")
    if not isinstance(sheets, list) or not sheets:
        die("输入缺少 sheets（至少一个工作表）")

    report: Dict[str, Any] = {"output": out_path, "sheets": [], "totalRows": 0, "links": 0}
    used_names: List[str] = []
    payload: List[Dict[str, Any]] = []

    for sheet in sheets:
        if not isinstance(sheet, dict):
            die("每个 sheets 元素必须是对象")
        raw_name = sheet.get("name") or "数据"
        rows = sheet.get("rows") or []
        cols = [normalize_col(c) for c in (sheet.get("columns") or [])]
        if not cols:
            die("工作表 %s 没有 columns 定义" % raw_name)
        if not isinstance(rows, list):
            die("工作表 %s 的 rows 必须是数组" % raw_name)

        name = sanitize_sheet_name(raw_name, used_names)
        stats = {"name": name, "rows": 0, "links": 0, "missingLinks": 0, "blankLinks": 0}
        widths = [max(8, len(c["header"]) * 2) for c in cols]
        hyperlinks: List[Tuple[str, str]] = []
        body: List[List[Tuple[str, Any, int]]] = []

        for r_idx, row in enumerate(rows, start=2):
            if not isinstance(row, dict):
                die("工作表 %s 第 %d 条记录不是对象" % (name, r_idx - 1))
            cells: List[Tuple[str, Any, int]] = []
            for c_idx, col in enumerate(cols, start=1):
                val = row.get(col["key"])

                if col["type"] == "link" and valid_link(val):
                    url = str(val).strip()
                    label = str(row.get(col["key"] + "_text") or "打开链接")
                    cells.append(("str", label, S_LINK))
                    hyperlinks.append(("%s%d" % (col_letter(c_idx), r_idx), url))
                    stats["links"] += 1
                    widths[c_idx - 1] = min(60, max(widths[c_idx - 1], len(label) + 2))
                    continue

                kind, out_val, style = cell_for(col, val)
                if kind == "blank" and col["type"] == "link":
                    # 区分「字段本身空」与「有值但不是 http(s)」
                    if val in (None, ""):
                        stats["blankLinks"] += 1
                    else:
                        stats["missingLinks"] += 1  # 不猜、不拼，留空
                cells.append((kind, out_val, style))

                if isinstance(out_val, str):
                    widths[c_idx - 1] = min(60, max(widths[c_idx - 1], len(out_val) + 2))

            body.append(cells)
            stats["rows"] += 1

        widths = [min(w, 60) for w in widths]
        filter_ref = "A1:%s%d" % (col_letter(len(cols)), stats["rows"] + 1) if stats["rows"] else None

        payload.append({
            "name": name,
            "xml": sheet_xml([c["header"] for c in cols], body, widths,
                             len(cols), hyperlinks, filter_ref),
            "rels": sheet_rels_xml(hyperlinks) if hyperlinks else None,
        })
        report["totalRows"] += stats["rows"]
        report["links"] += stats["links"]
        report["sheets"].append(stats)

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if not os.path.isdir(out_dir):
        die("输出目录不存在: %s" % out_dir)

    with zipfile.ZipFile(out_path, "x", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml(len(payload)))
        zf.writestr("_rels/.rels", root_rels_xml())
        zf.writestr("xl/workbook.xml", workbook_xml([p["name"] for p in payload]))
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml(len(payload)))
        zf.writestr("xl/styles.xml", styles_xml())
        for i, p in enumerate(payload, start=1):
            zf.writestr("xl/worksheets/sheet%d.xml" % i, p["xml"])
            if p["rels"]:
                zf.writestr("xl/worksheets/_rels/sheet%d.xml.rels" % i, p["rels"])

    report["verified"] = verify(out_path, spec)
    report["ok"] = bool(report["verified"]["fileExists"]) and bool(report["verified"]["allLinksMatched"])
    return report


def _read_sheet(zf: zipfile.ZipFile, sheet_index: int) -> Tuple[Dict[str, str], Dict[str, str], int]:
    """返回 ({单元格引用: 文本}, {单元格引用: 超链接目标}, 数据行数)。仅用标准库。"""
    from xml.etree import ElementTree as ET

    root = ET.fromstring(zf.read("xl/worksheets/sheet%d.xml" % sheet_index))

    cells: Dict[str, str] = {}
    for c in root.iter("{%s}c" % NS_MAIN):
        ref = c.get("r") or ""
        if not ref:
            continue
        if c.get("t") == "inlineStr":
            node = c.find("{%s}is/{%s}t" % (NS_MAIN, NS_MAIN))
            cells[ref] = (node.text or "") if node is not None else ""
        else:
            v = c.find("{%s}v" % NS_MAIN)
            if v is not None and v.text is not None:
                cells[ref] = v.text

    rid_target: Dict[str, str] = {}
    rels_path = "xl/worksheets/_rels/sheet%d.xml.rels" % sheet_index
    if rels_path in zf.namelist():
        rels_root = ET.fromstring(zf.read(rels_path))
        for rel in rels_root.iter("{%s}Relationship" % NS_PKG_REL):
            rid_target[rel.get("Id") or ""] = rel.get("Target") or ""

    links: Dict[str, str] = {}
    for h in root.iter("{%s}hyperlink" % NS_MAIN):
        rid = h.get("{%s}id" % NS_REL) or ""
        ref = h.get("ref") or ""
        if ref and rid in rid_target:
            links[ref] = rid_target[rid]

    row_count = 0
    for row in root.iter("{%s}row" % NS_MAIN):
        if (row.get("r") or "1") != "1":
            row_count += 1
    return cells, links, row_count


def verify(out_path: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """重新读取工作簿，抽查每条 link 列的首条/中间/末条，确认链接与行未错位。"""
    result: Dict[str, Any] = {"fileExists": os.path.exists(out_path), "sheets": [],
                              "allLinksMatched": True}
    if not result["fileExists"]:
        result["allLinksMatched"] = False
        return result

    with zipfile.ZipFile(out_path) as zf:
        for idx, sheet in enumerate(spec.get("sheets") or [], start=1):
            try:
                _cells, links, n_rows = _read_sheet(zf, idx)
            except Exception as exc:  # noqa: BLE001 —— 读不出来就是不合格
                result["allLinksMatched"] = False
                result["sheets"].append({"name": sheet.get("name"), "error": str(exc)})
                continue

            rows = sheet.get("rows") or []
            cols = [normalize_col(c) for c in (sheet.get("columns") or [])]
            checked = mismatched = 0
            for c_idx, col in enumerate(cols, start=1):
                if col["type"] != "link":
                    continue
                picks = sorted({0, len(rows) // 2, len(rows) - 1}) if rows else []
                for p in picks:
                    ref = "%s%d" % (col_letter(c_idx), p + 2)
                    expected = (rows[p] or {}).get(col["key"])
                    got = links.get(ref)
                    checked += 1
                    if valid_link(expected):
                        if got != str(expected).strip():
                            mismatched += 1
                            result["allLinksMatched"] = False
                    elif got:
                        mismatched += 1
                        result["allLinksMatched"] = False

            result["sheets"].append({
                "name": sheet.get("name"), "checkedLinks": checked,
                "mismatched": mismatched, "rows": n_rows,
            })

    return result


def main() -> None:
    ap = argparse.ArgumentParser(description="把采集结果 JSON 写成合规 .xlsx（零第三方依赖）")
    ap.add_argument("input", help="输入 JSON 路径，或 - 表示 stdin")
    ap.add_argument("--out", default="", help="输出 .xlsx 路径，默认 data.xlsx")
    ap.add_argument("--report", default="", help="把校验报告写入该 JSON 文件")
    args = ap.parse_args()

    if args.input == "-":
        raw = sys.stdin.read()
    else:
        try:
            with open(args.input, "r", encoding="utf-8") as fh:
                raw = fh.read()
        except OSError as exc:
            die("读取输入失败: %s" % exc)
    if not raw.strip():
        die("输入 JSON 为空")
    try:
        spec = json.loads(raw)
    except json.JSONDecodeError as exc:
        die("输入 JSON 解析失败: %s" % exc)
    if not isinstance(spec, dict):
        die("输入 JSON 顶层必须是对象")

    out_path = args.out or "data.xlsx"
    if not str(out_path).lower().endswith(".xlsx"):
        die("输出必须是 .xlsx（不能把 CSV 改后缀冒充）: %s" % out_path)

    if args.report and (not args.report.lower().endswith(".json") or os.path.lexists(args.report)):
        die("请为校验报告指定新的 .json 文件")
    rep = build(spec, out_path)
    text = json.dumps(rep, ensure_ascii=False, indent=2)
    if args.report:
        with open(args.report, "x", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    if not rep["ok"]:
        die("超链接抽检未通过，请检查 link 列数据与行对应关系")


if __name__ == "__main__":
    main()
