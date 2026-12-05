# -*- coding: utf-8 -*-
"""极简 DOCX 生成器（不依赖 python-docx / lxml）。

只实现工期计划表所需的子集：页面设置、标题与段落、表格（底纹、跨列合并、
重复表头、固定行高）、页脚页码。输出为标准 OOXML 包，Word / WPS / Pages 均可打开。

单位换算：1 cm = 567 twips（dxa）；1 pt = 20 twips；字号 sz 为半磅。
"""
import os
import zipfile
from xml.sax.saxutils import escape

NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

PAGE = {
    # 名称: (宽, 高) twips，纵向；横向时自动交换
    "A4": (11906, 16838),
    "A3": (16838, 23811),
    "A2": (23811, 33676),
}

CM = 567  # twips per cm


def _w(v):
    return int(round(v))


def _esc(s):
    return escape(str(s), {'"': "&quot;"})


class Docx:
    def __init__(self, page="A3", orient="landscape", margin_cm=(1.4, 1.2, 1.4, 1.2)):
        w, h = PAGE.get(page, PAGE["A3"])
        if orient == "landscape":
            w, h = h, w
        self.pw, self.ph = w, h
        self.orient = orient
        m = margin_cm
        # top, right, bottom, left
        self.mt, self.mr, self.mb, self.ml = (_w(x * CM) for x in m)
        self.body = []

    # ------------------------------------------------------------ 基础块
    @property
    def usable_width(self):
        return self.pw - self.ml - self.mr

    def para(self, text="", size=10.5, bold=False, align="left", font="宋体",
             space_before=0, space_after=0, indent_cm=0, color=None, line=1.0):
        ppr = ['<w:pPr>']
        ppr.append(
            f'<w:spacing w:before="{_w(space_before * 20)}" w:after="{_w(space_after * 20)}" '
            f'w:line="{_w(240 * line)}" w:lineRule="auto"/>'
        )
        if indent_cm:
            ppr.append(f'<w:ind w:firstLine="{_w(indent_cm * CM)}"/>')
        ppr.append(f'<w:jc w:val="{align}"/>')
        ppr.append('</w:pPr>')
        rpr = self._rpr(size, bold, font, color)
        run = f'<w:r>{rpr}<w:t xml:space="preserve">{_esc(text)}</w:t></w:r>' if text != "" else ""
        self.body.append(f'<w:p>{"".join(ppr)}{run}</w:p>')

    def _rpr(self, size=10.5, bold=False, font="宋体", color=None):
        r = [
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>',
            f'<w:sz w:val="{_w(size * 2)}"/><w:szCs w:val="{_w(size * 2)}"/>',
        ]
        if bold:
            r.append('<w:b/><w:bCs/>')
        if color:
            r.append(f'<w:color w:val="{color}"/>')
        return f'<w:rPr>{"".join(r)}</w:rPr>'

    def title(self, text, size=16, sub=None, sub_size=9):
        self.para(text, size=size, bold=True, align="center", font="黑体", space_after=3)
        if sub:
            self.para(sub, size=sub_size, align="center", color="595959", space_after=6)
        else:
            self.para("", size=6, space_after=3)

    # ------------------------------------------------------------ 表格
    def table(self, rows, widths_cm, font_pt=8, header_rows=1, row_h_cm=None,
              header_fill="D9E2F3", repeat_header=True, aligns=None,
              valign="center", tight=True, header_bold=True, stretch=True):
        """rows: 二维列表，单元格可为 str 或 dict(t/f/b/c/a/span/vmerge)。

        stretch=True 时按页宽等比缩放，保证表格正好占满版心（不留右侧空隙）。
        """
        if stretch:
            total = sum(widths_cm) or 1
            scale = (self.usable_width / CM) / total
            widths = [_w(c * scale * CM) for c in widths_cm]
            widths[-1] += self.usable_width - sum(widths)   # 吃掉逐列取整的累计误差
        else:
            widths = [_w(c * CM) for c in widths_cm]

        out = ['<w:tbl><w:tblPr>',
               '<w:tblW w:w="0" w:type="auto"/>',
               '<w:tblLayout w:type="fixed"/>',
               '<w:tblBorders>'
               + "".join(
                   f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                   for s in ("top", "left", "bottom", "right", "insideH", "insideV")
               )
               + '</w:tblBorders>',
               '<w:tblCellMar>'
               f'<w:left w:w="{20 if tight else 80}" w:type="dxa"/>'
               f'<w:right w:w="{20 if tight else 80}" w:type="dxa"/>'
               '<w:top w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
               '</w:tblCellMar>',
               '</w:tblPr><w:tblGrid>']
        out.append("".join(f'<w:gridCol w:w="{w}"/>' for w in widths))
        out.append('</w:tblGrid>')

        for ri, row in enumerate(rows):
            is_head = ri < header_rows
            out.append('<w:tr>')
            trpr = []
            if row_h_cm:
                h = _w(row_h_cm * CM)
                trpr.append(f'<w:trHeight w:val="{h}" w:hRule="atLeast"/>')
            if is_head and repeat_header:
                trpr.append('<w:tblHeader/>')
            trpr.append('<w:cantSplit/>')
            out.append(f'<w:trPr>{"".join(trpr)}</w:trPr>')

            ci = 0
            for cell in row:
                if ci >= len(widths):
                    break
                if isinstance(cell, str) or cell is None:
                    cell = {"t": "" if cell is None else cell}
                span = int(cell.get("span", 1))
                wsum = sum(widths[ci:ci + span])
                fill = cell.get("f") or (header_fill if is_head else None)
                bold = cell.get("b", header_bold if is_head else False)
                color = cell.get("c")
                align = cell.get("a") or (
                    (aligns[ci] if aligns and ci < len(aligns) else ("center" if is_head else "left"))
                )
                tcpr = [f'<w:tcW w:w="{wsum}" w:type="dxa"/>']
                if span > 1:
                    tcpr.append(f'<w:gridSpan w:val="{span}"/>')
                vm = cell.get("vmerge")
                if vm == "restart":
                    tcpr.append('<w:vMerge w:val="restart"/>')
                elif vm == "cont":
                    tcpr.append('<w:vMerge/>')
                tcpr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{fill or "FFFFFF"}"/>')
                tcpr.append(f'<w:vAlign w:val="{valign}"/>')
                out.append(f'<w:tc><w:tcPr>{"".join(tcpr)}</w:tcPr>')

                txt = cell.get("t", "")
                lines = str(txt).split("\n")
                for ln in lines:
                    ppr = ['<w:pPr>',
                           '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>',
                           f'<w:jc w:val="{align if not is_head else "center"}"/>',
                           '</w:pPr>']
                    run = ""
                    if ln != "":
                        run = f'<w:r>{self._rpr(font_pt, bold, cell.get("font", "宋体"), color)}' \
                              f'<w:t xml:space="preserve">{_esc(ln)}</w:t></w:r>'
                    out.append(f'<w:p>{"".join(ppr)}{run}</w:p>')
                out.append('</w:tc>')
                ci += span
            out.append('</w:tr>')
        out.append('</w:tbl>')
        self.body.append("".join(out))
        # 表格后留一点空，避免与后续段落黏连
        self.para("", size=6, space_after=0)

    def page_break(self):
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # ------------------------------------------------------------ 输出
    def _sect(self):
        return (
            '<w:sectPr>'
            '<w:footerReference w:type="default" r:id="rId2"/>'
            f'<w:pgSz w:w="{self.pw}" w:h="{self.ph}" w:orient="{self.orient}"/>'
            f'<w:pgMar w:top="{self.mt}" w:right="{self.mr}" w:bottom="{self.mb}" '
            f'w:left="{self.ml}" w:header="567" w:footer="567" w:gutter="0"/>'
            '<w:cols w:space="425"/><w:docGrid w:type="lines" w:linePitch="312"/>'
            '</w:sectPr>'
        )

    def save(self, path):
        doc = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{NS_W}" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<w:body>{"".join(self.body)}{self._sect()}</w:body></w:document>'
        )
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", CONTENT_TYPES)
            z.writestr("_rels/.rels", ROOT_RELS)
            z.writestr("word/document.xml", doc)
            z.writestr("word/styles.xml", STYLES)
            z.writestr("word/_rels/document.xml.rels", DOC_RELS)
            z.writestr("word/footer1.xml", FOOTER)
            z.writestr("docProps/core.xml", CORE)
            z.writestr("docProps/app.xml", APP)
        return path


CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>"""

FOOTER = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="{NS_W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<w:p><w:pPr><w:jc w:val="center"/>
<w:spacing w:before="0" w:after="0"/></w:pPr>
<w:r><w:rPr><w:sz w:val="16"/></w:rPr><w:t xml:space="preserve">第 </w:t></w:r>
<w:r><w:fldChar w:fldCharType="begin"/></w:r>
<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
<w:r><w:fldChar w:fldCharType="separate"/></w:r>
<w:r><w:rPr><w:sz w:val="16"/></w:rPr><w:t>1</w:t></w:r>
<w:r><w:fldChar w:fldCharType="end"/></w:r>
<w:r><w:rPr><w:sz w:val="16"/></w:rPr><w:t xml:space="preserve"> 页</w:t></w:r>
</w:p></w:ftr>"""

STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{NS_W}">
<w:docDefaults><w:rPrDefault><w:rPr>
<w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体" w:cs="宋体"/>
<w:sz w:val="21"/><w:szCs w:val="21"/>
</w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>
</w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal">
<w:name w:val="Normal"/><w:qFormat/>
</w:style>
<w:style w:type="table" w:default="1" w:styleId="TableNormal">
<w:name w:val="Normal Table"/><w:qFormat/>
<w:tblPr><w:tblCellMar>
<w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/>
<w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/>
</w:tblCellMar></w:tblPr>
</w:style>
</w:styles>"""

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>工期计划</dc:title>
<dc:creator>工期编排 skill（gongqi-bianpai）</dc:creator>
<cp:lastModifiedBy>gongqi-bianpai</cp:lastModifiedBy>
<dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created>
<dcterms:modified xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:modified>
</cp:coreProperties>"""

APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
<Application>gongqi-bianpai</Application>
</Properties>"""
