#!/usr/bin/env python3
"""Export normalized Xiaohongshu profile notes to a clickable XLSX workbook."""

import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("", MAIN)
ET.register_namespace("r", REL)

COLUMNS = [
    ("author_name", "博主名称", 22),
    ("title", "笔记标题", 40),
    ("note_type", "类型", 12),
    ("like_count", "点赞数", 12),
    ("published_at", "发布时间", 23),
    ("cover_url", "封面图", 14),
    ("note_url", "笔记链接", 14),
    ("profile_url", "博主主页", 14),
]
LINK_LABELS = {"cover_url": "打开封面", "note_url": "打开笔记", "profile_url": "打开主页"}


def col_name(index):
    result = ""
    while index:
        index, rem = divmod(index - 1, 26)
        result = chr(65 + rem) + result
    return result


def cell_text(row, ref, value, style=None):
    attrs = {"r": ref, "t": "inlineStr"}
    if style is not None:
        attrs["s"] = str(style)
    cell = ET.SubElement(row, f"{{{MAIN}}}c", attrs)
    inline = ET.SubElement(cell, f"{{{MAIN}}}is")
    text = ET.SubElement(inline, f"{{{MAIN}}}t")
    text.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    text.text = "" if value is None else str(value)
    return cell


def cell_number(row, ref, value, style=None):
    attrs = {"r": ref}
    if style is not None:
        attrs["s"] = str(style)
    cell = ET.SubElement(row, f"{{{MAIN}}}c", attrs)
    ET.SubElement(cell, f"{{{MAIN}}}v").text = str(value)
    return cell


from urllib.parse import urlsplit

def safe_link(value):
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not re.fullmatch(r"https?://[^\s]+", value, re.I):
        return None
    try:
        url = urlsplit(value)
        return value if url.hostname and url.username is None and url.password is None else None
    except ValueError:
        return None


def build_sheet(records):
    root = ET.Element(f"{{{MAIN}}}worksheet")
    views = ET.SubElement(root, f"{{{MAIN}}}sheetViews")
    view = ET.SubElement(views, f"{{{MAIN}}}sheetView", {"workbookViewId": "0"})
    ET.SubElement(view, f"{{{MAIN}}}pane", {"ySplit": "1", "topLeftCell": "A2", "activePane": "bottomLeft", "state": "frozen"})
    cols = ET.SubElement(root, f"{{{MAIN}}}cols")
    for idx, (_, _, width) in enumerate(COLUMNS, 1):
        ET.SubElement(cols, f"{{{MAIN}}}col", {"min": str(idx), "max": str(idx), "width": str(width), "customWidth": "1"})
    data = ET.SubElement(root, f"{{{MAIN}}}sheetData")
    header = ET.SubElement(data, f"{{{MAIN}}}row", {"r": "1"})
    for idx, (_, label, _) in enumerate(COLUMNS, 1):
        cell_text(header, f"{col_name(idx)}1", label, 1)

    relationships = []
    for row_idx, record in enumerate(records, 2):
        row = ET.SubElement(data, f"{{{MAIN}}}row", {"r": str(row_idx)})
        for col_idx, (key, _, _) in enumerate(COLUMNS, 1):
            ref = f"{col_name(col_idx)}{row_idx}"
            value = record.get(key)
            if key == "like_count" and value is not None:
                cell_number(row, ref, value)
            elif key in LINK_LABELS:
                target = safe_link(value)
                if target:
                    cell_text(row, ref, LINK_LABELS[key], 2)
                    relationships.append((ref, target))
                else:
                    fallback = "链接缺失" if key == "note_url" else ""
                    cell_text(row, ref, fallback, None)
            else:
                cell_text(row, ref, value)

    if records:
        ET.SubElement(root, f"{{{MAIN}}}autoFilter", {"ref": f"A1:{col_name(len(COLUMNS))}{len(records)+1}"})
    if relationships:
        links = ET.SubElement(root, f"{{{MAIN}}}hyperlinks")
        for index, (ref, _) in enumerate(relationships, 1):
            ET.SubElement(links, f"{{{MAIN}}}hyperlink", {"ref": ref, f"{{{REL}}}id": f"rId{index}"})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), relationships


