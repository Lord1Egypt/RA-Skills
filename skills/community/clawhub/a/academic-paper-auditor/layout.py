"""Academic Paper Auditor 2.2.0. Local, read-only DOCX / PDF inspection."""
import argparse
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

VERSION = "2.2.0"
TAIL = re.compile(r"[\u3400-\u9fff]")
CAP = re.compile(r"^(figure|fig\.?|table|图|表)\s*[A-Za-z]?\d+(?:[.-]\d+)*(?!\d)", re.I)
HEAD = re.compile(r"^(?:\d+(?:\.\d+)*[.、]?\s+.{1,55}|第[一二三四五六七八九十\d]+[章节].{0,35}|引言|讨论|结论|研究方法|结果|introduction|methods|results|discussion|conclusion[s]?)$", re.I)
TIPS = {
    "stacked": "核对窄列或有意竖排 / Check narrow column or intentional vertical text",
    "single_tail": "调整列宽、内边距或表述，复核相邻列 / Adjust width or shorten label",
    "row_split": "核对跨页行，必要时禁止行内分页 / Check split row",
    "repeat_header": "核对续页表头 / Check continuation header",
    "orphan_heading": "标题与下段同页 / Keep heading with next paragraph",
    "caption": "将题注与对应图表放在同页 / Keep caption with object",
    "space": "检查分页符及浮动对象 / Inspect breaks and floats",
    "no_text": "无可用文字，目检原页或使用本地 OCR / Inspect or OCR locally",
    "wide": "复核版心和列宽 / Check table width",
    "grid": "未可靠识别表格，目检原页 / Inspect table manually",
    "limit": "按已核实的计页规则精简 / Reduce pages under confirmed rule",
}


def flag(out, code, **where):
    out["findings"].append(dict(code=code, action=TIPS[code], **where))


def single(lines):
    parts = [s.strip() for s in lines if s.strip()]
    return len(parts) >= 2 and len(parts[-2]) >= 2 and bool(TAIL.fullmatch(parts[-1]))


def stacked(lines):
    parts = [s.strip() for s in lines if s.strip()]
    return len(parts) >= 3 and all(TAIL.fullmatch(v) for v in parts)


