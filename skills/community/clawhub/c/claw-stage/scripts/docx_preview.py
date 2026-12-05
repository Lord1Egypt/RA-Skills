#!/usr/bin/env python3
"""docx → HTML 预览（只读，用于版式复核，不参与交付）。

本机 QuickLook 渲染受限，用这个脚本把 document.xml 的段落与表格还原成 HTML，
再用无头浏览器截图，即可核对表头结构、合并、底纹、列宽比例是否与公司表单一致。

用法：
    python3 docx_preview.py 文件.docx -o 预览.html
"""

import argparse
import html
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _txt(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def _tw(tc):
    el = tc.find(f"{W}tcPr/{W}tcW")
    if el is None:
        return 0
    try:
        return int(el.get(W + "w") or 0)
    except ValueError:
        return 0


def _span(tc):
    el = tc.find(f"{W}tcPr/{W}gridSpan")
    return int(el.get(W + "val")) if el is not None else 1


def _vmerge(tc):
    el = tc.find(f"{W}tcPr/{W}vMerge")
    if el is None:
        return None
    return el.get(W + "val") or "cont"


def _shade(tc):
    el = tc.find(f"{W}tcPr/{W}shd")
    if el is None:
        return None
    c = el.get(W + "fill")
    return None if not c or c == "auto" else c


def _para_style(p):
    st = []
    jc = p.find(f"{W}pPr/{W}jc")
    if jc is not None:
        st.append(f"text-align:{jc.get(W + 'val')}")
    for r in p.iter(W + "r"):
        rpr = r.find(W + "rPr")
        if rpr is None:
            continue
        b = rpr.find(W + "b")
        sz = rpr.find(W + "sz")
        if b is not None:
            st.append("font-weight:700")
        if sz is not None:
            try:
                st.append(f"font-size:{int(sz.get(W + 'val')) / 2:.1f}pt")
            except ValueError:
                pass
        break
    return ";".join(st)


def build(path, max_rows=200, scale=1.0):
    doc = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    body = doc.find(W + "body")
    out = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>",
        "body{margin:12px;background:#fff;font-family:'PingFang SC','Microsoft YaHei',sans-serif;",
        "     font-size:9pt;color:#111;}",
        "table{border-collapse:collapse;table-layout:fixed;margin:4px 0;}",
        "td{border:0.6px solid #808080;padding:1px 2px;vertical-align:middle;",
        "   white-space:pre-wrap;word-break:break-all;line-height:1.15;}",
        "p{margin:2px 0;}",
        ".page{width:1580px;}",
        "</style></head><body><div class='page'>",
    ]
    for el in body:
        if el.tag == W + "p":
            t = _txt(el)
            st = _para_style(el)
            if t.strip():
                out.append(f'<p style="{st}">{html.escape(t)}</p>')
        elif el.tag == W + "tbl":
            rows = el.findall(W + "tr")
            # 取"未合并"的那一行（gridSpan 总和最大）作为列宽基准，
            # 否则首行通栏表名会把整表压成一列
            best, best_n = None, -1
            for tr0 in rows:
                tcs = tr0.findall(W + "tc")
                n = len(tcs) * 100 + sum(_span(tc) for tc in tcs)
                if n > best_n:
                    best, best_n = tcs, n
            widths = [max(_tw(tc), 1) for tc in (best or [])]
            if not widths:
                widths = [1] * max(best_n, 1)
            total = sum(widths) or 1
            out.append("<table>")
            out.append("<colgroup>" + "".join(
                f'<col style="width:{w / total * 100:.3f}%">' for w in widths) + "</colgroup>")
            for ri, tr in enumerate(rows):
                if ri >= max_rows:
                    break
                out.append("<tr>")
                for tc in tr.findall(W + "tc"):
                    span = _span(tc)
                    vm = _vmerge(tc)
                    attrs = ""
                    if span > 1:
                        attrs += f' colspan="{span}"'
                    st = []
                    sh = _shade(tc)
                    if sh:
                        st.append(f"background:#{sh}")
                    paras = tc.findall(W + "p")
                    if paras:
                        ps = _para_style(paras[0])
                        if ps:
                            st.append(ps)
                    txt = "\n".join(_txt(p) for p in paras)
                    if vm == "cont":
                        out.append(f'<td{attrs} style="{";".join(st)}"></td>')
                    else:
                        out.append(f'<td{attrs} style="{";".join(st)}">{html.escape(txt)}</td>')
                out.append("</tr>")
            out.append("</table>")
    out.append("</div></body></html>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("-o", "--output", default="preview.html")
    ap.add_argument("--max-rows", type=int, default=200)
    a = ap.parse_args()
    open(a.output, "w", encoding="utf-8").write(build(a.docx, a.max_rows))
    print(f"已生成 {a.output}")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