def xml_bytes(tag, children=None, attrs=None):
    root = ET.Element(tag, attrs or {})
    if children:
        for child in children:
            root.append(child)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def validate(records):
    if not isinstance(records, list):
        raise ValueError("Input must be a JSON array of normalized notes")
    seen = set()
    for index, record in enumerate(records, 1):
        if not isinstance(record, dict):
            raise ValueError(f"Record {index}: expected an object")
        for key in ("author_name", "user_id", "note_id", "title", "note_type", "published_at", "cover_url", "note_url", "profile_url"):
            value = record.get(key)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"Record {index}: {key} must be a string or null")
        likes = record.get("like_count")
        if likes is not None and (type(likes) is not int or likes < 0):
            raise ValueError(f"Record {index}: like_count must be a nonnegative integer or null")
        note_id = record.get("note_id")
        if note_id:
            if note_id in seen:
                raise ValueError(f"Record {index}: duplicate note_id; merge records before export")
            seen.add(note_id)


def export(input_path, output_path, overwrite=False):
    input_path, output_path = Path(input_path), Path(output_path)
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Input and output paths must be different")
    records = json.loads(input_path.read_text(encoding="utf-8-sig"))
    validate(records)
    sheet, hyperlinks = build_sheet(records)

    content_types = ET.Element(f"{{{CT}}}Types")
    ET.SubElement(content_types, f"{{{CT}}}Default", {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    ET.SubElement(content_types, f"{{{CT}}}Default", {"Extension": "xml", "ContentType": "application/xml"})
    ET.SubElement(content_types, f"{{{CT}}}Override", {"PartName": "/xl/workbook.xml", "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"})
    ET.SubElement(content_types, f"{{{CT}}}Override", {"PartName": "/xl/worksheets/sheet1.xml", "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"})
    ET.SubElement(content_types, f"{{{CT}}}Override", {"PartName": "/xl/styles.xml", "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"})

    workbook = ET.Element(f"{{{MAIN}}}workbook")
    sheets = ET.SubElement(workbook, f"{{{MAIN}}}sheets")
    ET.SubElement(sheets, f"{{{MAIN}}}sheet", {"name": "笔记清单", "sheetId": "1", f"{{{REL}}}id": "rId1"})

    workbook_rels = ET.Element(f"{{{PKG_REL}}}Relationships")
    ET.SubElement(workbook_rels, f"{{{PKG_REL}}}Relationship", {"Id": "rId1", "Type": f"{REL}/worksheet", "Target": "worksheets/sheet1.xml"})
    ET.SubElement(workbook_rels, f"{{{PKG_REL}}}Relationship", {"Id": "rId2", "Type": f"{REL}/styles", "Target": "styles.xml"})

    root_rels = ET.Element(f"{{{PKG_REL}}}Relationships")
    ET.SubElement(root_rels, f"{{{PKG_REL}}}Relationship", {"Id": "rId1", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "Target": "xl/workbook.xml"})

    style_sheet = ET.Element(f"{{{MAIN}}}styleSheet")
    fonts = ET.SubElement(style_sheet, f"{{{MAIN}}}fonts", {"count": "3"})
    ET.SubElement(fonts, f"{{{MAIN}}}font")
    header_font = ET.SubElement(fonts, f"{{{MAIN}}}font")
    ET.SubElement(header_font, f"{{{MAIN}}}b")
    ET.SubElement(header_font, f"{{{MAIN}}}sz", {"val": "11"})
    link_font = ET.SubElement(fonts, f"{{{MAIN}}}font")
    ET.SubElement(link_font, f"{{{MAIN}}}color", {"rgb": "FF0563C1"})
    ET.SubElement(link_font, f"{{{MAIN}}}u")
    fills = ET.SubElement(style_sheet, f"{{{MAIN}}}fills", {"count": "2"})
    ET.SubElement(ET.SubElement(fills, f"{{{MAIN}}}fill"), f"{{{MAIN}}}patternFill", {"patternType": "none"})
    solid = ET.SubElement(ET.SubElement(fills, f"{{{MAIN}}}fill"), f"{{{MAIN}}}patternFill", {"patternType": "solid"})
    ET.SubElement(solid, f"{{{MAIN}}}fgColor", {"rgb": "FFDDEBF7"})
    ET.SubElement(solid, f"{{{MAIN}}}bgColor", {"indexed": "64"})
    borders = ET.SubElement(style_sheet, f"{{{MAIN}}}borders", {"count": "1"})
    border = ET.SubElement(borders, f"{{{MAIN}}}border")
    for edge in ("left", "right", "top", "bottom", "diagonal"):
        ET.SubElement(border, f"{{{MAIN}}}{edge}")
    style_xfs = ET.SubElement(style_sheet, f"{{{MAIN}}}cellStyleXfs", {"count": "1"})
    ET.SubElement(style_xfs, f"{{{MAIN}}}xf", {"numFmtId": "0", "fontId": "0", "fillId": "0", "borderId": "0"})
    xfs = ET.SubElement(style_sheet, f"{{{MAIN}}}cellXfs", {"count": "3"})
    ET.SubElement(xfs, f"{{{MAIN}}}xf", {"numFmtId": "0", "fontId": "0", "fillId": "0", "borderId": "0", "xfId": "0"})
    header_xf = ET.SubElement(xfs, f"{{{MAIN}}}xf", {"numFmtId": "0", "fontId": "1", "fillId": "1", "borderId": "0", "xfId": "0", "applyFont": "1", "applyFill": "1", "applyAlignment": "1"})
    ET.SubElement(header_xf, f"{{{MAIN}}}alignment", {"vertical": "center", "wrapText": "1"})
    link_xf = ET.SubElement(xfs, f"{{{MAIN}}}xf", {"numFmtId": "0", "fontId": "2", "fillId": "0", "borderId": "0", "xfId": "0", "applyFont": "1"})
    cell_styles = ET.SubElement(style_sheet, f"{{{MAIN}}}cellStyles", {"count": "1"})
    ET.SubElement(cell_styles, f"{{{MAIN}}}cellStyle", {"name": "Normal", "xfId": "0", "builtinId": "0"})

    sheet_rels = ET.Element(f"{{{PKG_REL}}}Relationships")
    for index, (_, target) in enumerate(hyperlinks, 1):
        ET.SubElement(sheet_rels, f"{{{PKG_REL}}}Relationship", {"Id": f"rId{index}", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", "Target": target, "TargetMode": "External"})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() != ".xlsx" or output_path.is_symlink():
        raise ValueError("Expected a regular .xlsx output path")
    mode = "w" if overwrite else "x"
    with zipfile.ZipFile(output_path, mode=mode, compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", ET.tostring(content_types, encoding="utf-8", xml_declaration=True))
        archive.writestr("_rels/.rels", ET.tostring(root_rels, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/workbook.xml", ET.tostring(workbook, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/_rels/workbook.xml.rels", ET.tostring(workbook_rels, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/styles.xml", ET.tostring(style_sheet, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
        if hyperlinks:
            archive.writestr("xl/worksheets/_rels/sheet1.xml.rels", ET.tostring(sheet_rels, encoding="utf-8", xml_declaration=True))
    return len(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON array of normalized notes")
    parser.add_argument("--output", required=True, help="Output .xlsx path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        count = export(args.input, args.output, args.overwrite)
    except (ValueError, OSError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Export failed: {error}\n")
    print(f"Exported {count} notes to {args.output}")


if __name__ == "__main__":
    main()