def word(path):
    from lxml import etree as et
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    result = dict(format="docx", pages=None, tables=0, findings=[],
                  scope="Structure only / 实际页数、软换行和跨页须核对同版 PDF")
    with ZipFile(path) as z:
        info = z.getinfo("word/document.xml")
        if info.file_size > 32 * 1024**2:
            raise ValueError("document.xml too large")
        root = et.fromstring(z.read(info), et.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    if root.getroottree().docinfo.doctype or root.tag != w+"document":
        raise ValueError("Unsupported Word XML")
    body = root.find(w+"body")
    if body is None:
        raise ValueError("Missing document body")

    def enabled(elem, tag):
        prop = elem.find("./"+w+"trPr/"+w+tag)
        return prop is not None and prop.get(w+"val", "1") not in ("0", "false", "off")

    for i, table in enumerate(body.iter(w+"tbl"), 1):
        result["tables"] = i
        rows = table.findall(w+"tr")
        if len(rows) > 1 and not enabled(rows[0], "tblHeader"):
            flag(result, "repeat_header", table=i, evidence="首行未显式设置重复 / No explicit repeat flag")
        split = []
        for r, row in enumerate(rows, 1):
            if not enabled(row, "cantSplit"):
                split.append(r)
            for c, cell in enumerate(row.findall(w+"tc"), 1):
                lines = []
                for p in cell.findall(w+"p"):
                    text = "".join(n.text or "" if n.tag == w+"t" else "\n" if n.tag in (w+"br", w+"cr") else "" for n in p.iter())
                    lines.extend(text.splitlines())
                if single(lines):
                    flag(result, "single_tail", table=i, row=r, column=c, evidence="显式分行 / Explicit break")
        if split:
            flag(result, "row_split", table=i, rows=split, evidence="未显式禁止跨页，非实测 / No explicit block, verify in PDF")
    return result


def section(text):
    s = re.sub(r"^\d+[.、]?\s+", "", text.strip()).strip("：:")
    if re.fullmatch(r"参考文献|references|bibliography|works cited", s, re.I):
        return "references"
    if not s.endswith((".", "。", "?", "？", "!", "！")) and re.fullmatch(r"(?:appendix|appendices|supplementary materials?|附录|补充材料)(?:\s*[A-Z0-9一二三四五六七八九十]{1,3})?(?:[\s:：.、—-]+.{1,60})?", s, re.I):
        return "appendix"
    return None


def inspect_pdf(path):
    import pdfplumber
    result = dict(format="pdf", findings=[], sections={}, tables=0, unreadable=[],
                  scope="Physical pages / 物理页；分区按独立标题推断，共页重复列入，未检测到的分区需目检")
    groups = {"main": set(), "references": set(), "appendix": set()}
    current, prev = "main", None
    with pdfplumber.open(path) as doc:
        result["pages"] = len(doc.pages)
        if not 1 <= len(doc.pages) <= 500:
            raise ValueError("Expected 1–500 pages")
        for n, p in enumerate(doc.pages, 1):
            h, width = p.height, p.width
            lines = [l for l in p.extract_text_lines(return_chars=False)
                     if not ((l["top"] < .055*h or l["bottom"] > .93*h)
                             and re.fullmatch(r"[-–— ]*(?:Page )?\d+(?: / \d+)?[-–— ]*", l["text"], re.I))]
            if not lines:
                result["unreadable"].append(n)
                flag(result, "no_text", page=n)
            for l in lines:
                marker = section(l["text"])
                if marker and not (l["top"] < h*.05 and n>1):
                    current = marker
                groups[current].add(n)
            images = [x for x in p.images+p.curves+p.rects if x["width"] > width*.12 and x["height"] > h*.06]
            tables = []
            if len(p.edges) < 1800 and len(p.chars) < 20000:
                try:
                    tables = [t for t in p.find_tables() if len(t.rows) >= 2 and len(t.rows[0].cells) >= 2]
                except (ValueError, IndexError, TypeError):
                    flag(result, "grid", page=n)
            else:
                flag(result, "grid", page=n)
            result["tables"] += len(tables)
            if not lines and (tables or images):
                groups[current].add(n)
            for ti, table in enumerate(tables, 1):
                x0, y0, x1, y1 = table.bbox
                if x0 < .035*width or x1 > .965*width:
                    flag(result, "wide", page=n, table_on_page=ti)
                data = table.extract()
                for ri, row in enumerate(data, 1):
                    for ci, val in enumerate(row, 1):
                        if val and stacked(val.splitlines()):
                            flag(result, "stacked", page=n, table_on_page=ti, row=ri, column=ci)
                        if val and single(val.splitlines()):
                            flag(result, "single_tail", page=n, table_on_page=ti, row=ri, column=ci)
                grid = tuple(round(cell[0], 1) for cell in table.rows[0].cells if cell)
                header = tuple(re.sub(r"\s", "", v or "") for v in data[0])
                if prev and prev[0] == n-1 and y0 < .22*h and len(grid) == len(prev[1]) and all(abs(a-b)<4 for a,b in zip(grid,prev[1])):
                    flag(result, "row_split", page=n-1, next_page=n, evidence="相邻页表格列线匹配 / Aligned grids, check row boundary")
                    if header != prev[2]:
                        flag(result, "repeat_header", page=n, table_on_page=ti, evidence="相邻页首行不同 / First rows differ")
                if y1 > .78*h:
                    prev = (n, grid, header)
            occupied = [v["bottom"] for v in lines+images]+[t.bbox[3] for t in tables]
            if not occupied or max(occupied) < h*.53:
                flag(result, "space", page=n, bottom_percent=round(100*(1-max(occupied,default=0)/h)))
            for j, line in enumerate(lines):
                text = line["text"].strip()
                if j == len(lines)-1 and n < result["pages"] and line["top"] > .68*h and (HEAD.fullmatch(text) or section(text)):
                    flag(result, "orphan_heading", page=n)
                match = CAP.match(text)
                if not match or re.match(r"\s+(?:shows?|presents?|is|summari[sz]es?)\b|\s*(?:显示|展示|说明|表明|中|所示)", text[match.end():], re.I):
                    continue
                is_table = match[1].lower() in ("table", "表")
                if is_table and not tables:
                    flag(result, "grid", page=n, label=match[0])
                if not (tables if is_table else images) and (line["top"] < .22*h or line["bottom"] > .78*h):
                    flag(result, "caption", page=n, label=match[0])
            p.close()
    result["sections"] = {k:dict(count=len(v), pages=sorted(v)) if v else None for k,v in groups.items()}
    result["shared"] = [i for i in range(1, result["pages"]+1)
                        if sum(i in group for group in groups.values()) > 1]
    return result


def inspect(path):
    path = Path(path)
    if str(path).startswith(("//", "\\\\")) or not path.is_file() or path.stat().st_size > 80*1024**2:
        raise ValueError("Expected a local file <= 80 MiB")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return inspect_pdf(path)
    if suffix == ".docx":
        return word(path)
    raise ValueError("Expected .pdf or .docx")


def audit(source, pdf=None, merged=None, limit=None, target="main"):
    primary = inspect(source)
    out = {"version": VERSION, "source": primary, "page_limit": None}
    if pdf:
        if primary["format"] != "docx" or Path(pdf).suffix.lower() != ".pdf":
            raise ValueError("Use --pdf only for the matching DOCX export")
        out["rendered"] = inspect(pdf)
    if merged:
        if Path(merged).suffix.lower() != ".pdf":
            raise ValueError("Expected merged PDF")
        out["merged"] = inspect(merged)
    if limit is not None:
        if limit < 1 or target not in ("main","merged"):
            raise ValueError("Invalid limit or target")
        item = out.get("merged") if target=="merged" else out.get("rendered",primary)
        n = item and item["pages"]
        out["page_limit"] = dict(file=target, all_pages_limit=limit, pages=n,
                                 excess=max(0,n-limit) if n else None)
        if n and n>limit:
            flag(item, "limit", excess=n-limit)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--pdf", help="matching Word export")
    parser.add_argument("--merged", help="submission system PDF")
    parser.add_argument("--limit",type=int,help="confirmed whole-file page limit only")
    parser.add_argument("--target",choices=["main","merged"],default="main")
    args=parser.parse_args()
    try:
        data=audit(**vars(args))
    except ImportError:
        parser.error("Missing local dependency: pdfplumber (PDF) or lxml (DOCX)")
    except Exception as e:
        parser.error("Unverified / 无法检查: "+(str(e) if type(e)==ValueError else type(e).__name__))
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(data,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
