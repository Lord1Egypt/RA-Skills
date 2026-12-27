#!/usr/bin/env python3
"""Read and write .xlsx contact sheets with the standard library. Every cell is written as text, so phone
numbers keep their + and leading zeros and Excel can't turn them into 4.47701E+11.
"""
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from xml.sax.saxutils import escape

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n


def sheets(path):
    """[(sheet name, rows as lists of strings)] for every sheet with data, in workbook order."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        shared = ["".join(t.text or "" for t in si.iter(M + "t"))
                  for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(M + "si")]
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = []
    for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(M + "sheet"):
        target = rels[sh.get(RID)].lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        rows = []
        for r in ET.fromstring(z.read(target)).iter(M + "row"):
            row = {}
            for c in r.findall(M + "c"):
                typ, v = c.get("t"), c.find(M + "v")
                if typ == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(M + "t"))
                elif v is None:
                    val = ""
                elif typ == "s":
                    val = shared[int(v.text)]
                else:
                    val = v.text or ""
                    if typ is None and re.fullmatch(r"-?\d+\.0", val):
                        val = val[:-2]
                    elif typ is None and re.fullmatch(r"\d+(\.\d+)?E\+?\d+", val, re.I):
                        val = f"{float(val):.0f}"  # Excel stores long numbers as 4.47700900123E+11
                row[_col(c.get("r"))] = val
            if row:
                rows.append([row.get(k, "") for k in range(1, max(row) + 1)])
        rows = [r for r in rows if any(x.strip() for x in r)]
        if rows:
            out.append((sh.get("name"), rows))
    return out


def excel_date(value):
    """An Excel date serial ('31950') as YYYY-MM-DD; anything else unchanged."""
    if re.fullmatch(r"\d{4,5}(\.0+)?", value or "") and 1 < float(value) < 80000:
        return (date(1899, 12, 30) + timedelta(days=int(float(value)))).isoformat()
    return value


def _ref(i):
    s = ""
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def write(path, head, rows, sheet="Contacts"):
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pk = "http://schemas.openxmlformats.org/package/2006/relationships"
    ct = "application/vnd.openxmlformats-officedocument.spreadsheetml"

    def cell(r, c, v, style):
        s = ' s="1"' if style else ""
        v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))
        return f'<c r="{_ref(c)}{r}" t="inlineStr"{s}><is><t xml:space="preserve">{escape(v)}</t></is></c>'
    data = "".join(f'<row r="{n}">' + "".join(cell(n, c, v, n == 1) for c, v in enumerate(r, 1) if v != "") + "</row>"
                   for n, r in enumerate([head] + rows, 1))
    widths = "".join(f'<col min="{i}" max="{i}" width="{min(40, max(10, len(h) + 2))}" customWidth="1"/>' for i, h in enumerate(head, 1))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{ct}.sheet.main+xml"/>'
                   f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{ct}.worksheet+xml"/>'
                   f'<Override PartName="/xl/styles.xml" ContentType="{ct}.styles+xml"/></Types>')
        z.writestr("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{pk}">'
                   f'<Relationship Id="rId1" Type="{rns}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<?xml version="1.0" encoding="UTF-8"?><workbook {ns} xmlns:r="{rns}"><sheets>'
                   f'<sheet name="{escape(sheet[:31])}" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{pk}">'
                   f'<Relationship Id="rId1" Type="{rns}/worksheet" Target="worksheets/sheet1.xml"/>'
                   f'<Relationship Id="rId2" Type="{rns}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<?xml version="1.0" encoding="UTF-8"?><styleSheet {ns}>'
                   '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
                   '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
                   '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                   '<cellXfs count="2"><xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                   '<xf numFmtId="49" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
                   '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml", f'<?xml version="1.0" encoding="UTF-8"?><worksheet {ns}>'
                   '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" state="frozen"/></sheetView></sheetViews>'
                   f'<cols>{widths}</cols><sheetData>{data}</sheetData></worksheet>')
